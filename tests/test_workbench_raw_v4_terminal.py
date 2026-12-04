"""Software-only tests of independent Workbench terminal snapshots and readback."""

from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
from contextlib import closing
from dataclasses import replace
from itertools import pairwise

import pytest

from cloud_edge_robot_arm.research.raw_episode_v3 import _json
from cloud_edge_robot_arm.research.raw_episode_v4 import (
    RawV4Manifest,
    RawV4Registration,
    TerminalReadV4,
)
from tests.test_raw_episode_v3 import fixture


def _module():
    try:
        from cloud_edge_robot_arm.research import workbench_v4_terminal
    except ImportError:
        pytest.fail("Workbench v4 terminal readback has not been implemented", pytrace=False)
    return workbench_v4_terminal


def _manifest(path, *, job_id="job-a", run_id="run-a"):
    envelope, records = fixture()
    owner = replace(envelope.identity.owner_identity, job_id=job_id, run_id=run_id)
    identity = replace(
        envelope.identity,
        assignment_id=run_id,
        source_kind="ONLINE_CED",
        owner_identity=owner,
    )
    registration = RawV4Registration(
        "a" * 64,
        identity.attempt_id,
        run_id,
        "ONLINE_CED",
        identity.scene_hash,
        identity.asset_hash,
        identity.config_hash,
        dict(identity.source_hashes),
    )
    interval = records.intervals[-1]
    manifest = RawV4Manifest(
        "rgbd.raw-episode.v4",
        "SOURCE_CONSISTENCY_ONLY",
        registration,
        identity,
        {},
        ("INITIALIZE", "ATTACH", "RESET", "SEAL", "DETACH"),
        0,
        0,
        interval.interval_id,
        "e" * 64,
        TerminalReadV4(interval.start, interval.end, 1, 1, 1, 1, "f" * 64),
        "UNCHANGED",
        None,
        None,
        None,
        {},
    )
    path.write_text(_json(manifest) + "\n")
    return manifest


def _wal_family(stopped_db):
    live_db = stopped_db.parent / ("writer-" + stopped_db.name)
    with closing(sqlite3.connect(live_db)) as connection:
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA wal_autocheckpoint=0")
        connection.execute("CREATE TABLE durable_terminal (status TEXT NOT NULL)")
        connection.execute("INSERT INTO durable_terminal VALUES ('RUNNING')")
        connection.commit()
        connection.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        connection.execute("UPDATE durable_terminal SET status='FAILED'")
        connection.commit()
        for suffix in ("", "-wal", "-shm"):
            shutil.copyfile(str(live_db) + suffix, str(stopped_db) + suffix)


def _seal(tmp_path):
    api = _module()
    source = tmp_path / "stopped-workbench"
    source.mkdir()
    manifest = _manifest(source / "manifest.json")
    witness = source / "capture-only-witness.json"
    witness.write_text(json.dumps({"seed": 42, "camera_evidence": []}))
    jobs_db, events_db = source / "jobs.sqlite", source / "events.sqlite"
    for database in (jobs_db, events_db):
        _wal_family(database)
    sealed = api.seal_workbench_v4_terminal_snapshot(
        nonce="d" * 32,
        generation="a" * 64,
        role_bundle_sha256=manifest.identity.role_bundle_hash,
        job_id="job-a",
        run_id="run-a",
        seed=42,
        jobs_db=jobs_db,
        events_db=events_db,
        raw_manifest_path=source / "manifest.json",
        capture_witness_path=witness,
        snapshot_directory=tmp_path / "supervisor-snapshot",
    )
    return api, sealed, manifest


def test_cold_reader_recovers_wal_only_terminal_without_changing_archive(tmp_path):
    api, inputs, _ = _seal(tmp_path)
    archived = {
        path: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in inputs.jobs_db.parent.iterdir()
        if path.is_file()
    }
    with api._open_snapshot(inputs.jobs_db) as connection:
        assert connection.execute("PRAGMA query_only").fetchone()[0] == 1
        assert connection.execute("SELECT status FROM durable_terminal").fetchone()[0] == "FAILED"
    assert archived == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in archived}


