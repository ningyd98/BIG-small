"""Attribute synchronous role and lease checks with the existing live SQLite fixture."""

import argparse
import hashlib
import json
import os
import statistics
import subprocess
import sys
import threading
import time
from collections import Counter
from contextlib import ExitStack
from functools import wraps
from pathlib import Path, PurePath
from unittest.mock import patch

from cloud_edge_robot_arm.research import pilot_worker
from cloud_edge_robot_arm.simulation_runtime import sqlite_repository
from cloud_edge_robot_arm.vision import worker_owner, worker_runtime

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "round-proposal-b0-post-cache-wait-guard-components-20261202"
sys.path.insert(0, str(PREVIOUS))
import measure_live_guards as live  # noqa: E402

SOURCE_COMMIT = "807b2650d6e9053fbddbda0d104957d650a7afe3"
PROJECTED = {
    "src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py",
    "src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py",
}


def verify(root, manifest):
    plan = json.loads((HERE / "plan.json").read_bytes())
    pins = plan["inputs_sha256"]
    files = json.loads(manifest.read_bytes())
    assert len(files) == 426
    for relative, digest in files.items():
        assert live.cold.sha(root / relative) == digest, relative
    for name, expected in pins.items():
        if name in PROJECTED:
            frozen = subprocess.check_output(["git", "show", f"{plan['root_baseline']}:{name}"])
            assert hashlib.sha256(frozen).hexdigest() == expected, name
            assert live.cold.sha(Path(name)) == files[name], name
            assert live.cold.sha(root / name) != expected, name
        else:
            assert live.cold.sha(Path(name)) == expected, name
    origins = {}
    for module in (pilot_worker, sqlite_repository, worker_runtime, worker_owner):
        path = Path(module.__file__).resolve()
        relative = path.relative_to(root).as_posix()
        assert live.cold.sha(path) == files[relative], path
        origins[module.__name__] = relative
    return {
        "source_commit": SOURCE_COMMIT,
        "source_manifest": live.cold.sha(manifest),
        "verified_plan_inputs": len(pins),
        "package_origins": origins,
        "source_path_depth": len(root.parts),
        "source_path_length": len(os.fsencode(root)),
    }


class Probe:
    def __init__(self):
        self.owner = threading.get_ident()
        self.stack = []
        self.calls = Counter()
        self.inclusive = Counter()
        self.exclusive = Counter()
        self.scope = None

    def wrap(self, callback, label, *, scope=None, enter=None):
        @wraps(callback)
        def wrapped(*args, **kwargs):
            if threading.get_ident() != self.owner or (scope and self.scope != scope):
                return callback(*args, **kwargs)
            previous = self.scope
            if enter is not None:
                self.scope = enter
            start = time.monotonic_ns()
            self.stack.append(0)
            try:
                return callback(*args, **kwargs)
            finally:
                total = time.monotonic_ns() - start
                self.exclusive[label] += total - self.stack.pop()
                self.inclusive[label] += total
                self.calls[label] += 1
                if self.stack:
                    self.stack[-1] += total
                self.scope = previous

        return wrapped

    def hook(self, stack, owner, attribute, label, **settings):
        original = getattr(owner, attribute)
        if isinstance(original, property):
            instrumented = property(self.wrap(original.fget, label, **settings))
        else:
            instrumented = self.wrap(original, label, **settings)
        stack.enter_context(patch.object(owner, attribute, instrumented))


def observe(_previous_timer, action):
    probe = Probe()
    with ExitStack() as stack:
        for module in (worker_runtime, pilot_worker):
            probe.hook(stack, module, "pin_worker_source_inventory", "inventory", enter="source")
            probe.hook(stack, module, "read_visual_worker_lease", "lease_join", enter="lease")
        sources = (
            (worker_owner, "_plain_worker_sources", "normalize_inventory"),
            (worker_owner, "_sources", "validate_sort_inventory"),
            (PurePath, "parents", "parent_path_view"),
            (Path, "is_symlink", "symlink"),
            (Path, "is_file", "regular_file"),
            (Path, "is_dir", "directory"),
            (Path, "resolve", "resolve"),
            (Path, "read_bytes", "read_source"),
            (os, "lstat", "lstat"),
            (os, "stat", "stat"),
            (hashlib, "sha256", "hash_source"),
        )
        for cls, attr, label in sources:
            probe.hook(stack, cls, attr, label, scope="source")
        repository = sqlite_repository.SQLiteSimulationJobRepository
        for attr in ("get_job", "_fetch_one", "list_leases", "list_attempts"):
            probe.hook(stack, repository, attr, attr, scope="lease")
        for attr in ("_job_from_row", "_lease_from_row", "_attempt_from_row"):
            probe.hook(stack, sqlite_repository, attr, attr, scope="lease")
        for attr in ("_validate_role_sources", "validates_wait_policy", "_read_lease"):
            probe.hook(stack, worker_runtime.VisualWorkerRuntime, attr, "runtime:" + attr)
        probe.hook(stack, pilot_worker.PilotWorkerAttempt, "_read_lease", "pilot:read_lease")
        probe.hook(stack, worker_runtime.VisualWorkerRuntime, "bootstrap", "bootstrap_sql")
        cpu = time.thread_time_ns()
        probe.wrap(action, "endpoint")()
        cpu = time.thread_time_ns() - cpu
    assert not probe.stack
    assert sum(probe.exclusive.values()) == probe.inclusive["endpoint"]
    return {
        "calls": probe.calls,
        "self_wall_ns": probe.exclusive,
        "inclusive_wall_ns": probe.inclusive,
        "wall_ns": probe.inclusive["endpoint"],
        "cpu_ns": cpu,
    }


def run(args):
    sys.addaudithook(live.cold.no_network)
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    origin = verify(args.source.resolve(), args.manifest)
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
    with (
        live.PilotWorkerAttempt(
            planner=planner,
            binding=binding,
            assignment=assignment,
            directory=directory,
            runtime_directory=args.output / "runtime",
            timeout_s=120,
        ) as owner,
        patch.object(live, "guarded", observe),
    ):
        result = live.measure(owner, planner, binding, args.reverse)
    for name, count in (("active", 1), ("owned_wait", 4)):
        for trace in result["measurements"][name]["probed"]:
            calls = trace["calls"]
            assert calls["inventory"] == count
            assert calls["read_source"] == calls["hash_source"] == 53 * count
            for label in (
                "get_job",
                "list_leases",
                "list_attempts",
                "_job_from_row",
                "_lease_from_row",
                "_attempt_from_row",
            ):
                assert calls[label] == calls["lease_join"], (name, label, calls)
    result["source"] = origin
    result["order"] = "probe/direct" if args.reverse else "direct/probe"
    result["estimated_probe_inflation_ns"] = {
        name: statistics.median(trace["wall_ns"] for trace in values["probed"])
        - statistics.median(trace["wall_ns"] for trace in values["direct"])
        for name, values in result["measurements"].items()
    }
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
