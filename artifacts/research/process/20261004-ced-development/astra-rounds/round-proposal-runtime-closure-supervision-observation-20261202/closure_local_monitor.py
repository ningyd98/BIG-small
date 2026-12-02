"""Low-frequency entry and return observations for the isolated memory UTC diagnostic."""

import hashlib
import itertools
import json
import os
import sys
import threading
import time
from pathlib import Path

PLAN = Path(__file__).with_name("plan.json")
TEST_SOURCE = Path("tests/test_operational_runtime_closure.py")
WORKER_SOURCE = Path("src/cloud_edge_robot_arm/vision/worker_runtime.py")
WORKER_MODULE = "cloud_edge_robot_arm.vision.worker_runtime"


def validate_code(function, path, name, pins):
    code = function.__code__
    with path.open("rb") as original:
        actual_hash = hashlib.file_digest(original, "sha256").hexdigest()
    if (
        Path(code.co_filename).resolve() != path.resolve()
        or code.co_qualname != name
        or actual_hash != pins[str(path)]
    ):
        raise RuntimeError("unexpected code identity for memory UTC observation")
    return code


class LocalMonitor:
    """Install events only on the named live code objects."""

    def __init__(self, output, on_enter_exercise=None):
        if sys.implementation.name != "cpython" or sys.version_info[:2] != (3, 12):
            raise RuntimeError("the memory UTC diagnostic is pinned to CPython 3.12")
        self.monitor = sys.monitoring
        self.slot = next((slot for slot in (3, 4) if self.monitor.get_tool(slot) is None), None)
        if self.slot is None:
            raise RuntimeError("no free sys.monitoring tool slot")
        self.path = output
        self.callback = on_enter_exercise
        self.started_ns = time.monotonic_ns()
        self.sequence = itertools.count(1)
        self.labels = {}
        self.fd = None
        self.claimed = False

    def install(self, codes):
        self.monitor.use_tool_id(self.slot, "bigsmall-memory-utc")
        self.claimed = True
        try:
            self.fd = os.open(self.path, os.O_CREAT | os.O_WRONLY | os.O_EXCL, 0o600)
            events = self.monitor.events
            self.monitor.register_callback(self.slot, events.PY_START, self.enter)
            self.monitor.register_callback(self.slot, events.PY_RETURN, self.returned)
            if self.monitor.get_events(self.slot):
                raise RuntimeError("unexpected global diagnostic events")
            for code, label in codes.items():
                self.add_local(code, label)
        except BaseException:
            self.close()
            raise

    def add_local(self, code, label):
        if code in self.labels:
            raise RuntimeError("duplicate local observation")
        self.labels[code] = label
        events = self.monitor.events
        mask = events.PY_START | events.PY_RETURN
        self.monitor.set_local_events(self.slot, code, mask)
        if self.monitor.get_local_events(self.slot, code) != mask:
            raise RuntimeError("cannot verify local observation mask")
        self.record("ARMED", label)

    def record(self, event, label):
        row = (
            f"{next(self.sequence)}\t{time.monotonic_ns() - self.started_ns}\t"
            f"{threading.get_native_id()}\t{event}\t{label}\n"
        ).encode("ascii")
        if os.write(self.fd, row) != len(row):
            raise RuntimeError("incomplete local observation record")

    def enter(self, code, _offset):
        label = self.labels[code]
        self.record("START", label)
        if label == "_b_t2_exercise" and self.callback is not None:
            self.callback()
            self.callback = None

    def returned(self, code, _offset, _value):
        self.record("RETURN", self.labels[code])

    def close(self):
        if self.claimed:
            for code in self.labels:
                self.monitor.set_local_events(self.slot, code, 0)
            events = self.monitor.events
            self.monitor.register_callback(self.slot, events.PY_START, None)
            self.monitor.register_callback(self.slot, events.PY_RETURN, None)
            self.monitor.free_tool_id(self.slot)
            self.claimed = False
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None


def pytest_collection_finish(session):
    plan = json.loads(PLAN.read_bytes())
    if len(session.items) != 1 or session.items[0].nodeid != plan["nodeid"]:
        raise RuntimeError("local observation requires the sole pinned memory UTC test")
    pins = {row["path"]: row["sha256"] for row in plan["inputs"]}
    test_module = session.items[0].module
    names = plan["observed_code_objects"]
    codes = {
        validate_code(getattr(test_module, name), TEST_SOURCE, name, pins): name
        for name in names[:-1]
    }

    def arm_current_worker():
        worker = sys.modules.get(WORKER_MODULE)
        if worker is None:
            raise RuntimeError("the normal test setup did not load VisualWorkerRuntime")
        method = worker.VisualWorkerRuntime.complete_supervision_plan
        code = validate_code(method, WORKER_SOURCE, names[-1], pins)
        monitor.add_local(code, names[-1])

    monitor = LocalMonitor(
        Path(os.environ["BIGSMALL_CLOSURE_LOCAL_OBSERVATIONS"]), arm_current_worker
    )
    monitor.install(codes)
    session.config._bigsmall_closure_local_monitor = monitor


def pytest_unconfigure(config):
    monitor = getattr(config, "_bigsmall_closure_local_monitor", None)
    if monitor is not None:
        monitor.close()


def verify_compatibility(output):
    profiles = []

    def installed_on_entry():
        return threading.get_native_id()

    def subject():
        return installed_on_entry()

    def control():
        return None

    def profile(frame, event, _value):
        if frame.f_code in (subject.__code__, control.__code__, installed_on_entry.__code__):
            profiles.append((frame.f_code.co_name, threading.get_native_id(), event))

    def arm():
        monitor.add_local(installed_on_entry.__code__, "installed_on_entry")

    monitor = LocalMonitor(output, arm)
    original_sys, original_thread = sys.getprofile(), threading.getprofile()
    monitor.install({subject.__code__: "_b_t2_exercise"})
    try:
        sys.setprofile(profile)
        threading.setprofile(profile)
        main_tid = subject()
        control()
        tids = []
        helper = threading.Thread(target=lambda: tids.append(subject()))
        helper.start()
        helper.join()
        assert sys.getprofile() is profile and threading.getprofile() is profile
    finally:
        sys.setprofile(original_sys)
        threading.setprofile(original_thread)
        monitor.close()
    assert sys.getprofile() is original_sys and threading.getprofile() is original_thread
    assert monitor.monitor.get_tool(monitor.slot) is None
    rows = [line.split("\t") for line in output.read_text().splitlines()]
    assert [(row[3], row[4]) for row in rows if row[3] == "ARMED"] == [
        ("ARMED", "_b_t2_exercise"),
        ("ARMED", "installed_on_entry"),
    ]
    events = [row for row in rows if row[3] != "ARMED"]
    assert all(row[4] in {"_b_t2_exercise", "installed_on_entry"} for row in events)
    for tid in (main_tid, *tids):
        assert [(row[3], row[4]) for row in events if int(row[2]) == tid] == [
            ("START", "_b_t2_exercise"),
            ("START", "installed_on_entry"),
            ("RETURN", "installed_on_entry"),
            ("RETURN", "_b_t2_exercise"),
        ]
        assert [
            event for name, thread, event in profiles if thread == tid and name == "subject"
        ] == [
            "call",
            "return",
        ]
    assert [event for name, _, event in profiles if name == "control"] == ["call", "return"]
