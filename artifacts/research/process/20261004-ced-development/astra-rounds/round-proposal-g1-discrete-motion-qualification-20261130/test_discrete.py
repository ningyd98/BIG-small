"""Clock, causality, and original limits for the discrete approach candidate."""

import math

import numpy as np
import pytest
from analyze import (
    StepClock,
    brake_target,
    qualification_window_reason,
    window_speed_ok,
)


def test_feedback_and_command_share_the_same_tick():
    clock = StepClock()
    assert not clock.observe(16, 0.016000001)
    assert clock.observe(40, 0.016)
    assert clock.braking_at(40)
    clock.observe(48, 0.019)
    assert clock.braking_at(50)


def test_feedback_waits_for_next_command_tick():
    clock = StepClock()
    assert clock.observe(16, 0.016)
    assert not clock.braking_at(16)
    assert clock.braking_at(20)


def test_discrete_brake_preserves_direction_and_reaches_stillness():
    interval = 5 / 240
    previous = np.zeros(7)
    current = previous + interval * np.linspace(-0.3, 0.5, 7)
    speeds = []
    for _ in range(20):
        next_target = brake_target(previous, current)
        speed = (next_target - current) / interval
        original_speed = (current - previous) / interval
        assert np.max(np.abs(speed - original_speed)) <= (0.5 / 0.3) * interval + 1e-14
        assert np.dot(speed, original_speed) >= 0
        speeds.append(float(np.max(np.abs(speed))))
        previous, current = current, next_target
    assert all(a >= b - 1e-14 for a, b in zip(speeds, speeds[1:], strict=False))
    assert math.isclose(speeds[-1], 0.0, abs_tol=1e-14)
    np.testing.assert_equal(brake_target(current, current), current)


@pytest.mark.parametrize(
    ("anchor", "last", "reason"),
    [(None, 1920, "NO_WINDOW"), (1912, 1920, None), (1920, 1920, "TIME_LIMIT")],
)
def test_first_physical_window_has_to_finish_within_eight_seconds(anchor, last, reason):
    assert qualification_window_reason(anchor, last) == reason


def test_single_unfavorable_speed_difference_disqualifies_window():
    velocity = np.zeros((9, 3))
    velocity[:, 2] = -np.linspace(0.013, 0.008, 9)
    assert window_speed_ok(velocity)
    velocity[4] = velocity[3] * 1.001
    assert not window_speed_ok(velocity)


def test_future_command_cannot_move_a_previously_decided_target():
    previous = np.zeros(7)
    current = np.arange(7) * 0.001
    future = current.copy()
    result = brake_target(previous, current)
    future += 1
    np.testing.assert_equal(brake_target(previous, current), result)
