"""Exercise the original synchronous WAIT and partial clock-advance boundaries offline."""

import argparse
import hashlib
import json
import queue
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from cloud_edge_robot_arm.research.clock import ExperimentClock
from cloud_edge_robot_arm.vision import request_control

PLAN = Path(__file__).with_name("plan.json")
CACHE = Path("cache/research/proposal-all-tests-sol62-20261130")


def preflight():
    def block_network(event, _):
        if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
            raise PermissionError("offline WAIT control")

    sys.addaudithook(block_network)
    for path, expected in json.loads(PLAN.read_bytes())["inputs_sha256"].items():
        with Path(path).open("rb") as stream:
            assert hashlib.file_digest(stream, "sha256").hexdigest() == expected, path
    sqlite_end = CACHE / "closure-remaining-retests-01/closure-08/verification.json"
    assert json.loads(sqlite_end.read_bytes())["remaining_group_members"] == []


class SyntheticSourceError(RuntimeError):
    """An offline stand-in for an external WAIT callback failure."""


def controlled_call(mode):
    start = time.monotonic_ns()
    events = {}
    lock = threading.Lock()
    armed = threading.Event()
    released = threading.Event()
    put_done = threading.Event()
    coordinator_finished = threading.Event()
    provider_threads = []
    result = object()
    timeout = 0.2 if mode == "timeout" else 2.0

    def note(event):
        with lock:
            events[event] = {"ns": time.monotonic_ns() - start, "tid": threading.get_native_id()}

    class ObservedQueue(queue.Queue):
        def put(self, *args, **kwargs):
            super().put(*args, **kwargs)
            note("put_done")
            put_done.set()

        def get(self, *args, **kwargs):
            value = super().get(*args, **kwargs)
            note("get_done")
            return value

    def provider():
        provider_threads.append(threading.current_thread())
        if mode in {"before_get", "timeout", "source_error"}:
            assert armed.wait(3)
        note("provider_return")
        return result

    wait_count = 0

    def on_wait():
        nonlocal wait_count
        wait_count += 1
        should_block = (
            mode == "after_get"
            and "get_done" in events
            or mode in {"before_get", "timeout", "source_error"}
            and wait_count == 3
        )
        if not should_block:
            return
        note("callback_enter")
        armed.set()
        assert released.wait(3)
        if mode == "source_error":
            raise SyntheticSourceError("controlled source failure")

    def coordinator():
        try:
            assert armed.wait(3) and put_done.wait(3)
            assert "delivered" not in events
            if mode == "timeout":
                delta = time.monotonic_ns() - start
                time.sleep(max(0, timeout + 0.08 - delta / 1e9))
            note("release")
        finally:
            released.set()
            coordinator_finished.set()

    support = threading.Thread(target=coordinator, name="wait-control")
    if mode != "immediate":
        support.start()
    try:
        with patch.object(
            request_control,
            "queue",
            SimpleNamespace(
                Queue=ObservedQueue,
                Empty=queue.Empty,
            ),
        ):
            try:
                value = request_control.bounded_model_call(
                    provider,
                    timeout_s=timeout,
                    on_wait=on_wait,
                    resource_key=uuid4().hex,
                )
            except (request_control.ModelCallTimedOut, SyntheticSourceError) as error:
                outcome = type(error).__name__
                note("rejected")
            else:
                assert value is result
                note("delivered")
                outcome = "DELIVERED"
    finally:
        released.set()
        if mode != "immediate":
            support.join(3)
            assert not support.is_alive() and coordinator_finished.is_set()
        for provider_thread in provider_threads:
            provider_thread.join(3)
            assert not provider_thread.is_alive()
    assert put_done.is_set()
    at = {name: row["ns"] for name, row in events.items()}
    if mode == "immediate":
        assert outcome == "DELIVERED" and at["put_done"] < at["delivered"]
    elif mode == "after_get":
        assert outcome == "DELIVERED"
        assert at["get_done"] < at["callback_enter"] < at["release"] <= at["delivered"]
    else:
        assert at["callback_enter"] < at["put_done"] < at["release"]
        if mode == "before_get":
            assert outcome == "DELIVERED" and at["release"] <= at["delivered"]
        else:
            expected = "ModelCallTimedOut" if mode == "timeout" else "SyntheticSourceError"
            assert outcome == expected and "delivered" not in at and at["release"] <= at["rejected"]
    return {"mode": mode, "outcome": outcome, "events": events, "wait_callbacks": wait_count}


def clock_control(interrupted):
    dt = 0.0041666667
    recorded = {}

    def advance(steps):
        recorded["requested_steps"] = steps
        recorded["completed_steps"] = 1 if interrupted else steps
        if interrupted:
            raise SyntheticSourceError("one counter step finished before abort")

    clock = ExperimentClock(dt, advance)
    clock.begin_wait()
    time.sleep(dt * 4)
    try:
        clock.advance_wait()
    except SyntheticSourceError:
        assert interrupted
    assert recorded["requested_steps"] >= 2
    assert clock.sim_elapsed_s() == (0 if interrupted else recorded["requested_steps"] * dt)
    return {**recorded, "interrupted": interrupted, "wait_sim_s": clock.sim_elapsed_s(), "dt_s": dt}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    preflight()
    modes = ("immediate", "before_get", "after_get", "timeout", "source_error")
    with args.output.open("x") as stream:
        json.dump(
            {
                "scope": "SYNTHETIC_OFFLINE_ORIGINAL_APPLICATION_STACK",
                "cloud_requests": 0,
                "physical_steps": 0,
                "result_delivery": [controlled_call(mode) for mode in modes for _ in range(3)],
                "partial_clock_advance": [clock_control(value) for value in (False, True)],
            },
            stream,
            indent=2,
            sort_keys=True,
        )
        stream.write("\n")