def test_external_receipt_digest_and_snapshot_wal_are_required(tmp_path):
    api, inputs, manifest = _seal(tmp_path)
    with pytest.raises(ValueError, match="receipt digest"):
        api.verify_workbench_v4_terminal(
            replace(inputs, receipt_sha256="0" * 64),
            manifest,
            {},
            records=None,
        )
    (inputs.jobs_db.parent / "jobs.sqlite-wal").unlink()
    with pytest.raises(ValueError, match="SQLite file family"):
        api.verify_workbench_v4_terminal(inputs, manifest, {}, records=None)


def test_receipt_attaches_only_to_independent_nonce_and_expected_raw(tmp_path):
    api, inputs, manifest = _seal(tmp_path)
    with pytest.raises(ValueError, match="receipt identity"):
        api.verify_workbench_v4_terminal(
            replace(inputs, nonce="1" * 32),
            manifest,
            {},
            records=None,
        )
    with pytest.raises(ValueError, match="receipt identity"):
        api.verify_workbench_v4_terminal(
            replace(inputs, manifest_sha256="0" * 64),
            manifest,
            {},
            records=None,
        )


def _terminal_job(directory):
    """Write one synthetic handoff using the real SQLite job repository."""
    from dataclasses import asdict

    from cloud_edge_robot_arm.experiments.reproducibility import stable_hash
    from cloud_edge_robot_arm.research.raw_episode_v3 import _digest
    from cloud_edge_robot_arm.simulation_runtime.models import RuntimeJobStatus as Status
    from cloud_edge_robot_arm.simulation_runtime.sqlite_repository import (
        SQLiteSimulationJobRepository,
    )

    api = _module()
    jobs = SQLiteSimulationJobRepository(directory / "job-source.sqlite")
    draft = {
        "backend": "MUJOCO",
        "scenarios": ["S01_NORMAL_STATIC"],
        "control_modes": ["PCSC"],
        "seeds": [42],
        "input_mode": "RGBD",
        "execution_scope": "VISION_CLOSED_LOOP",
        "run_type": "SINGLE",
        "parameter_overrides": {
            "raw_graph_version": "RAW_EPISODE_V4",
            "raw_graph_nonce": "d" * 32,
            "initial_frame_refresh_policy": "CAPTURE_ONLY_V1",
            "plan_reply_age_policy": "ORIGINAL_FRAME_10S_V1",
        },
    }
    basis = {"source_commit": "a" * 40, "source_tree_hash": "b" * 64}
    reproducibility = stable_hash({"normalized_config": draft, **basis})
    manifest_id = "manifest-" + reproducibility[:12]
    job = jobs.create_job(
        run_id="test-run",
        batch_id="",
        backend="MUJOCO",
        scenario_id="S01_NORMAL_STATIC",
        control_mode="PCSC",
        seed=42,
        manifest_id=manifest_id,
        reproducibility_hash=reproducibility,
        draft=draft,
        timeout_seconds=120,
        max_attempts=1,
        artifact_root="software-trial",
        manifest={
            "manifest_id": manifest_id,
            "run_count": 1,
            "reproducibility_hash": reproducibility,
            "normalized_config": draft,
            **basis,
        },
        **basis,
    )

    def transition(before, after, lease_id="", worker_id=""):
        assert jobs.update_status_cas(
            job.job_id,
            expected=before,
            next_status=after,
            reason_code=after.value.lower(),
            worker_id=worker_id,
            lease_id=lease_id,
        )

    transition(Status.CREATED, Status.QUEUED)
    lease = jobs.acquire_lease(worker_id="test-worker", backend="MUJOCO", lease_ttl_seconds=60)
    assert lease is not None
    attempt = jobs.start_attempt(job.job_id, worker_id=lease.worker_id)
    active = [Status.LEASED, Status.STARTING, Status.RUNNING, Status.FINALIZING, Status.FAILED]
    for before, after in pairwise(active):
        transition(before, after, lease.lease_id, lease.worker_id)
    jobs.finish_attempt(job.job_id, attempt=1, result="FAILED", error="", artifact_paths={})
    jobs.release_lease(lease.lease_id)

    open_attempt = {
        "attempt": asdict(attempt),
        "lease_id": lease.lease_id,
        "lease_acquired_at": lease.acquired_at.isoformat(),
    }
    assignment = {
        "job_id": job.job_id,
        "run_id": job.run_id,
        "batch_id": "",
        "backend": "MUJOCO",
        "scenario_id": "S01_NORMAL_STATIC",
        "control_mode": "PCSC",
        "seed": 42,
        "manifest_id": manifest_id,
        "reproducibility_hash": reproducibility,
        "draft": draft,
        "manifest": job.manifest,
    }
    synthetic = _manifest(directory / "unused-template.json", job_id=job.job_id, run_id=job.run_id)
    identity = replace(
        synthetic.identity,
        assignment_hash=_digest(assignment),
        attempt_id="attempt-" + _digest(open_attempt),
        owner_identity=replace(
            synthetic.identity.owner_identity,
            worker_id=lease.worker_id,
            lease_id=lease.lease_id,
            owner_epoch=_digest([job.job_id, job.run_id, lease.worker_id, lease.lease_id, 1]),
        ),
    )
    reset = {"scenario": {"scenario_id": "S01_NORMAL_STATIC", "seed": 42}}
    raw = replace(
        synthetic,
        identity=identity,
        reset_source=reset,
        registration=replace(
            synthetic.registration,
            attempt_id=identity.attempt_id,
            generation_sha256=stable_hash(basis),
        ),
    )
    worker = {
        "scope": "SOURCE_CONSISTENCY_ONLY",
        "assignment_hash_basis": "simulation_job_assignment.v1",
        "attempt_id_basis": "sha256.unique_open_simulation_attempt_and_lease.v1",
        "assignment": json.loads(_json(assignment)),
        "attempt_source": json.loads(_json(open_attempt)),
        "reset_metadata": reset,
        "identity": identity.to_payload(),
        "cross_repository_atomicity": False,
    }
    inputs = api.WorkbenchV4TerminalInputs(
        "d" * 32,
        stable_hash(basis),
        identity.role_bundle_hash,
        job.job_id,
        job.run_id,
        42,
        jobs.database_path,
        directory / "unused-event",
        directory / "unused-receipt",
        "e" * 64,
        "f" * 64,
    )
    return api, inputs, raw, worker


