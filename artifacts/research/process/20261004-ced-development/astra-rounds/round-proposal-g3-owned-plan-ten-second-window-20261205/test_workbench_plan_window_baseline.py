import pytest
from tests.test_operational_windows import captured, exercise

from cloud_edge_robot_arm.cloud.planning.models import PlannerDraft
from cloud_edge_robot_arm.contracts.models import RobotState
from cloud_edge_robot_arm.research.operational_time_v1 import OperationalTimeError


def reserve(runtime, counter):
    robot = RobotState(connected=True)
    observation = captured(runtime)
    counter.now = 1_000_000_000
    claim = runtime.reserve_plan(robot)
    draft = PlannerDraft(
        raw_text="SOFTWARE_ONLY controlled unusable reply",
        parsed_json={"_sentinel": "REQUEST_MORE_OBSERVATION"},
        observation_evidence={
            **observation.evidence(),
            "model_snapshot_hash": runtime.bootstrap.definition.model_snapshot_hash,
            "role_bundle_hash": runtime.bootstrap.definition.role_bundle_hash,
        },
    )
    return robot, claim, draft


@pytest.mark.parametrize(
    "completion_ns",
    [4_999_000_000, 5_000_000_000, 5_001_000_000, 9_999_000_000, 10_000_000_000, 10_001_000_000],
)
def test_legacy_plan_completion_uses_original_capture_age(monkeypatch, tmp_path, completion_ns):
    def run(module, runtime, counter, *args):
        robot, claim, draft = reserve(runtime, counter)
        pending = runtime.bootstrap
        counter.now = completion_ns
        if completion_ns <= 5_000_000_000:
            runtime.complete_plan(claim, draft, robot)
            after = runtime.bootstrap
            assert after.revision == pending.revision + 1
            assert after.pending_claim_id is None and not after.planning_source_usable
        else:
            with pytest.raises(RuntimeError, match="original enclosing effect window expired"):
                runtime.complete_plan(claim, draft, robot)
            assert runtime.bootstrap.digest() == pending.digest()

    exercise(monkeypatch, tmp_path, run)


def test_legacy_transaction_rechecks_original_capture_age(monkeypatch, tmp_path):
    def run(module, runtime, counter, *args):
        robot, claim, draft = reserve(runtime, counter)
        pending = runtime.bootstrap
        repository_class = type(runtime.source.event_repository)
        transition = repository_class.transition_visual_bootstrap_if_current
        observed_kinds = []

        def after_finish(repository, *, request):
            kind = request.to_payload()["kind"]
            observed_kinds.append(kind)
            if kind == "COMPLETE_PLAN":
                counter.now = 5_001_000_000
            return transition(repository, request=request)

        with monkeypatch.context() as clone:
            clone.setattr(repository_class, "transition_visual_bootstrap_if_current", after_finish)
            counter.now = 4_999_000_000
            with pytest.raises(
                OperationalTimeError,
                match="original transition obligations unavailable or exhausted",
            ):
                runtime.complete_plan(claim, draft, robot)
        assert observed_kinds == ["COMPLETE_PLAN"]
        assert runtime.bootstrap.digest() == pending.digest()

    exercise(monkeypatch, tmp_path, run)
