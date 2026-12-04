"""Workbench initial-frame refresh with actual job startup and SQLite."""

import pytest
from pydantic import ValidationError

from cloud_edge_robot_arm.simulation_workbench.models import ExperimentDraft
from tests import test_phase11_1_simulation_runtime as runtime_fixture
from tests.test_operational_windows import exercise

REFRESH_PARAMETER = "initial_frame_refresh_policy"
CAPTURE_ONLY = "CAPTURE_ONLY_V1"
TEN_SECOND_PLAN = {"plan_reply_age_policy": "ORIGINAL_FRAME_10S_V1"}
ENABLED_PARAMETERS = {**TEN_SECOND_PLAN, REFRESH_PARAMETER: CAPTURE_ONLY}


def closed_loop_draft(parameters):
    return runtime_fixture._draft(
        backend="MUJOCO",
        input_mode="RGBD",
        execution_scope="VISION_CLOSED_LOOP",
        parameter_overrides=parameters,
    )


@pytest.mark.parametrize("value", [True, 1, "CAPTURE_ONLY_V2", ""])
def test_refresh_policy_requires_exact_version(value):
    with pytest.raises(ValidationError, match="initial frame refresh policy"):
        ExperimentDraft.model_validate(
            closed_loop_draft({**TEN_SECOND_PLAN, REFRESH_PARAMETER: value})
        )


def test_refresh_policy_requires_the_registered_ten_second_plan():
    with pytest.raises(ValidationError, match="initial frame refresh policy"):
        ExperimentDraft.model_validate(closed_loop_draft({REFRESH_PARAMETER: CAPTURE_ONLY}))


@pytest.mark.parametrize("parameters", [TEN_SECOND_PLAN, ENABLED_PARAMETERS])
def test_actual_worker_reads_refresh_policy_from_original_manifest(
    monkeypatch, tmp_path, parameters
):
    original = runtime_fixture._draft

    def configure(**overrides):
        draft = original(**overrides)
        draft["parameter_overrides"] = {**draft["parameter_overrides"], **parameters}
        return draft

    monkeypatch.setattr(runtime_fixture, "_draft", configure)

    def run(_module, runtime, _clock, _worker, jobs, job):
        current = jobs.get_job(job.job_id)
        recorded = current.manifest["normalized_config"]["parameter_overrides"]
        assert recorded == current.draft["parameter_overrides"]
        assert recorded.get(REFRESH_PARAMETER) == parameters.get(REFRESH_PARAMETER)
        assert runtime.initial_frame_refresh_enabled is (REFRESH_PARAMETER in parameters)

    exercise(monkeypatch, tmp_path, run)


def configure_refresh(monkeypatch):
    original = runtime_fixture._draft

    def configure(**overrides):
        draft = original(**overrides)
        draft["parameter_overrides"] = {**draft["parameter_overrides"], **ENABLED_PARAMETERS}
        return draft

    monkeypatch.setattr(runtime_fixture, "_draft", configure)


@pytest.mark.parametrize("age_ns", [4_999_999_999, 5_000_000_000, 5_000_000_001])
def test_refresh_requires_provable_expiry_of_the_registered_original_capture(
    monkeypatch, tmp_path, age_ns
):
    from tests.test_operational_windows import captured

    configure_refresh(monkeypatch)

    def run(module, runtime, clock, *_rest):
        observation = captured(runtime)
        clock.now = age_ns
        report = module._initial_frame_age_for_capture_only(observation)
        assert report["observation_sha256"] == module._observation_key(observation)
        assert report["lower_age_ns"] == report["upper_age_ns"] == age_ns
        assert report["stale"] is (age_ns > 5_000_000_000)
        with pytest.raises(RuntimeError, match="actual original frame"):
            module._initial_frame_age_for_capture_only(
                observation.model_copy(update={"frame_id": "not-the-owned-frame"})
            )

    exercise(monkeypatch, tmp_path, run)


def adopt_for_refresh(monkeypatch, runtime, clock):
    from cloud_edge_robot_arm.contracts.models import RobotState
    from tests.test_operational_windows import captured
    from tests.test_workbench_registered_plan_skills import SKILLS, feed_plan

    robot = RobotState(connected=True)
    original_frame = captured(runtime)
    clock.now = 1_000_000_000
    plan = runtime.reserve_plan(robot)
    definition = runtime.bootstrap.definition
    draft, _, _ = feed_plan(monkeypatch, definition.user_instruction, original_frame, SKILLS)
    draft.observation_evidence.update(
        model_snapshot_hash=definition.model_snapshot_hash,
        role_bundle_hash=definition.role_bundle_hash,
    )
    clock.now = 5_000_000_001
    runtime.complete_plan(plan, draft, robot)
    _, publication = runtime.adopt_plan(robot)
    return robot, original_frame, publication


