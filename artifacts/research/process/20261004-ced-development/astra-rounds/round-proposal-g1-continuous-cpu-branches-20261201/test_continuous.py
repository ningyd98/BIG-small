"""Exercise command admission, physical-window ordering and G1 readout layout."""

from types import SimpleNamespace

import numpy as np
import pytest
from run_continuous import BranchClock, apply_handoff, pair_key, qualification_row


class Backend:
    def __init__(self):
        self.total_physics_steps = 856
        self._target_positions = np.ones(7)
        self._data = SimpleNamespace(qpos=np.arange(9, dtype=float), time=856 / 240)
        self._command_records = []

    def get_sim_time(self):
        return self._data.time


def fake_replay(backend):
    def actuate(machine, row):
        assert machine is backend
        machine._target_positions = machine._data.qpos[:7].copy()
        machine._command_records.append(row | {"episode_id": "fit-a-test"})

    return SimpleNamespace(actuate=actuate)


def test_only_original_hold_and_zero_increment():
    backend = Backend()
    hold = {
        "type": "hold_current_joints",
        "accepted": True,
        "physics_step": 856,
        "applied_target_positions_rad": backend._data.qpos[:7].tolist(),
    }
    old = {"type": "joint_target", "accepted": True, "physics_step": 856}
    target, record = apply_handoff(
        fake_replay(backend), backend, [hold, old], backend._data.qpos[:7]
    )
    assert record["type"] == hold["type"]
    np.testing.assert_array_equal(target, backend._data.qpos[:7])
    assert len(backend._command_records) == 1 and backend.total_physics_steps == 856


def test_handoff_rejects_old_dispatch_first():
    backend = Backend()
    hold = {"type": "hold_current_joints", "accepted": True, "physics_step": 856}
    old = {"type": "joint_target", "accepted": True, "physics_step": 856}
    with pytest.raises(ValueError):
        apply_handoff(fake_replay(backend), backend, [old, hold], np.zeros(7))
    assert backend._command_records == []


def test_first_window_is_not_replaced_on_refusal_or_later_distance():
    clock = BranchClock()
    assert clock.observe(0, 0.0165, True) is None
    assert clock.observe(8, 0.0155, True) is None
    assert clock.trigger_tick == 8
    assert clock.observe(16, 0.015, True) is None
    assert clock.observe(17, 0.020, True) is None
    assert clock.observe(19, 0.010, False) == "PHYSICAL_GUARD_REFUSAL"
    assert clock.anchor == 16


@pytest.mark.parametrize(
    "anchor,horizon,terminal",
    [(16, 1920, "MEASURED_WINDOW"), (1920, 1920, "TIME_LIMIT")],
)
def test_exact_window_and_deadline(anchor, horizon, terminal):
    clock = BranchClock()
    for tick in range(anchor):
        assert clock.observe(tick, 0.019, True, horizon) is None
    assert clock.observe(anchor, 0.014, True, horizon) == (terminal if anchor == horizon else None)
    if anchor < horizon:
        for tick in range(anchor + 1, anchor + 8):
            assert clock.observe(tick, 0.012, True, horizon) is None
        assert clock.observe(anchor + 8, 0.012, True, horizon) == terminal


def test_qualification_column_order_and_pair_labels():
    q = np.arange(9)
    dq = np.arange(90, 99)
    position = np.array([1.0, 2.0, 3.0])
    anchor = np.full(3, 0.5)
    velocity = np.full(3, 0.75)
    row = qualification_row(q, dq, position, anchor, velocity)
    np.testing.assert_array_equal(
        row, np.r_[q[:7], dq[:7], q[7:9], dq[7:9], position - anchor, velocity]
    )
    assert pair_key("fit-a", False) == "fit-a/zero/control"
    assert pair_key("fit-a", True) == "fit-a/zero/brake"
