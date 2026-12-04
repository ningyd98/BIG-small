"""The online raw graph belongs to exactly one original Workbench attempt."""

from dataclasses import replace

import pytest
from pydantic import ValidationError

from cloud_edge_robot_arm.experiments.reproducibility import stable_hash
from cloud_edge_robot_arm.simulation_runtime.models import RuntimeJobStatus
from cloud_edge_robot_arm.simulation_runtime.sqlite_repository import SQLiteSimulationJobRepository
from cloud_edge_robot_arm.simulation_workbench.models import ExperimentDraft

NONCE = "810268f718c2ad6cb5ef6cae298fc164"
COMMIT = "a" * 40
TREE = "b" * 64
ROLE = "c" * 64
SEED = 739218441


def draft_payload(**parameters):
    return {
        "backend": "MUJOCO",
        "run_type": "SINGLE",
        "input_mode": "RGBD",
        "execution_scope": "VISION_CLOSED_LOOP",
        "scenarios": ["S01_NORMAL_STATIC"],
        "control_modes": ["PCSC"],
        "seeds": [SEED],
        "parameter_overrides": {
            "plan_reply_age_policy": "ORIGINAL_FRAME_10S_V1",
            "initial_frame_refresh_policy": "CAPTURE_ONLY_V1",
            "advance_physics_during_wait": False,
            "timeout_seconds": 120,
            **parameters,
        },
    }


def queue(repository, *, run_id="sim-fixture-a"):
    draft = ExperimentDraft.model_validate(
        draft_payload(raw_graph_version="RAW_EPISODE_V4", raw_graph_nonce=NONCE)
    ).model_dump(mode="json")
    source = {"normalized_config": draft, "source_commit": COMMIT, "source_tree_hash": TREE}
    fingerprint = stable_hash(source)
    manifest_id = "manifest-" + fingerprint[:12]
    row = repository.create_job(
        run_id=run_id,
        batch_id="",
        backend="MUJOCO",
        scenario_id="S01_NORMAL_STATIC",
        control_mode="PCSC",
        seed=SEED,
        manifest_id=manifest_id,
        reproducibility_hash=fingerprint,
        draft=draft,
        manifest={
            **source,
            "manifest_id": manifest_id,
            "reproducibility_hash": fingerprint,
            "run_count": 1,
            "schema_version": "phase11.simulation.v1",
        },
        timeout_seconds=120,
        max_attempts=1,
        artifact_root=run_id,
        source_commit=COMMIT,
        source_tree_hash=TREE,
    )
    repository.update_status_cas(
        row.job_id,
        expected=RuntimeJobStatus.CREATED,
        next_status=RuntimeJobStatus.QUEUED,
        reason_code="fixture",
        worker_id="",
        lease_id="",
    )
    return repository.get_job(row.job_id)


@pytest.mark.parametrize(
    "params",
    [
        {"raw_graph_nonce": NONCE},
        {"raw_graph_version": "RAW_EPISODE_V4"},
        {"raw_graph_version": "RAW_EPISODE_V4", "raw_graph_nonce": True},
        {"raw_graph_version": "RAW_EPISODE_V4", "raw_graph_nonce": NONCE.upper()},
        {
            "raw_graph_version": "RAW_EPISODE_V4",
            "raw_graph_nonce": NONCE,
            "advance_physics_during_wait": True,
        },
    ],
)
def test_graph_declaration_fails_closed(params):
    with pytest.raises(ValidationError, match="raw graph"):
        ExperimentDraft.model_validate(draft_payload(**params))


def test_nonce_is_once_per_original_queue(tmp_path):
    repository = SQLiteSimulationJobRepository(tmp_path / "jobs.sqlite")
    queue(repository)
    with pytest.raises(ValueError, match="raw graph nonce already registered"):
        queue(repository, run_id="sim-fixture-b")


