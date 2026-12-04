"""PLAN wait must deliver failures at a step boundary and finish success debt."""

from __future__ import annotations

import inspect
import queue
import threading
from types import SimpleNamespace

import pytest

from cloud_edge_robot_arm.research import clock as clock_module
from cloud_edge_robot_arm.research.clock import ExperimentClock
from cloud_edge_robot_arm.vision import request_control


class ProviderFailure(RuntimeError):
    pass


class WaitSourceFailure(RuntimeError):
    pass


class ControlledPlan:
    """A real provider thread and result queue with deterministic wait boundaries."""

    def __init__(self, monkeypatch, delivery, event=None):
        self.delivery = delivery
        self.event = event
        self.now = 0.0
        self.step = 0
        self.batches = []
        self.batch_sensor_steps = []
        self.cancelled = threading.Event()
        self.release = threading.Event()
        self.published = threading.Event()
        self.worker = None
        self.error = ProviderFailure("original provider failure")
        self.source_error = WaitSourceFailure("original WAIT source rejection")
        self.success = object()

        controller = self

        class ObservedQueue(queue.Queue):
            def put(self, *args, **kwargs):
                super().put(*args, **kwargs)
                controller.published.set()

        class ObservedThread(threading.Thread):
            def start(self):
                controller.worker = self
                super().start()
                if controller.delivery == "before":
                    assert controller.published.wait(2)
                controller.now = 0.5

        monkeypatch.setattr(
            request_control, "queue", SimpleNamespace(Queue=ObservedQueue, Empty=queue.Empty)
        )
        monkeypatch.setattr(
            request_control,
            "threading",
            SimpleNamespace(Thread=ObservedThread, BoundedSemaphore=threading.BoundedSemaphore),
        )
        fake_time = SimpleNamespace(monotonic=lambda: self.now)
        monkeypatch.setattr(clock_module, "time", fake_time)
        monkeypatch.setattr(request_control, "time", fake_time)
        self.clock = ExperimentClock(
            0.125, self.advance, read_progress=lambda: ("scene", self.step)
        )
        self.clock.begin_wait()

    def provider(self):
        if self.delivery == "during":
            assert self.release.wait(2)
        if self.event == "success":
            return self.success
        raise self.error

    def advance(self, steps, checkpoint=None):
        self.batches.append(steps)
        if self.event == "stalled":
            self.release.set()
            assert self.published.wait(2)
            return
        for _ in range(steps):
            self.step += 1
            if self.step == 1:
                self.release.set()
                assert self.published.wait(2)
                if self.event == "cancel":
                    self.cancelled.set()
                elif self.event == "expire":
                    self.now = 2.0
                elif self.event == "owner":
                    raise self.source_error
                elif self.event == "success":
                    self.now = 0.75
            if self.event == "success" and self.step == 5:
                self.now = 0.875
            if checkpoint is not None:
                checkpoint()
        self.batch_sensor_steps.append(self.step)

    def run(self, *, finish_at_visibility=False):
        # Compare the production call across the baseline and both candidates.
        options = inspect.signature(request_control.bounded_model_call).parameters
        if "cooperative_wait" in options:
            wait = {
                "cooperative_wait": lambda checkpoint: self.clock.advance_wait_cooperatively(
                    self.advance, checkpoint
                )
            }
        elif "wait_slices" in options:
            wait = {"wait_slices": self.clock.advance_wait_slices}
        else:
            wait = {"on_wait": self.clock.advance_wait}
        if finish_at_visibility and "finish_cooperative_wait" in options:
            wait["finish_cooperative_wait"] = lambda visible_at, checkpoint: (
                self.clock.advance_wait_cooperatively(
                    self.advance, checkpoint, through_monotonic_s=visible_at
                )
            )
        try:
            return request_control.bounded_model_call(
                self.provider,
                timeout_s=2,
                cancelled=self.cancelled.is_set,
                resource_key=f"controlled-plan-{id(self)}",
                **wait,
            )
        finally:
            self.release.set()
            if self.worker is not None:
                self.worker.join(2)
                assert not self.worker.is_alive()


@pytest.mark.parametrize(("delivery", "steps"), [("before", 0), ("during", 1)])
def test_plan_failure_prevents_starting_another_physics_step(monkeypatch, delivery, steps):
    plan = ControlledPlan(monkeypatch, delivery)
    with pytest.raises(ProviderFailure) as caught:
        plan.run()
    assert caught.value is plan.error
    assert plan.step == steps
    assert plan.batch_sensor_steps == []
    assert plan.clock.sim_elapsed_s() == 0.125 * steps


def test_success_finishes_current_wait_and_all_final_debt(monkeypatch):
    plan = ControlledPlan(monkeypatch, "during", "success")
    assert plan.run() is plan.success
    assert plan.step == 6
    assert plan.batches == [4, 2]
    assert plan.batch_sensor_steps == [4, 6]
    assert plan.clock.sim_elapsed_s() == 0.75


def test_owned_success_does_not_add_wall_time_after_reply_is_visible(monkeypatch):
    plan = ControlledPlan(monkeypatch, "during", "success")
    original = plan.advance

    def slow_batch_end(steps, checkpoint):
        original(steps, checkpoint)
        if len(plan.batches) == 1:
            plan.now = 1.25

    plan.advance = slow_batch_end
    assert plan.run(finish_at_visibility=True) is plan.success
    assert plan.batches == [4, 2]
    assert plan.batch_sensor_steps == [4, 6]
    assert plan.clock.sim_elapsed_s() == 0.75


