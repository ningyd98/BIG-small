"""Separate immutable path construction and filesystem work in the real B0 guard."""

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
from pathlib import Path, PurePath, _PathParents
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "round-proposal-b0-live-guard-post-projection-20261202"
sys.path.insert(0, str(PRIOR))
import attribute_guard as attribution  # noqa: E402

live = attribution.live
LEXICAL_GROUPS = (
    "path_init",
    "path_join",
    "parent",
    "parent_view",
    "ancestor_init",
    "ancestor_len",
    "ancestor_item",
)
DELAY_NS = 1_000_000


def check_pins():
    plan = json.loads((HERE / "plan.json").read_bytes())
    for name, expected in plan["inputs_sha256"].items():
        if name.endswith("/round-proposal-b0-current-lease-read-cost-20261202/step-report.md"):
            data = subprocess.check_output(["git", "show", f"{plan['reviewed_commit']}:{name}"])
            found = hashlib.sha256(data).hexdigest()
        else:
            found = hashlib.sha256(Path(name).read_bytes()).hexdigest()
        assert found == expected, name


def require_finished_utc(root):
    assert root.with_suffix(".supervisor.exit").is_file(), "complete UTC supervisor is still active"
    source = root / "memory" / "verification.json"
    terminal = json.loads(source.read_bytes())
    assert not terminal["remaining_group_members"]
    return hashlib.sha256(source.read_bytes()).hexdigest()


def observe(action, inject=False):
    probe = attribution.Probe()
    previous_getitem = _PathParents.__getitem__
    delays = []
    delayed_at = 0

    @wraps(previous_getitem)
    def parent_item(self, index):
        nonlocal delayed_at
        seq = probe.calls["inventory"]
        if (
            inject
            and probe.scope == "source"
            and threading.get_ident() == probe.owner
            and seq == delayed_at
        ):
            delayed_at += 1
            started = time.monotonic_ns()
            time.sleep(DELAY_NS / 1e9)
            delays.append(time.monotonic_ns() - started)
        return previous_getitem(self, index)

    with ExitStack() as stack:
        for module in (attribution.worker_runtime, attribution.pilot_worker):
            probe.hook(stack, module, "pin_worker_source_inventory", "inventory", enter="source")
            probe.hook(stack, module, "read_visual_worker_lease", "lease_join", enter="lease")
        stack.enter_context(patch.object(_PathParents, "__getitem__", parent_item))
        for owner, method, label in (
            (PurePath, "__init__", "path_init"),
            (PurePath, "__truediv__", "path_join"),
            (PurePath, "parent", "parent"),
            (PurePath, "parents", "parent_view"),
            (_PathParents, "__init__", "ancestor_init"),
            (_PathParents, "__len__", "ancestor_len"),
            (_PathParents, "__getitem__", "ancestor_item"),
        ):
            probe.hook(stack, owner, method, label, scope="source")
        probe.hook(stack, Path, "resolve", "resolve", scope="source", enter="resolve")
        for owner, method, label in (
            (Path, "is_symlink", "symlink"),
            (Path, "is_file", "is_file"),
            (Path, "is_dir", "is_dir"),
            (Path, "read_bytes", "read_source"),
            (os, "lstat", "lexical_lstat"),
            (os, "stat", "lexical_stat"),
            (hashlib, "sha256", "hash_source"),
        ):
            probe.hook(stack, owner, method, label, scope="source")
        probe.hook(stack, os, "lstat", "resolve_lstat", scope="resolve")
        probe.hook(stack, os, "stat", "resolve_stat", scope="resolve")
        cpu = time.thread_time_ns()
        probe.wrap(action, "endpoint")()
        cpu = time.thread_time_ns() - cpu
    assert not probe.stack
    assert sum(probe.exclusive.values()) == probe.inclusive["endpoint"]
    return {
        "calls": probe.calls,
        "self_wall_ns": probe.exclusive,
        "inclusive_wall_ns": probe.inclusive,
        "lexical_object_wall_ns": sum(probe.exclusive[name] for name in LEXICAL_GROUPS),
        "wall_ns": probe.inclusive["endpoint"],
        "cpu_ns": cpu,
        "injected_wait_wall_ns": delays,
    }


def run(args):
    utc_terminal_pin = require_finished_utc(args.utc_run)
    sys.addaudithook(live.cold.no_network)
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    check_pins()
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

    def instrument(_timer, action):
        trace = observe(action)
        inventory_calls = trace["calls"].get("inventory", 0)
        if inventory_calls:
            rounds[inventory_calls] += 1
            if rounds[inventory_calls] == 12:
                control = observe(action, inject=True)
                assert control["calls"] == trace["calls"]
                assert len(control["injected_wait_wall_ns"]) == inventory_calls
                assert min(control["injected_wait_wall_ns"]) >= DELAY_NS
                controls[inventory_calls] = control
        return trace

    with (
        live.PilotWorkerAttempt(
            planner=planner,
            binding=binding,
            assignment=assignment,
            directory=directory,
            runtime_directory=args.output / "runtime",
            timeout_s=120,
        ) as owner,
        patch.object(live, "guarded", instrument),
    ):
        result = live.measure(owner, planner, binding, args.reverse)
    for name, (inventories, leases) in (("active", (1, 2)), ("owned_wait", (4, 4))):
        for row in result["measurements"][name]["probed"]:
            calls = row["calls"]
            assert calls["inventory"] == inventories and calls["lease_join"] == leases
            assert calls["read_source"] == calls["hash_source"] == 53 * inventories
    result.update(
        source=origin,
        timed_delay_controls=controls,
        order="BA" if args.reverse else "AB",
        utc_terminal_sha256=utc_terminal_pin,
    )
    result["lexical_median_ns"] = {
        name: statistics.median(x["lexical_object_wall_ns"] for x in group["probed"])
        for name, group in result["measurements"].items()
    }
    with (args.output / "result.json").open("x") as stream:
        json.dump(result, stream, sort_keys=True, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--utc-run", type=Path, required=True)
    parser.add_argument("--reverse", action="store_true")
    run(parser.parse_args())