def test_original_queued_registration_cannot_be_retargeted_or_stripped(tmp_path):
    from cloud_edge_robot_arm.research.workbench_v4_admission import WorkbenchV4SourceAdmission

    repository = SQLiteSimulationJobRepository(tmp_path / "jobs.sqlite")
    job = queue(repository)
    expected = WorkbenchV4SourceAdmission.from_queued_job(
        job,
        nonce=NONCE,
        source_commit=COMMIT,
        seed=SEED,
        role_bundle_sha256=ROLE,
    )
    active = replace(
        job, status=RuntimeJobStatus.RUNNING, worker_id="worker-a", lease_id="lease-a", attempt=1
    )
    expected.validate_active_job(active, lease_id="lease-a", worker_id="worker-a")
    for change in (
        {"attempt": 2},
        {"lease_id": "foreign-lease"},
        {"cancel_requested": True},
        {"manifest": {**active.manifest, "normalized_config": draft_payload()}},
        {"draft": draft_payload()},
        {"source_commit": "d" * 40},
    ):
        with pytest.raises(ValueError, match="raw graph"):
            expected.validate_active_job(
                replace(active, **change), lease_id="lease-a", worker_id="worker-a"
            )


def test_normal_dispatch_refuses_declared_graph_without_trusted_admission(tmp_path):
    from cloud_edge_robot_arm.simulation_runtime.worker import SimulationWorker

    repository = SQLiteSimulationJobRepository(tmp_path / "jobs.sqlite")
    job = queue(repository)
    worker = SimulationWorker(
        worker_id="fixture-worker",
        backend="MUJOCO",
        repository=repository,
        artifact_root=tmp_path,
        planner_factory=lambda: pytest.fail("request without graph admission"),
    )
    assert worker.poll_once()
    current = repository.get_job(job.job_id)
    assert current.status == RuntimeJobStatus.FAILED
    assert "pre-registered Workbench owner and role" in current.error_message
    assert len(repository.list_attempts(job.run_id)) == 1