@pytest.mark.parametrize("finish", ["deadline", "cancel"])
def test_owned_success_checks_authority_after_paying_fixed_debt(monkeypatch, finish):
    plan = ControlledPlan(monkeypatch, "during", "success")
    original = plan.advance

    def revoke_on_last_step(steps, checkpoint):
        original(steps, checkpoint)
        if len(plan.batches) == 2:
            if finish == "deadline":
                plan.now = 2.0
            else:
                plan.cancelled.set()

    plan.advance = revoke_on_last_step
    expected = request_control.ModelCallTimedOut if finish == "deadline" else (
        request_control.ModelCallCancelled
    )
    with pytest.raises(expected):
        plan.run(finish_at_visibility=True)
    assert plan.batch_sensor_steps == [4, 6]
    assert plan.clock.sim_elapsed_s() == 0.75


@pytest.mark.parametrize(
    ("event", "error"),
    [
        ("expire", request_control.ModelCallTimedOut),
        ("cancel", request_control.ModelCallCancelled),
        ("owner", WaitSourceFailure),
    ],
)
def test_wait_authority_veto_takes_priority_at_step_end(monkeypatch, event, error):
    plan = ControlledPlan(monkeypatch, "during", event)
    with pytest.raises(error) as caught:
        plan.run()
    if event == "owner":
        assert caught.value is plan.source_error
    assert plan.step == 1
    assert plan.clock.sim_elapsed_s() == 0.125


def test_clock_with_unverified_step_cannot_consume_wait_debt(monkeypatch):
    plan = ControlledPlan(monkeypatch, "during", "stalled")
    with pytest.raises(RuntimeError, match="complete physics batch"):
        plan.run()
    assert plan.clock.sim_elapsed_s() == 0.0


def test_owned_wait_requires_its_live_physics_observer():
    from cloud_edge_robot_arm.vision.execution import _EpisodeStopped
    from tests.test_visual_worker_execution import episode

    run, calls = episode()
    run._worker_plan_wait_claim = "owned"
    run.backend.step = lambda steps: calls.append(("unexpected physics", steps))
    with pytest.raises(_EpisodeStopped, match="WORKER_WAIT_OBSERVER_UNAVAILABLE"):
        run._advance_wait_steps(4, lambda: None)
    assert ("unexpected physics", 4) not in calls


def test_owned_batch_preserves_failure_and_clears_checkpoint():
    from tests.test_visual_worker_execution import episode

    run, calls = episode()
    run._worker_plan_wait_claim = "owned"
    run._physics_observer_thread = threading.get_ident()
    run.worker_runtime.assert_owned_plan_wait = lambda *_: calls.append("owner checked")
    failure = ProviderFailure("controlled failure")

    def checkpoint():
        calls.append("completed step")
        raise failure

    def step(*, steps):
        calls.append(("original batch", steps))
        assert run._wait_step_checkpoint is checkpoint
        run._wait_step_checkpoint()

    run.backend.step = step
    with pytest.raises(ProviderFailure) as caught:
        run._advance_wait_steps(4, checkpoint)
    assert caught.value is failure
    assert run._wait_step_checkpoint is None
    assert calls[-3:] == ["owner checked", ("original batch", 4), "completed step"]


def test_cooperative_cancel_keeps_live_provider_capacity():
    release = threading.Event()
    cancelled = threading.Event()
    provider = []
    key = "cooperative-capacity"

    def waiting():
        provider.append(threading.current_thread())
        cancelled.set()
        assert release.wait(2)
        return "late result"

    def wait(checkpoint):
        checkpoint()

    try:
        with pytest.raises(request_control.ModelCallCancelled):
            request_control.bounded_model_call(
                waiting,
                timeout_s=1,
                cancelled=cancelled.is_set,
                resource_key=key,
                cooperative_wait=wait,
            )
        with pytest.raises(request_control.ModelCallTimedOut):
            request_control.bounded_model_call(
                lambda: pytest.fail("same provider still has an in-flight request"),
                timeout_s=0.025,
                resource_key=key,
                cooperative_wait=wait,
            )
        assert (
            request_control.bounded_model_call(
                lambda: "independent",
                timeout_s=1,
                resource_key="cooperative-independent",
                cooperative_wait=wait,
            )
            == "independent"
        )
    finally:
        release.set()
        for thread in provider:
            thread.join(2)
    assert (
        request_control.bounded_model_call(
            lambda: "reused",
            timeout_s=1,
            resource_key=key,
            cooperative_wait=wait,
        )
        == "reused"
    )


def test_failed_provider_thread_start_does_not_leak_capacity(monkeypatch):
    class FailedStart:
        def __init__(self, **_options):
            pass

        def start(self):
            raise RuntimeError("cannot start thread")

    key = "cooperative-launch-failure"
    with monkeypatch.context() as context:
        context.setattr(
            request_control,
            "threading",
            SimpleNamespace(Thread=FailedStart, BoundedSemaphore=threading.BoundedSemaphore),
        )
        with pytest.raises(RuntimeError, match="cannot start thread"):
            request_control.bounded_model_call(lambda: None, timeout_s=1, resource_key=key)
    assert request_control.bounded_model_call(lambda: 42, timeout_s=1, resource_key=key) == 42
