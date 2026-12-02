"""Pure software checks of the native WAIT measurement boundaries."""

import threading
from concurrent.futures import ThreadPoolExecutor

from wait_timing import WaitTiming


class Clock:
    def __init__(self):
        self.wall = 0
        self.cpu = 0

    def tick(self, wall, cpu):
        self.wall += wall
        self.cpu += cpu

    def read(self):
        return self.wall, self.cpu


def test_exclusive_spans_partition_the_same_thread_at_step_markers():
    clock = Clock()
    timing = WaitTiming(read_clock=clock.read)
    with timing.enabled(), timing.span("batch", "unclassified"):
        clock.tick(5, 4)
        timing.mark("step_batch_entry")
        with timing.span("step", "physics_control"):
            clock.tick(12, 9)
            with timing.span("record", "recorder_observer"):
                clock.tick(8, 3)
                with timing.span("read", "bootstrap_sqlite"):
                    clock.tick(6, 5)
                clock.tick(4, 0)
            timing.mark("physics_step_completed", 121)
            clock.tick(5, 5)
        clock.tick(3, 1)
    report = timing.report()
    assert report["owner_wall_ns"] == 43
    assert report["owner_cpu_ns"] == 27
    assert report["owner_self_wall_ns_by_group"] == {
        "unclassified": 8,
        "physics_control": 17,
        "recorder_observer": 12,
        "bootstrap_sqlite": 6,
    }
    assert report["intervals"][1]["physics_step"] == 121
    assert report["intervals"][1]["wall_self_ns_by_group"]["physics_control"] == 12
    assert [part["wall_ns"] for part in report["intervals"]] == [5, 30, 8]


def test_wrapped_methods_preserve_identity_results_reentry_and_exception():
    error = ValueError("original error")
    token = object()

    class Call:
        @classmethod
        def callback(cls, depth):
            return cls.callback(depth - 1) if depth else token

        def reject(self):
            raise error

    timing = WaitTiming()
    original = vars(Call).copy()
    with timing.install(((Call, "callback", "lease_owner"), (Call, "reject", "source_files"))):
        assert Call.callback(2) is token and timing.spans == []
        with timing.enabled(), timing.span("batch", "unclassified"):
            assert Call.callback(2) is token
            try:
                Call().reject()
            except ValueError as observed:
                assert observed is error
            else:
                raise AssertionError("original exception was lost")
        assert Call.callback(0) is token
    assert vars(Call)["callback"] is original["callback"]
    assert vars(Call)["reject"] is original["reject"]
    report = timing.report()
    assert report["owner_calls_by_group"]["lease_owner"] == 3
    assert len({span.depth for span in timing.spans if span.group == "lease_owner"}) == 3
    assert [span.error for span in timing.spans if span.error] == ["ValueError"]


def test_background_wall_is_reported_separately():
    barrier = threading.Barrier(2)
    timing = WaitTiming()

    def side_call():
        with timing.span("heartbeat", "lease_owner"):
            barrier.wait(timeout=2)

    with ThreadPoolExecutor(max_workers=1) as executor:
        with timing.enabled(), timing.span("batch", "unclassified"):
            work = executor.submit(side_call)
            barrier.wait(timeout=2)
            work.result(timeout=2)

    report = timing.report()
    assert set(report["owner_self_wall_ns_by_group"]) == {"unclassified"}
    (background,) = report["other_threads"]
    assert background["wall_self_ns_by_group"]["lease_owner"] > 0
    assert sum(report["owner_self_wall_ns_by_group"].values()) == report["owner_wall_ns"]
