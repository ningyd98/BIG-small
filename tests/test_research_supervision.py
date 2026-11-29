"""B0 independently ticks and merges pending frames without concurrent model calls."""

import threading
import time

from cloud_edge_robot_arm.research.supervision import PeriodicSupervision
from cloud_edge_robot_arm.vision.request_control import bounded_model_call


def test_supervision_ticks_during_atomic_action_without_skill_boundaries():
    received = []
    serial = iter(range(100))
    with PeriodicSupervision(
        .01, lambda frame: received.append(frame), lambda: next(serial)
    ) as run:
        deadline = time.monotonic() + .06
        while time.monotonic() < deadline:
            run.poll(atomic_action_active=True)
            time.sleep(.002)
        assert run.snapshot()["ticks"] >= 3
        assert len(received) >= 2


def test_one_inflight_and_latest_pending_observation():
    entered, release = threading.Event(), threading.Event()
    frames = []
    counter = iter(range(100))

    def infer(frame):
        frames.append(frame)
        entered.set()
        release.wait(1)
        return frame

    with PeriodicSupervision(.01, infer, lambda: next(counter)) as run:
        time.sleep(.015)
        run.poll(atomic_action_active=True)
        assert entered.wait(.5)
        for _ in range(5):
            time.sleep(.012)
            run.poll(atomic_action_active=True)
        assert len(frames) == 1
        assert run.snapshot()["merged_pending"] >= 3
        release.set()
        time.sleep(.005)
        run.poll(atomic_action_active=False)
        time.sleep(.005)
        assert len(frames) == 2
        assert frames[-1] >= 4  # obsolete pending observations were never sent


def test_result_application_defers_during_atomic_action():
    with PeriodicSupervision(.01, lambda frame: "STOP", lambda: "fresh") as run:
        time.sleep(.015)
        run.poll(atomic_action_active=True)
        time.sleep(.005)
        assert run.poll(atomic_action_active=True) == []
        results = run.poll(atomic_action_active=False)
        assert results and all(result == "STOP" for result in results)


def test_execution_policy_rejects_nonfinite_supervision_period():
    import pytest

    from cloud_edge_robot_arm.vision.evaluation import ExecutionPolicy

    with pytest.raises(ValueError):
        ExecutionPolicy(instruction="pick", model_snapshot_hash="a" * 64,
                        supervision_period_s=float("nan"))


def test_wall_wait_callback_keeps_main_thread_responsive():
    main_thread = threading.get_ident()
    calls = []
    result = bounded_model_call(lambda: time.sleep(.06) or "response", timeout_s=.5,
                                on_wait=lambda: calls.append(threading.get_ident()))
    assert result == "response"
    assert len(calls) >= 2
    assert set(calls) == {main_thread}


def test_request_clock_stops_at_reply_while_owner_drains_wait_steps():
    from cloud_edge_robot_arm.research.clock import ExperimentClock

    release = threading.Event()
    reply = threading.Event()
    cutoffs = []
    callback_ended = []
    steps = []
    clock = ExperimentClock(.001, steps.append)

    def call():
        assert release.wait(2)
        reply.set()
        return 42

    def advance(cutoff):
        cutoffs.append(cutoff)
        if not release.is_set():
            release.set()
            assert reply.wait(2)
            time.sleep(.05)
            callback_ended.append(time.monotonic())
        clock.advance_wait_until(cutoff)

    clock.begin_wait()
    assert bounded_model_call(call, timeout_s=2, on_wait_until=advance) == 42
    assert len(cutoffs) >= 2 and sum(steps) > 0
    assert cutoffs[-1] < callback_ended[0]
    assert cutoffs == sorted(cutoffs)


def test_ready_reply_precedes_due_capture_at_same_boundary():
    for already_deferred in (False, True):
        for stop in (False, True):
            captures = []
            with PeriodicSupervision(60, lambda frame: frame, lambda: captures.append(1) or len(captures)) as run:
                run._ticks = 1
                assert run.poll(atomic_action_active=True) == []
                run._worker.join(timeout=2)
                assert not run._worker.is_alive()
                if already_deferred:
                    assert run.poll(atomic_action_active=True) == []
                run._ticks = 2
                replies = run.boundary_replies()
                assert next(replies) == 1
                assert captures == [1]
                if stop:
                    replies.close()
                    assert run.snapshot()["sent"] == 1
                else:
                    assert list(replies) == []
                    assert captures == [1, 1]
                    assert run.snapshot()["sent"] == 2
