"""Offline control of the Workbench-owned first-frame deadline with real SQLite."""

from datetime import UTC, datetime

import pytest

from cloud_edge_robot_arm.contracts.models import RobotState
from cloud_edge_robot_arm.edge.evidence.conditions import OnlineEvidenceSnapshot
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from cloud_edge_robot_arm.repositories.event_autonomy.visual_owner import digest
from tests.test_operational_windows import captured, exercise
from tests.test_workbench_registered_plan_skills import SKILLS, feed_plan
from tests.test_workbench_plan_reply_age import ten_seconds_on_enqueued_job  # noqa: F401


@pytest.mark.parametrize(
    ("age_ns", "can_reobserve"),
    [(4_999_999_999, True), (5_000_000_000, True), (5_000_000_001, False), (5_100_000_000, False)],
)
@pytest.mark.usefixtures("ten_seconds_on_enqueued_job")
def test_adopted_cloud_return_needs_fresh_original_frame(
    monkeypatch, tmp_path, age_ns, can_reobserve
):
    def run(module, runtime, counter, *args):
        robot = RobotState(connected=True)
        old = captured(runtime)
        counter.now = 1_000_000_000
        plan_claim = runtime.reserve_plan(robot)
        definition = runtime.bootstrap.definition
        draft, _, _ = feed_plan(monkeypatch, definition.user_instruction, old, SKILLS)
        assert draft.parse_error is None and draft.parsed_json
        draft.observation_evidence.update(
            model_snapshot_hash=definition.model_snapshot_hash,
            role_bundle_hash=definition.role_bundle_hash,
        )
        counter.now = age_ns
        runtime.complete_plan(plan_claim, draft, robot)
        assert runtime.take_plan_reply_clock_checks(plan_claim)[-1]["status"] == "VALID"
        contract, initial = runtime.adopt_plan(robot)
        assert runtime.is_adopted
        state = runtime.verification_state
        assert state.remaining_reobservations > 0
        step_id = contract.steps[0].step_id
        args = dict(step_id=step_id, phase="CLOUD_RETURN", execution_contract=contract)
        snapshot = OnlineEvidenceSnapshot(
            old, robot, {}, contract.plan_version, contract.command_seq,
            initial.checkpoint.checkpoint_hash,
        )
        event_key = digest(["worker-route", "CLOUD_RETURN", step_id, 1, old.frame_id, initial.digest()])
        events = runtime.source.event_repository

        if not can_reobserve:
            with pytest.raises(RuntimeError, match="original condition acquisition window unavailable"):
                runtime.route(snapshot, **args)
            assert events.get_visual_verification_route(contract.task_id, event_key) is None
            assert runtime.publication.digest() == initial.digest()
            assert runtime.verification_state.remaining_reobservations == state.remaining_reobservations
            with pytest.raises(RuntimeError, match="no new owned ordinary reobservation claim"):
                runtime.reserve_capture(robot)
            return

        route = runtime.route(snapshot, **args)
        assert (route.write_disposition, route.record.route) == ("NEW_COMMIT", "REOBSERVE")
        assert events.get_visual_verification_route(contract.task_id, event_key).digest() == route.record.digest()
        claim = runtime.reserve_capture(robot)
        counter.now += 1_000_000
        payload = old.model_dump(mode="json")
        payload.update(
            frame_id="fixture-fresh-owned-frame",
            observation_id="fixture-fresh-owned-frame",
            captured_at=datetime.now(UTC).isoformat(),
            checksum_sha256="",
        )
        returned = RGBDObservation.model_validate(payload)
        runtime.complete_capture(claim, returned, robot)
        assert module._check_observation(returned, "condition") is True
        assert runtime.verification_state.remaining_reobservations == state.remaining_reobservations - 1
        with pytest.raises(RuntimeError, match="no new owned ordinary reobservation claim"):
            runtime.reserve_capture(robot)

    exercise(monkeypatch, tmp_path, run)
