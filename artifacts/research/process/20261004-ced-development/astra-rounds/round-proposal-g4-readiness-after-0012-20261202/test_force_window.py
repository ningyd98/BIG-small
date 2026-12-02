"""Check the stop and retention contract without rendering or integrating."""

import runpy
from pathlib import Path
from types import SimpleNamespace

import pytest

MODULE = runpy.run_path(str(Path(__file__).with_name("force_window.py")))
Window, PrefixStopped, check_pending, target_delta = (
    MODULE[name] for name in ("Window", "PrefixStopped", "check_pending", "target_delta")
)


def row(step, *, phase="MOVE_ABOVE", side=None, position=0.039):
    pairs = [(f"{side}_finger_geom", "object_geom")] if side else []
    current = SimpleNamespace(
        physics_step=step, contact_pairs=pairs, finger_positions_m=(0.039, position)
    )
    return {"step": step, "phase": phase}, current


@pytest.mark.parametrize("side", ["left", "right"])
def test_contact_windows_keep_32_prior_and_64_following_steps(side):
    retained = []
    window = Window(retained.append)
    for step in range(1, 510):
        sample, observation = row(
            step, phase="APPROACH" if step >= 400 else "MOVE_ABOVE",
            side=side if step == 410 else None,
        )
        window.accept(sample, observation, set())
    assert sorted(window.saved) == [*range(119, 362), *range(378, 475)]
    assert window.trigger == {"step": 410, "contact_fingers": [side], "near_limit": False}


def test_stop_persists_the_trigger_step_before_any_further_integration():
    retained = []
    window = Window(retained.append)
    with pytest.raises(PrefixStopped) as stopped:
        for step in range(1, 510):
            position = 0.040101 if step == 400 else 0.039
            value, observation = row(step, phase="APPROACH", position=position)
            events = {"HARD_JOINT_LIMIT"} if step == 400 else set()
            window.accept(value, observation, events)
    assert stopped.value.step == window.last_step == retained[-1]["step"] == 400
    assert window.trigger["near_limit"] and stopped.value.safety_events == ("HARD_JOINT_LIMIT",)


def test_unmatched_dynamics_and_pre_step_cap_fail_without_a_new_step():
    window = Window(lambda value: None)
    with pytest.raises(ValueError, match="ordering"):
        window.accept({"step": 2}, row(1)[1], set())
    check_pending(2400, 10, fault_elapsed=59.9)
    with pytest.raises(PrefixStopped, match="STEP_LIMIT") as stopped:
        check_pending(2401, 10, fault_elapsed=None)
    assert stopped.value.step == 2400
    with pytest.raises(PrefixStopped, match="WALL_LIMIT"):
        check_pending(10, 60, fault_elapsed=60)
    assert target_delta([0, 0.01, 0], [0, 0.004, 0]) == pytest.approx(0.006)
    assert target_delta([0, 0.01, 0], [0, 0.016, 0]) == pytest.approx(-0.006)
