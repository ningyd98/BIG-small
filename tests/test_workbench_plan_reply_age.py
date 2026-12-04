"""Software-only coverage for the Workbench cloud PLAN reply window."""

import pytest
from pydantic import ValidationError

from cloud_edge_robot_arm.cloud.planning.models import PlannerDraft
from cloud_edge_robot_arm.contracts.models import RobotState
from cloud_edge_robot_arm.research.operational_time_v1 import OperationalTimeError
from cloud_edge_robot_arm.simulation_workbench.models import ExperimentDraft
from tests import test_phase11_1_simulation_runtime as runtime_fixture
from tests.test_operational_windows import captured, exercise

POLICY_PARAMETER = "plan_reply_age_policy"
TEN_SECONDS = "ORIGINAL_FRAME_10S_V1"


@pytest.mark.parametrize("value", [10, True, "ORIGINAL_FRAME_15S_V1"])
def test_workbench_rejects_unsupported_plan_reply_age_policy(value):
    kwargs = dict(
        backend="MUJOCO",
        input_mode="RGBD",
        execution_scope="VISION_CLOSED_LOOP",
        parameter_overrides={POLICY_PARAMETER: value},
    )
    with pytest.raises(ValidationError, match="PLAN reply age policy"):
        ExperimentDraft.model_validate(runtime_fixture._draft(**kwargs))


def test_workbench_rejects_plan_reply_age_policy_for_legacy_draft():
    with pytest.raises(ValidationError, match="PLAN reply age policy"):
        ExperimentDraft.model_validate(
            runtime_fixture._draft(parameter_overrides={POLICY_PARAMETER: TEN_SECONDS})
        )


@pytest.fixture
def ten_seconds_on_enqueued_job(monkeypatch):
    make_draft = runtime_fixture._draft

    def configure(**overrides):
        draft = make_draft(**overrides)
        draft["parameter_overrides"] = {
            **draft["parameter_overrides"],
            POLICY_PARAMETER: TEN_SECONDS,
        }
        return draft

    monkeypatch.setattr(runtime_fixture, "_draft", configure)


def reserve(runtime, counter):
    robot = RobotState(connected=True)
    observation = captured(runtime)
    counter.now = 1_000_000_000
    claim = runtime.reserve_plan(robot)
    definition = runtime.bootstrap.definition
    draft = PlannerDraft(
        raw_text="SOFTWARE_ONLY unusable reply",
        parsed_json={"_sentinel": "REQUEST_MORE_OBSERVATION"},
        observation_evidence={
            **observation.evidence(),
            "model_snapshot_hash": definition.model_snapshot_hash,
            "role_bundle_hash": definition.role_bundle_hash,
        },
    )
    return robot, observation, claim, draft


@pytest.mark.parametrize("frame_age_ns", [5_001_000_000, 9_999_000_000, 10_000_000_000])
def test_original_plan_reply_may_be_recorded_through_ten_seconds(
    monkeypatch, tmp_path, ten_seconds_on_enqueued_job, frame_age_ns
):
    def run(module, runtime, counter, *args):
        robot, observation, claim, draft = reserve(runtime, counter)
        before = runtime.bootstrap
        counter.now = frame_age_ns
        runtime.complete_plan(claim, draft, robot)

        after = runtime.bootstrap
        assert after.revision == before.revision + 1
        assert after.pending_claim_id is None
        assert not after.planning_source_usable
        completed = after.to_payload()["history"][-1]["request"]
        task, reply = completed["operational_windows"]
        assert task["kind"] == "bootstrap"
        assert reply["plan_claim_id"] == claim
        assert reply["observation_sha256"] == module._observation_key(observation)
        assert set(age["max_age_ns"] for age in reply["age_constraints"]) == {10_000_000_000}
        assert module._check_observation(observation, "grounding") is False
        assert module._check_reference(reply).status == "UNKNOWN"
        checks = runtime.take_plan_reply_clock_checks(claim)
        assert [entry["phase"] for entry in checks] == ["WORKER_COMPLETE", "SQLITE_COMMIT"]
        for entry in checks:
            assert entry["clock"] == "CLOCK_BOOTTIME"
            assert entry["status"] == "VALID"
            frame_age = next(age for age in entry["ages"] if age["origin"] == "plan_reply_capture")
            assert frame_age["lower_age_ns"] == frame_age_ns == frame_age["upper_age_ns"]
        with pytest.raises(RuntimeError, match="planning claim is not owned"):
            runtime.complete_plan(claim, draft, robot)

    exercise(monkeypatch, tmp_path, run)


def test_expired_plan_reply_is_refused_before_sqlite(
    monkeypatch, tmp_path, ten_seconds_on_enqueued_job
):
    def run(module, runtime, counter, *args):
        robot, observation, claim, draft = reserve(runtime, counter)
        before = runtime.bootstrap
        counter.now = 10_001_000_000
        with pytest.raises(RuntimeError, match="original enclosing effect window expired"):
            runtime.complete_plan(claim, draft, robot)
        assert runtime.bootstrap.digest() == before.digest()
        assert module._check_observation(observation, "grounding") is False

    exercise(monkeypatch, tmp_path, run)


@pytest.mark.parametrize("failure", ["age", "parent", "frame", "lease"])
def test_sqlite_commit_rejects_expired_or_changed_plan_reply_source(
    monkeypatch, tmp_path, ten_seconds_on_enqueued_job, failure
):
    def run(module, runtime, counter, *args):
        robot, _, claim, draft = reserve(runtime, counter)
        before = runtime.bootstrap
        repository_class = type(runtime.source.event_repository)
        transition = repository_class.transition_visual_bootstrap_if_current
        observed = []

        def before_commit(repository, *, request):
            raw = request.to_payload()
            reply = raw["operational_windows"][-1]
            observed.append(raw["kind"])
            if failure == "age":
                counter.now = 10_001_000_000
            elif failure == "parent":
                reply["parents"] = [reply["original_capture_window_id"]]
            elif failure == "frame":
                draft_copy = draft.model_dump(mode="json")
                draft_copy["observation_evidence"]["frame_id"] = "wrong-source"
                raw["draft"] = draft_copy
            elif failure == "lease":
                reply["lease_id"] = "wrong-source"
            if failure != "age":
                request = type(request).from_payload(raw)
            return transition(repository, request=request)

        with monkeypatch.context() as clone:
            clone.setattr(repository_class, "transition_visual_bootstrap_if_current", before_commit)
            counter.now = 9_999_000_000
            with pytest.raises((OperationalTimeError, ValueError)):
                runtime.complete_plan(claim, draft, robot)
        assert observed == ["COMPLETE_PLAN"]
        assert runtime.bootstrap.digest() == before.digest()
        checks = runtime.take_plan_reply_clock_checks(claim)
        assert checks[0]["status"] == "VALID"
        if failure == "age":
            assert checks[-1]["phase"] == "SQLITE_COMMIT"
            assert checks[-1]["status"] == "INVALID"
            assert checks[-1]["reason"] == "original_age_exhausted"
        else:
            assert len(checks) == 1

    exercise(monkeypatch, tmp_path, run)
