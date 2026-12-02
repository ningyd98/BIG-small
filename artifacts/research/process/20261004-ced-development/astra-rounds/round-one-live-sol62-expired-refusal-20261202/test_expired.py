"""Check expiry evidence and distinguish safety holds from recovery commands."""

import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from read_expired import check_age, check_commands, validate_terminal  # noqa: E402
from run_expired import TTL_REFUSAL, wait_for_expiry  # noqa: E402

TIME = datetime(2026, 12, 2, tzinfo=UTC)
PREFIX = ("move_above", "approach", "grasp")


@pytest.mark.parametrize("age,wait", [(0, 10.5), (6, 4.5), (10, 0.5), (10.001, 0)])
def test_delivery_wait_uses_observed_capture(age, wait):
    assert wait_for_expiry(TIME, now=TIME + timedelta(seconds=age)) == (age, wait)


def gate(cloud_age, local_age):
    cloud, local = (TIME - timedelta(seconds=value) for value in (cloud_age, local_age))
    return (
        {
            "refusal": TTL_REFUSAL,
            "cloud_captured_at": cloud.isoformat(),
            "local_captured_at": local.isoformat(),
            "decision_utc": TIME.isoformat(),
            "cloud_age_s": cloud_age,
            "local_age_s": local_age,
        },
        cloud,
        local,
    )


@pytest.mark.parametrize("old,fresh", [(10, 1), (10.501, 5.0001), (10.501, -0.1)])
def test_cold_gate_does_not_accept_other_timing_outcomes(old, fresh):
    with pytest.raises(AssertionError):
        check_age(*gate(old, fresh))


def test_cold_gate_recomputes_the_recorded_timestamp():
    record, cloud, local = gate(10.501, 0.1)
    assert check_age(record, cloud, local) == (10.501, 0.1)
    with pytest.raises(AssertionError):
        check_age(record | {"cloud_age_s": 20.0}, cloud, local)


def test_only_post_refusal_safety_holds_are_accepted():
    events = [
        {"stage": "ATTEMPT", "step_id": name, "action": {}, "success": True} for name in PREFIX
    ]
    events.append(
        {
            "stage": "ATTEMPT",
            "step_id": "lift",
            "action": None,
            "success": False,
            "command_index_before": 1,
            "command_index_after": 1,
        }
    )
    commands = [{"type": "gripper"}, {"type": "hold_current_joints"}]
    assert check_commands(events, commands, PREFIX) == (1, 1)
    with pytest.raises(AssertionError):
        check_commands(events, commands + [{"type": "joint_target"}], PREFIX)


def test_terminal_cannot_masquerade_as_placement_or_release():
    sample = SimpleNamespace(
        object_position_m=(0.4, 0.05, 0.04),
        gripper_open=False,
        left_finger_contact=True,
        right_finger_contact=True,
        region_center_xy_m=(0.2, 0.25),
        object_half_extent_xy_m=(0.025, 0.025),
        region_half_extent_xy_m=(0.1, 0.1),
    )
    validate_terminal(sample, 0.01, sample.object_position_m)
    wrong = dict(vars(sample)) | {"object_position_m": (0.2, 0.25, 0.04)}
    with pytest.raises(AssertionError):
        validate_terminal(SimpleNamespace(**wrong), 0.01, wrong["object_position_m"])
    with pytest.raises(AssertionError):
        validate_terminal(sample, 0.021, sample.object_position_m)