@pytest.mark.parametrize("boundary", ["race", "rollback", "cancelled"])
def test_capture_only_budget_and_claim_are_an_atomic_sqlite_write(
    monkeypatch, tmp_path, boundary
):
    configure_refresh(monkeypatch)

    def run(module, runtime, clock, *_rest):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier

        from cloud_edge_robot_arm.repositories.event_autonomy.sqlite import (
            SQLiteEventAutonomyRepository,
        )
        from cloud_edge_robot_arm.repositories.event_autonomy.visual_capture_only import (
            InitialFrameCaptureOrigin,
            InitialFrameCaptureResult,
        )
        from cloud_edge_robot_arm.repositories.event_autonomy.visual_verification import (
            camera_source_descriptor_sha256,
        )

        robot, observation, before = adopt_for_refresh(monkeypatch, runtime, clock)
        age = module._initial_frame_age_for_capture_only(observation)
        repository = runtime.source.event_repository
        origin = InitialFrameCaptureOrigin(
            task_id=before.identity.task_id,
            bootstrap_id=runtime.bootstrap.definition.bootstrap_id,
            original_plan_hash=before.original_plan_hash,
            initial_checkpoint_hash=before.checkpoint.checkpoint_hash,
            prior_publication_hash=before.digest(),
            original_observation_sha256=age["observation_sha256"],
            original_acquisition_id="software-acquisition-1",
            original_frame_id=observation.frame_id,
            camera_source_sha256=camera_source_descriptor_sha256(observation),
            raw_identity_sha256="7" * 64,
            capture_window_id=age["capture_window_id"],
            lower_age_ns=age["lower_age_ns"],
            upper_age_ns=age["upper_age_ns"],
        )
        if boundary == "rollback":
            publish = type(repository)._visual_store_record_locked

            def fail_after_insert(repo, publication):
                publish(repo, publication)
                raise RuntimeError("injected fault before transaction commit")

            with monkeypatch.context() as context:
                context.setattr(type(repository), "_visual_store_record_locked", fail_after_insert)
                with pytest.raises(RuntimeError, match="injected fault"):
                    repository._reserve_initial_frame_capture(origin)
            assert repository.get_initial_frame_capture(origin.task_id) is None
            assert runtime.publication.digest() == before.digest()
            return

        def concurrently(operation, value):
            second = SQLiteEventAutonomyRepository(repository.path)
            barrier = Barrier(2)

            def race(connection):
                barrier.wait(timeout=5)
                return getattr(connection, operation)(value)

            try:
                with ThreadPoolExecutor(max_workers=2) as pool:
                    outcomes = list(pool.map(race, (repository, second)))
                [winner] = [receipt for receipt in outcomes if receipt is not None]
                assert outcomes.count(None) == 1
                return winner
            finally:
                second.close()

        reserved = concurrently("_reserve_initial_frame_capture", origin)
        assert reserved.status == "RESERVED"
        assert reserved.origin == origin
        after = runtime.publication
        assert reserved.produced_publication_hash == after.digest()
        assert after.checkpoint.checkpoint_hash == before.checkpoint.checkpoint_hash
        assert after.owner_revision == before.owner_revision + 1
        assert after.verification_budget.revision == before.verification_budget.revision + 1
        assert runtime.verification_state.remaining_reobservations == (
            before.verification_budget.state.remaining_reobservations - 1
        )
        assert repository._reserve_initial_frame_capture(origin) is None
        if boundary == "cancelled":
            repository.save_state(origin.task_id, "CANCELLED", "software cancellation control")
            assert repository._take_initial_frame_capture(reserved) is None
            assert repository.get_initial_frame_capture(origin.task_id).status == "RESERVED"
            assert repository._reserve_initial_frame_capture(origin) is None
            return
        taken = concurrently("_take_initial_frame_capture", reserved)
        assert taken.status == "TAKEN"
        assert repository._take_initial_frame_capture(reserved) is None
        assert runtime.publication.digest() == after.digest()
        assert runtime.check_active(robot).job_id == before.identity.job_id
        result = InitialFrameCaptureResult(
            acquisition_id="software-acquisition-2",
            frame_id="software-frame-2",
            observation_sha256="d" * 64,
            media_sha256="e" * 64,
            raw_acquisition_sha256="f" * 64,
            camera_source_sha256=origin.camera_source_sha256,
            capture_window_id="software-capture-window-2",
            capture_lower_ns=5_001_000_000,
            capture_upper_ns=5_010_000_000,
        )
        reused = result.model_copy(update={"frame_id": origin.original_frame_id})
        with pytest.raises(ValidationError, match="repeats the original frame"):
            repository._advance_initial_frame_capture(taken, captured=reused)
        assert repository.get_initial_frame_capture(origin.task_id).status == "TAKEN"
        completed = repository._advance_initial_frame_capture(taken, captured=result)
        assert completed.status == "CAPTURED"
        assert repository._advance_initial_frame_capture(taken, captured=result) is None
        assert repository.get_initial_frame_capture(origin.task_id) == completed
        assert runtime.publication.digest() == after.digest()

    exercise(monkeypatch, tmp_path, run)


