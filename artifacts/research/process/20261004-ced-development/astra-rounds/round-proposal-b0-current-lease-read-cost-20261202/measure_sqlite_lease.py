"""Measure real SQLite lease reads without changing connections or SQL."""

import argparse
import fcntl
import json
import os
import sqlite3
import sys
import threading
import time
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "round-proposal-b0-live-guard-post-projection-20261202"
sys.path.insert(0, str(PREVIOUS))
import attribute_guard as attribution  # noqa: E402

live = attribution.live
DELAY_NS = 1_000_000


class LeaseProbe(attribution.Probe):
    def __init__(self, inject_delay):
        super().__init__()
        self.inject_delay = inject_delay
        self.initializing = False
        self.statements = Counter()
        self.native_calls = Counter()
        self.native_wall = Counter()
        self.running = None
        self.join_initializations = []
        self.injected_delays = []

    def statement(self, sql):
        tag = sql.lstrip().partition(" ")[0].split()[0].upper()
        category = "initialize" if self.initializing else "read"
        self.statements[f"{category}:{tag}"] += 1

    def profile(self, _frame, event, callback):
        if event not in {"c_call", "c_return", "c_exception"}:
            return
        owner = getattr(callback, "__self__", None)
        if type(owner) not in (sqlite3.Connection, sqlite3.Cursor):
            return
        name = callback.__name__
        if event == "c_call":
            assert self.running is None
            scope = "initialize" if self.initializing else "read"
            self.running = (f"{scope}:{name}", time.monotonic_ns())
        else:
            assert self.running is not None
            key, started = self.running
            self.running = None
            self.native_calls[key] += 1
            self.native_wall[key] += time.monotonic_ns() - started

    def connect(self, callback, *args, **kwargs):
        if self.scope != "lease" or threading.get_ident() != self.owner:
            return callback(*args, **kwargs)
        started = time.monotonic_ns()
        conn = callback(*args, **kwargs)
        key = "initialize:connect" if self.initializing else "read:connect"
        self.native_calls[key] += 1
        self.native_wall[key] += time.monotonic_ns() - started
        conn.set_trace_callback(self.statement)
        return conn

    def initialize(self, callback, *args, **kwargs):
        if self.scope != "lease" or threading.get_ident() != self.owner:
            return callback(*args, **kwargs)
        assert not self.initializing
        self.initializing = True
        started = time.monotonic_ns()
        try:
            if self.inject_delay:
                delay = time.monotonic_ns()
                time.sleep(DELAY_NS / 1e9)
                self.injected_delays.append(time.monotonic_ns() - delay)
            return callback(*args, **kwargs)
        finally:
            self.initializing = False
            self.join_initializations[-1].append(time.monotonic_ns() - started)

    def join(self, action, *args, **kwargs):
        if threading.get_ident() != self.owner:
            return action(*args, **kwargs)
        previous = sys.getprofile()
        assert previous is None
        self.join_initializations.append([])
        sys.setprofile(self.profile)
        try:
            return action(*args, **kwargs)
        finally:
            sys.setprofile(previous)


def observe(action, inject_delay=False):
    probe = LeaseProbe(inject_delay)
    repo = attribution.sqlite_repository
    open_connection = sqlite3.connect
    initialize = repo.SQLiteSimulationJobRepository._initialize
    with ExitStack() as stack:
        stack.enter_context(
            patch.object(
                sqlite3, "connect", lambda *a, **kw: probe.connect(open_connection, *a, **kw)
            )
        )
        stack.enter_context(
            patch.object(
                repo.SQLiteSimulationJobRepository,
                "_initialize",
                lambda *a, **kw: probe.initialize(initialize, *a, **kw),
            )
        )
        for module in (attribution.worker_runtime, attribution.pilot_worker):
            original = module.read_visual_worker_lease
            timed = probe.wrap(original, "lease_join", enter="lease")
            stack.enter_context(
                patch.object(
                    module,
                    "read_visual_worker_lease",
                    lambda *a, inner=timed, **kw: probe.join(inner, *a, **kw),
                )
            )
        probe.hook(stack, fcntl, "flock", "lease_flock", scope="lease")
        for attr in ("_job_from_row", "_lease_from_row", "_attempt_from_row"):
            probe.hook(stack, repo, attr, attr, scope="lease")
        started = time.thread_time_ns()
        probe.wrap(action, "endpoint")()
        cpu = time.thread_time_ns() - started
    assert probe.running is None and not probe.stack
    return {
        "calls": probe.calls,
        "wall_ns": probe.inclusive["endpoint"],
        "cpu_ns": cpu,
        "lease_join_inclusive_ns": probe.inclusive["lease_join"],
        "lease_lock_ns": probe.inclusive["lease_flock"],
        "row_transform_wall_ns": {
            attr: probe.inclusive[attr]
            for attr in ("_job_from_row", "_lease_from_row", "_attempt_from_row")
        },
        "statements": probe.statements,
        "native_calls": probe.native_calls,
        "native_wall_ns": probe.native_wall,
        "individual_initializations_wall_ns": probe.join_initializations,
        "injected_wait_wall_ns": probe.injected_delays,
    }


def run(args):
    sys.addaudithook(live.cold.no_network)
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    inputs = json.loads((HERE / "plan.json").read_bytes())["inputs_sha256"]
    for name, digest in inputs.items():
        assert live.cold.sha(Path(name)) == digest, name
    origin = attribution.verify(args.source.resolve(), args.manifest)
    previous = live.profile.previous
    planner, binding = previous.bind_offline_role(previous.check_pins())
    assert binding.root.resolve() == args.source.resolve()
    registration = live.cold.read(live.NATIVE / "registration.json")
    scene = previous.SceneSpec.model_validate(registration["scene"])
    assignment = previous.assignment(scene, registration)
    assignment["assignment_id"] = "software-only-guard-measurement"
    args.output.mkdir(mode=0o700)
    directory = args.output / "case"
    directory.mkdir()
    controls = {}
    rounds = Counter()

    def measure_probe(_timer, action):
        regular = observe(action)
        joins = regular["calls"].get("lease_join", 0)
        if joins:
            rounds[joins] += 1
            if rounds[joins] == 12:
                control = observe(action, inject_delay=True)
                assert control["native_calls"] == regular["native_calls"]
                assert control["statements"] == regular["statements"]
                assert len(control["injected_wait_wall_ns"]) == joins * 4
                assert min(control["injected_wait_wall_ns"]) >= DELAY_NS
                controls[joins] = control
        return regular

    with (
        live.PilotWorkerAttempt(
            planner=planner,
            binding=binding,
            assignment=assignment,
            directory=directory,
            runtime_directory=args.output / "runtime",
            timeout_s=120,
        ) as owner,
        patch.object(live, "guarded", measure_probe),
    ):
        result = live.measure(owner, planner, binding, args.reverse)
    for name, joins in (("active", 2), ("owned_wait", 4)):
        for trace in result["measurements"][name]["probed"]:
            assert trace["calls"]["lease_join"] == joins
            assert all(len(row) == 4 for row in trace["individual_initializations_wall_ns"])
            for kind, per_join in (("initialize", 4), ("read", 3)):
                assert trace["native_calls"][f"{kind}:connect"] == joins * per_join
                assert trace["native_calls"][f"{kind}:close"] == joins * per_join
            assert trace["statements"]["read:SELECT"] == joins * 3
    result.update(
        source=origin, timed_delay_controls=controls, order="BA" if args.reverse else "AB"
    )
    with (args.output / "result.json").open("x") as stream:
        json.dump(result, stream, sort_keys=True, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reverse", action="store_true")
    run(parser.parse_args())
