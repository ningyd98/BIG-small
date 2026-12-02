"""Completed WAIT steps remain countable when the original owner aborts a batch."""

import inspect
from types import SimpleNamespace

import pytest

from cloud_edge_robot_arm.research import clock as clock_module
from cloud_edge_robot_arm.research.clock import ExperimentClock


class WaitAborted(RuntimeError):
    pass


def make_clock(monkeypatch, advance, read_progress=None):
    time = SimpleNamespace(now=0.0)
    monkeypatch.setattr(clock_module, "time", SimpleNamespace(monotonic=lambda: time.now))
    if (
        read_progress is None
        or "read_progress" not in inspect.signature(ExperimentClock).parameters
    ):
        clock = ExperimentClock(0.125, advance)
    else:
        clock = ExperimentClock(0.125, advance, read_progress=read_progress)
    return clock, time


@pytest.mark.parametrize(
    "completed,fail,accounted",
    ((0, True, 0), (2, True, 2), (4, True, 4), (4, False, 4), (2, False, 2)),
)
def test_wait_clock_uses_completed_steps(monkeypatch, completed, fail, accounted):
    counts = SimpleNamespace(step=20)
    failure = WaitAborted("owner stopped")

    def advance(requested):
        assert requested == 4
        counts.step += completed
        if fail:
            raise failure

    clock, time = make_clock(monkeypatch, advance, lambda: ("episode-a", counts.step))
    clock.begin_wait()
    time.now = 0.5
    if fail:
        with pytest.raises(WaitAborted) as captured:
            clock.advance_wait()
        assert captured.value is failure
    else:
        clock.advance_wait()
    assert clock.sim_elapsed_s() == accounted * 0.125


def test_wait_clock_retries_only_unfinished_wall_debt(monkeypatch):
    requested = []
    progress = SimpleNamespace(step=0)

    def advance(count):
        requested.append(count)
        if len(requested) == 1:
            progress.step += 2
            raise WaitAborted("interrupted")
        progress.step += count

    clock, time = make_clock(monkeypatch, advance, lambda: ("episode-a", progress.step))
    time.now = 0.5
    with pytest.raises(WaitAborted):
        clock.advance_wait()
    clock.advance_wait()
    assert requested == [4, 2]
    assert clock.sim_elapsed_s() == 0.5
    time.now += 0.125
    clock.advance_wait()
    assert requested == [4, 2, 1]
    assert clock.sim_elapsed_s() == 0.625


@pytest.mark.parametrize("end", [("episode-b", 22), ("episode-a", 19), ("episode-a", 25), None])
def test_invalid_wait_counter_is_never_used_for_accounting(monkeypatch, end):
    progress = SimpleNamespace(value=("episode-a", 20))

    def advance(count):
        assert count == 4
        progress.value = end

    clock, time = make_clock(monkeypatch, advance, lambda: progress.value)
    time.now = 0.5
    clock.advance_wait()
    assert clock.sim_elapsed_s() == 0


def test_counter_read_error_preserves_the_original_wait_error(monkeypatch):
    counters = iter([("episode-a", 20)])
    failure = WaitAborted("original owner error")

    def advance(_):
        raise failure

    clock, time = make_clock(monkeypatch, advance, lambda: next(counters))
    time.now = 0.5
    with pytest.raises(WaitAborted) as captured:
        clock.advance_wait()
    assert captured.value is failure
    assert clock.sim_elapsed_s() == 0


def test_existing_wait_clock_without_counter_keeps_return_contract(monkeypatch):
    requests = []
    clock, time = make_clock(monkeypatch, requests.append)
    time.now = 0.5
    clock.advance_wait()
    assert requests == [4]
    assert clock.sim_elapsed_s() == 0.5