def test_capture_only_run_stops_before_any_tracker_or_skill(monkeypatch):
    from types import SimpleNamespace

    from cloud_edge_robot_arm.vision import execution

    events = []
    recorder = SimpleNamespace(
        bind_worker_source=lambda _: events.append("bound"),
        capture=lambda *, source_only: events.append(("camera", source_only)) or "new-frame",
    )
    runtime = SimpleNamespace(
        initial_frame_refresh_enabled=True,
        adopt_plan=lambda _: (
            SimpleNamespace(model_dump=lambda **_: {}),
            SimpleNamespace(to_payload=lambda: {}),
        ),
        reserve_initial_frame_capture=lambda *_: events.append("reserved") or "id",
        begin_initial_frame_capture=lambda _, _robot: events.append("taken"),
        complete_initial_frame_capture=lambda *_: (
            events.append("completed") or SimpleNamespace(model_dump=lambda **_: {})
        ),
        verification_state=None,
    )
    run = object.__new__(execution._VisualEpisode)
    run.worker_runtime = runtime
    run.observation = "old-frame"
    run.robot = SimpleNamespace(get_state=lambda: "safe-robot")
    run.policy = SimpleNamespace(raw_recorder=recorder, output_dir=None)
    run.records = []
    run.count = 1
    run.wait_clock = None
    run.supervision = None
    run.check_active = lambda: None
    run.validate_role_boundary = lambda: None

    def unexpected(*args, **kwargs):
        pytest.fail("capture-only Workbench reached the executable tracker")

    monkeypatch.setattr(execution, "make_target_tracker", unexpected)
    with pytest.raises(execution._EpisodeStopped, match="WORKER_CAPTURE_ONLY_COMPLETED"):
        run.run_worker_online(SimpleNamespace(observation_evidence={}))
    assert events == ["bound", "reserved", "taken", ("camera", True), "completed"]
    assert run.observation == "old-frame"
    assert run.count == 2


@pytest.mark.parametrize("changed_side", ["draft", "manifest"])
def test_worker_refuses_a_capture_only_registration_missing_from_either_source(
    monkeypatch, tmp_path, changed_side
):
    import json

    from tests.test_visual_worker_factory import software_factory

    configure_refresh(monkeypatch)
    repo, job, worker, calls, *_unused, events = software_factory(monkeypatch, tmp_path)
    try:
        assert job.draft["parameter_overrides"][REFRESH_PARAMETER] == CAPTURE_ONLY
        column = "draft_json" if changed_side == "draft" else "manifest_json"
        document = job.draft if changed_side == "draft" else job.manifest
        config = document if changed_side == "draft" else document["normalized_config"]
        del config["parameter_overrides"][REFRESH_PARAMETER]
        del config["parameter_overrides"]["plan_reply_age_policy"]
        with repo._connect() as conn:
            conn.execute(
                f"UPDATE simulation_jobs SET {column}=? WHERE job_id=?",
                (json.dumps(document), job.job_id),
            )
        assert worker.poll_once()
        assert "initialize" not in calls and "episode" not in calls
        assert not events._conn.execute("SELECT 1 FROM visual_bootstraps").fetchall()
    finally:
        events.close()