def test_independent_jobs_readback_reconstructs_the_open_attempt(tmp_path):
    api, inputs, manifest, worker = _terminal_job(tmp_path)
    with api._open_snapshot(inputs.jobs_db) as connection:
        acquired, ended, events = api._jobs(connection, inputs, manifest, worker)
    assert acquired < ended
    assert events == {}
    with api._open_snapshot(inputs.jobs_db) as connection:
        with pytest.raises(ValueError, match="nonce"):
            api._jobs(connection, replace(inputs, nonce="1" * 32), manifest, worker)
        with pytest.raises(ValueError, match="source generation"):
            api._jobs(connection, replace(inputs, generation="1" * 64), manifest, worker)
        with pytest.raises(ValueError, match="worker source"):
            api._jobs(connection, inputs, manifest, worker | {"attempt_source": {}})


@pytest.mark.parametrize(
    ("operation", "message"),
    [
        ("UPDATE simulation_jobs SET cancel_requested=1", "terminal job"),
        ("UPDATE simulation_job_leases SET released_at=''", "released lease"),
        ("UPDATE simulation_job_leases SET lease_id='foreign-lease'", "released lease"),
        (
            "INSERT INTO simulation_job_attempts "
            "SELECT job_id,run_id,2,worker_id,started_at,ended_at,result,error,artifact_paths_json "
            "FROM simulation_job_attempts",
            "exactly one Workbench attempt",
        ),
        ("UPDATE simulation_jobs SET max_attempts=2", "terminal job"),
    ],
)
def test_terminal_jobs_reject_wrong_lease_attempt_or_cancel(tmp_path, operation, message):
    api, inputs, manifest, worker = _terminal_job(tmp_path)
    with closing(sqlite3.connect(inputs.jobs_db)) as connection, connection:
        connection.execute(operation)
    with api._open_snapshot(inputs.jobs_db) as connection:
        with pytest.raises(ValueError, match=message):
            api._jobs(connection, inputs, manifest, worker)