@pytest.mark.parametrize("mode", ["lost", "changed_owner", "tampered_worker_source", "complete"])
def test_lost_lease_during_binding_cannot_publish_online_graph(tmp_path, monkeypatch, mode):
    import hashlib
    from pathlib import Path
    from types import SimpleNamespace

    from cloud_edge_robot_arm.contracts.models import RobotState
    from cloud_edge_robot_arm.edge.runtime.skill_executor import SkillExecutor
    from cloud_edge_robot_arm.edge.runtime.skill_registry import SkillRegistry
    from cloud_edge_robot_arm.research.workbench_v4_admission import WorkbenchV4SourceAdmission
    from cloud_edge_robot_arm.simulation.mujoco.backend import ONLINE_ORIGINAL_SOURCE_LIFECYCLE
    from cloud_edge_robot_arm.simulation.mujoco.skill_robot import MuJoCoSkillRobot
    from cloud_edge_robot_arm.vision import execution, raw_recorder_v3 as module
    from cloud_edge_robot_arm.vision.capture import MuJoCoCaptureSession
    from tests.test_terminal_transition_v1 import reset_software_fixture
    from tests.test_visual_raw_recorder_v3 import software_backend
    from tests.test_visual_worker_runtime import frame, plan, runtime, runtime_source

    factory = runtime_source.__wrapped__(SimpleNamespace(param="sqlite"), tmp_path)
    data = next(factory)
    try:
        source = data["source"]
        branch = Path(__file__).resolve().parents[1]
        source_paths = (
            module.RECORDER_SOURCE_PATHS | module.V4_SOURCE_PATHS | module.WORKBENCH_V4_SOURCE_PATHS
        )
        hashes = dict(source.source_hashes)
        for name in source_paths:
            target = source.source_root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists():
                target.write_bytes((branch / name).read_bytes())
            hashes[name] = hashlib.sha256(target.read_bytes()).hexdigest()
        data["source"] = replace(source, source_hashes=hashes)
        job = source.job_repository.get_job(source.job_id)
        admission = WorkbenchV4SourceAdmission(
            NONCE,
            job.job_id,
            job.run_id,
            job.seed,
            COMMIT,
            TREE,
            data["binding"].bundle.digest(),
            job.reproducibility_hash,
        )

        def check_fixture_job(self, current, *, lease_id, worker_id):
            assert self == admission and current == job
            assert (lease_id, worker_id) == (source.lease_id, source.worker_id)

        monkeypatch.setattr(WorkbenchV4SourceAdmission, "validate_active_job", check_fixture_job)
        backend = software_backend(witness_original_source=True)
        # The pre-render software backend stands in for a single initialized model.
        backend._original_source_witness.lifecycle = ONLINE_ORIGINAL_SOURCE_LIFECYCLE
        backend._original_source_witness.phase = 1
        capture = MuJoCoCaptureSession(backend._config, backend=backend)
        robot = MuJoCoSkillRobot(backend)
        executor = SkillExecutor(robot=robot, registry=SkillRegistry.default())
        recorder = module.VisualRawRecorderV3(
            backend,
            capture,
            executor,
            directory=tmp_path / "raw",
            source_root=source.source_root,
            source_hashes=hashes,
            workbench_v4_admission=admission,
        )
        reads = []
        real_read = module.read_visual_worker_lease

        def lose_after_first_read(*args, **kwargs):
            reads.append(kwargs["lease_id"])
            if len(reads) == 2 and mode == "lost":
                raise ValueError("fixture lost the worker lease before the second read")
            observed = real_read(*args, **kwargs)
            if len(reads) == 2 and mode == "changed_owner":
                return replace(observed, worker_id="replacement-worker")
            return observed

        monkeypatch.setattr(module, "read_visual_worker_lease", lose_after_first_read)
        if mode == "tampered_worker_source":
            write = recorder._write_json

            def alter_worker_source(name, payload):
                digest = write(name, payload)
                if name == "worker-source.json":
                    path = recorder.directory / name
                    path.write_bytes(path.read_bytes()[:-1] + b" ")
                return digest

            monkeypatch.setattr(recorder, "_write_json", alter_worker_source)
        monkeypatch.setattr(
            robot,
            "get_state",
            lambda: RobotState(
                connected=True, stopped=backend.estop_engaged, estop_engaged=backend.estop_engaged
            ),
        )
        with capture, recorder:
            reset_software_fixture(backend, seed=job.seed)
            with recorder.purpose("SETTLE"):
                backend.step(steps=120)
            owner = runtime(data, episode_id=backend._episode_id)
            state = robot.get_state()
            claim = owner.reserve_capture(state, initial=True)
            obs = frame().model_validate(
                {**frame().model_dump(), "episode_id": backend._episode_id, "checksum_sha256": ""}
            )
            owner.complete_capture(claim, obs, state)
            plan(owner, obs)
            owner.adopt_plan(state)
            if mode in {"lost", "changed_owner"}:
                with pytest.raises(
                    ValueError, match="lost the worker lease|changed across source binding"
                ):
                    recorder.bind_worker_source(owner)
            else:
                recorder.bind_worker_source(owner)
            assert execution._safe_stop_with_evidence(robot, recorder, []).success
        assert reads == [source.lease_id, source.lease_id]
        assert backend.total_physics_steps == 120 and backend.estop_engaged
        assert recorder.raw_v4_source_bound is (mode in {"complete", "tampered_worker_source"})
        manifest_path = tmp_path / "raw_episode_v4" / "manifest.json"
        assert manifest_path.exists() is (mode == "complete")
        if mode == "complete":
            from cloud_edge_robot_arm.research.raw_episode_v4 import RawV4Manifest

            manifest = RawV4Manifest.from_json(manifest_path.read_text())
            original = (recorder.directory / "worker-source.json").read_bytes()
            assert (
                manifest.originals["worker-source.json"].sha256
                == hashlib.sha256(original).hexdigest()
            )
    finally:
        factory.close()
