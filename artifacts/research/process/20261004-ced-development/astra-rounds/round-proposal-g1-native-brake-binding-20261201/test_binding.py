"""Verify the shared feedback and accepted-command brake against the frozen recurrence."""

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest
from brake import AcceptedCommands, FeedbackBrake

ROUND = Path(__file__).resolve().parent
ANALYSIS = ROUND.parent / "round-proposal-g1-discrete-motion-qualification-20261130" / "analyze.py"
SPEC = importlib.util.spec_from_file_location("frozen_discrete_analysis_test", ANALYSIS)
assert SPEC and SPEC.loader
FROZEN = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = FROZEN
SPEC.loader.exec_module(FROZEN)


def test_waits_for_five_step_node_and_rest_uses_last_applied_target():
    history = AcceptedCommands(np.full(7, 0.2))
    brake = FeedbackBrake()
    assert not brake.observe(0, 0.017)
    history.accept(0, np.full(7, 0.2))
    history.accept(5, np.full(7, 0.201))
    assert brake.observe(8, 0.016)
    assert brake.trigger_tick == 8 and brake.brake_tick == 10
    assert not brake.observe(16, 0.010)
    expected = FROZEN.brake_target(np.full(7, 0.2), np.full(7, 0.201))
    np.testing.assert_allclose(brake.target(10, history, np.zeros(7)), expected, rtol=0, atol=1e-14)
    history.accept(10, expected)
    at_rest = brake.target(15, history, np.zeros(7))
    np.testing.assert_array_equal(at_rest, expected)
    history.accept(15, at_rest)
    np.testing.assert_array_equal(brake.target(20, history, np.ones(7)), at_rest)


@pytest.mark.parametrize("tick,distance", [(1, 0.014), (8, np.nan), (8, -0.01)])
def test_invalid_feedback_cannot_latch(tick, distance):
    brake = FeedbackBrake()
    with pytest.raises(ValueError):
        brake.observe(tick, distance)
    assert brake.brake_tick is None


def test_missing_or_duplicate_low_level_applied_target_refuses():
    history = AcceptedCommands(np.zeros(7))
    brake = FeedbackBrake()
    assert brake.observe(0, 0.015)
    np.testing.assert_array_equal(brake.target(0, history, np.ones(7)), np.ones(7))
    history.accept(0, np.zeros(7))
    with pytest.raises(ValueError):
        history.accept(0, np.zeros(7))
    with pytest.raises(ValueError):
        brake.target(10, history, np.zeros(7))
    with pytest.raises(ValueError):
        history.accept(5, np.full(7, np.nan))