@pytest.mark.parametrize("camera_path", ["fresh", "captured", "taken"])
def test_sqlite_capture_adoption_and_budget_have_their_original_owner(
    tmp_path, monkeypatch, camera_path
):
    from datetime import timedelta

    from cloud_edge_robot_arm.contracts.models import ActionResult, RobotState
    from cloud_edge_robot_arm.repositories.event_autonomy.visual_capture_only import (
        InitialFrameCaptureOrigin,
        InitialFrameCaptureResult,
    )
    from cloud_edge_robot_arm.repositories.event_autonomy.visual_verification import (
        camera_source_descriptor_sha256,
    )
    from cloud_edge_robot_arm.research.raw_episode_v3 import FrameAcquisitionV3, _digest
    from cloud_edge_robot_arm.research.raw_episode_v4 import CommandEndV4, StopReturnV4
    from cloud_edge_robot_arm.vision.observations import RGBDObservation
    from tests.test_operational_windows import captured, exercise
    from tests.test_workbench_initial_frame_refresh import configure_refresh
    from tests.test_workbench_registered_plan_skills import SKILLS, feed_plan

    api = _module()
    configure_refresh(monkeypatch)

    def observe(module, runtime, clock, worker, jobs, job):
        observation = captured(runtime)
        robot = RobotState(connected=True)
        clock.now = 1_000_000_000
        claim = runtime.reserve_plan(robot)
        definition = runtime.bootstrap.definition
        draft, _, _ = feed_plan(monkeypatch, definition.user_instruction, observation, SKILLS)
        draft.observation_evidence.update(
            model_snapshot_hash=definition.model_snapshot_hash,
            role_bundle_hash=definition.role_bundle_hash,
        )
        clock.now = 4_500_000_000 if camera_path == "fresh" else 6_000_000_000
        runtime.complete_plan(claim, draft, robot)
        checks = runtime.take_plan_reply_clock_checks(claim)
        contract, publication = runtime.adopt_plan(robot)
        jobs.append_event(
            job.job_id,
            event_type="rgbd_episode_evidence",
            source="rgbd_visual",
            payload={
                "layer": "WORKER_ORIGINAL_PLAN_ADOPTED",
                "contract": contract.model_dump(mode="json"),
                "source_publication": publication.to_payload(),
                "execution_admitted": False,
            },
        )
        repo = runtime.source.event_repository
        raw = _manifest(tmp_path / "synthetic-template.json", job_id=job.job_id, run_id=job.run_id)
        identity = replace(
            raw.identity,
            episode_id=runtime.episode_id,
            owner_identity=publication.identity,
            role_bundle_hash=definition.role_bundle_hash,
            model_snapshot_hash=definition.model_snapshot_hash,
            source_hashes=dict(definition.source_hashes),
        )
        safe_stop = ActionResult(
            success=True,
            action_id="test-stop",
            action_type="SAFE_STOP",
            started_at=observation.captured_at,
            finished_at=observation.captured_at,
            duration_ms=0,
            state_after={"estop_engaged": True, "stopped": True},
            details={"physics_steps": 0},
        ).model_dump(mode="json")
        _, template = fixture()
        physics = template.physics[-1].post_state_payload
        command_end = CommandEndV4(1, physics, _digest(physics))
        manifest = replace(
            raw,
            identity=identity,
            variant="SAFE_STOP_LATCH",
            hold_end=command_end,
            emergency_end=command_end,
            stop_return=StopReturnV4(
                "test-stop",
                raw.terminal.start,
                1,
                1,
                safe_stop,
            ),
            source_lifecycle=("INITIALIZE", "ATTACH", "RESET", "SEAL"),
        )
        age = module._initial_frame_age_for_capture_only(observation)
        witness = {
            "seed": job.seed,
            "owner_exit": {
                "lifecycle": ["INITIALIZE", "ATTACH", "RESET", "SEAL", "DETACH", "SHUTDOWN"],
                "attempted_faults": 0,
                "provenance_violations": 0,
            },
            "camera_evidence": [
                {
                    "source_only": False,
                    "physics_step": 120,
                    "taken": None,
                    "frame_id": observation.frame_id,
                    "frame_sha256": observation.checksum_sha256,
                }
            ],
            "terminal_reason": "WORKER_CAPTURE_ONLY_ORIGINAL_NOT_EXPIRED",
            "fresh_original_age": age,
        }

        def camera_item(rgbd, name, role, seq):
            boundary = replace(
                template.intervals[-1],
                interval_id=f"test-acquisition-boundary-{seq}",
                record_seq=seq,
                identity=identity,
                kind="ACQUISITION",
                start_step=120,
                end_step=120,
                start_sim_time_s=0.5,
                end_sim_time_s=0.5,
            )
            frame = FrameAcquisitionV3(
                seq,
                identity,
                name,
                boundary.interval_id,
                rgbd.model_dump(mode="json"),
                None,
                "c" * 64,
                ("c" * 64,) * 3,
                {},
                role,
                None,
                None,
                {},
            )
            return boundary, frame

        old_boundary, old_frame = camera_item(observation, "test-acquisition-original", "ONLINE", 1)
        records = replace(
            template,
            intervals=(old_boundary,),
            frames=(old_frame,),
            actions=(),
            joins=(),
        )
        for entry in (
            {"layer": "SAFE_STOP", "action": safe_stop},
            {"layer": "OBSERVATION", **observation.evidence()},
            {"layer": "WORKER_PLAN_REPLY_CLOCK", "call_index": 1, "checks": checks},
            {
                "layer": "MODEL_RETURN",
                "call_index": 1,
                "raw_text": draft.raw_text,
                "request_observation_id": observation.observation_id,
                "parse_error": draft.parse_error,
                "evidence": draft.observation_evidence,
            },
        ):
            jobs.append_event(
                job.job_id,
                event_type="rgbd_episode_evidence",
                source="rgbd_visual",
                payload=entry,
            )
        if camera_path != "fresh":
            origin = InitialFrameCaptureOrigin(
                task_id=contract.task_id,
                bootstrap_id=definition.bootstrap_id,
                original_plan_hash=publication.original_plan_hash,
                initial_checkpoint_hash=publication.checkpoint.checkpoint_hash,
                prior_publication_hash=publication.digest(),
                original_observation_sha256=age["observation_sha256"],
                original_acquisition_id="test-acquisition-original",
                original_frame_id=observation.frame_id,
                camera_source_sha256=camera_source_descriptor_sha256(observation),
                raw_identity_sha256=identity.digest(),
                capture_window_id=age["capture_window_id"],
                lower_age_ns=age["lower_age_ns"],
                upper_age_ns=age["upper_age_ns"],
            )
            reserved = repo._reserve_initial_frame_capture(origin)
            assert reserved is not None
            taken = repo._take_initial_frame_capture(reserved)
            assert taken is not None and taken.status == "TAKEN"
            if camera_path == "captured":
                fresh = RGBDObservation.model_validate(
                    observation.model_dump(mode="json")
                    | {
                        "frame_id": "test-frame-fresh",
                        "observation_id": "test-frame-fresh",
                        "captured_at": observation.captured_at + timedelta(seconds=6),
                        "checksum_sha256": "",
                    }
                )
                new_boundary, new_frame = camera_item(fresh, "test-acquisition-fresh", "SOURCE", 2)
                records = replace(
                    records,
                    intervals=(old_boundary, new_boundary),
                    frames=(old_frame, new_frame),
                )
                raw_frame = new_frame.to_payload()
                result = InitialFrameCaptureResult(
                    acquisition_id=new_frame.acquisition_id,
                    frame_id=fresh.frame_id,
                    observation_sha256=_digest(fresh.model_dump(mode="json")),
                    media_sha256=fresh.checksum_sha256,
                    raw_acquisition_sha256=_digest(
                        {k: v for k, v in raw_frame.items() if k not in {"identity", "file_hashes"}}
                    ),
                    camera_source_sha256=origin.camera_source_sha256,
                    capture_window_id="test-frame-2-window",
                    capture_lower_ns=6_000_000_000,
                    capture_upper_ns=6_000_000_500,
                )
                witness["terminal_reason"] = "WORKER_CAPTURE_ONLY_COMPLETED"
                witness["camera_evidence"].append(
                    {
                        "source_only": True,
                        "physics_step": 120,
                        "frame_id": fresh.frame_id,
                        "frame_sha256": fresh.checksum_sha256,
                        "taken": {
                            "claim_id": origin.claim_id,
                            "record_hash": taken.digest(),
                            "boottime_ns": 6_000_000_010,
                        },
                    }
                )
                completed = repo._advance_initial_frame_capture(taken, captured=result)
                assert completed is not None
                payload = completed.model_dump(mode="json")
            else:
                # A forged completion on the jobs side cannot replace the terminal ticket in events.
                payload = taken.model_dump(mode="json")
            jobs.append_event(
                job.job_id,
                event_type="rgbd_episode_evidence",
                source="rgbd_visual",
                payload={"layer": "WORKER_INITIAL_FRAME_CAPTURE_ONLY", "receipt": payload},
            )
        return manifest, records, witness

    observed, (jobs, job, _, _, _, _, events), _ = exercise(monkeypatch, tmp_path, observe)
    manifest, records, witness = observed
    (attempt,) = jobs.list_attempts(job.run_id)
    (lease,) = jobs.list_leases(job.run_id)
    with api._open_snapshot(jobs.database_path) as connection:
        history = api._job_history(connection, manifest.identity.owner_identity)
    with api._open_snapshot(events.path) as connection:
        if camera_path == "taken":
            with pytest.raises(ValueError, match="terminal capture ticket"):
                api._events(connection, history, manifest, lease.acquired_at, attempt.ended_at)
            return
        bootstrap, original, publications, ticket = api._events(
            connection,
            history,
            manifest,
            lease.acquired_at,
            attempt.ended_at,
        )
    assert bootstrap.terminal_reason == "original_adopted"
    assert original.identity == manifest.identity.owner_identity
    assert len(publications) == (1 if camera_path == "fresh" else 2)
    assert ticket is None if camera_path == "fresh" else ticket.status == "CAPTURED"

    outcome = api._capture_path(records, manifest, bootstrap, ticket, witness, history, job.seed)
    assert outcome == (
        "ORIGINAL_FRESH_NO_TICKET" if camera_path == "fresh" else "CAPTURED_WITH_OBSERVED_TAKEN"
    )
    with pytest.raises(ValueError, match="detach and shutdown"):
        api._capture_path(
            records,
            manifest,
            bootstrap,
            ticket,
            witness | {"owner_exit": {"lifecycle": ["INITIALIZE", "ATTACH", "RESET", "SEAL"]}},
            history,
            job.seed,
        )
    if camera_path == "captured":
        witness["camera_evidence"][1]["taken"]["boottime_ns"] = 6_000_000_500
        with pytest.raises(ValueError, match="observed TAKEN"):
            api._capture_path(records, manifest, bootstrap, ticket, witness, history, job.seed)
