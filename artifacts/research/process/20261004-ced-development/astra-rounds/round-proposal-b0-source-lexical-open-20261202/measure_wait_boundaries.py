"""Attribute the real WAIT guard's source, lease, claim and policy call sites."""

import argparse
import json
import os
import statistics
import sys
import threading
import time
from contextlib import ExitStack
from functools import wraps
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ATTRIBUTION = HERE.parent / "round-proposal-b0-live-guard-post-projection-20261202"
sys.path.insert(0, str(ATTRIBUTION))
import attribute_guard as attribution  # noqa: E402

live = attribution.live
DELAY_NS = 1_000_000


def observe(action, inject=False):
    probe = attribution.Probe()
    calls_in_order = []
    phase = []
    delays = []

    def hook(stack, owner, name, starts_phase=False, role=False):
        original = getattr(owner, name)
        wrappers = {}

        def invoke(*args, **kwargs):
            if role and inject:
                start = time.monotonic_ns()
                time.sleep(DELAY_NS / 1e9)
                delays.append(time.monotonic_ns() - start)
            return original(*args, **kwargs)

        @wraps(original)
        def wrapped(*args, **kwargs):
            if threading.get_ident() != probe.owner:
                return original(*args, **kwargs)
            caller = sys._getframe(1)
            site = f"{caller.f_code.co_name}:{caller.f_lineno}"
            label = f"{name}@{phase[-1] if phase else site}"
            if label not in wrappers:
                wrappers[label] = probe.wrap(invoke, label)
            calls_in_order.append(label)
            if starts_phase:
                phase.append(site)
            try:
                return wrappers[label](*args, **kwargs)
            finally:
                if starts_phase:
                    assert phase.pop() == site

        stack.enter_context(patch.object(owner, name, wrapped))

    runtime = attribution.worker_runtime.VisualWorkerRuntime
    with ExitStack() as stack:
        for name in ("check_active", "_check_optional_sources"):
            hook(stack, runtime, name, starts_phase=True)
        hook(stack, runtime, "_validate_role_sources", role=True)
        for name in ("_read_lease", "_runtime_option_sources", "_job_configuration"):
            hook(stack, runtime, name)
        for name in ("validates_wait_policy", "assert_owned_plan_wait", "bootstrap", "is_adopted"):
            probe.hook(stack, runtime, name, name)
        hook(stack, attribution.pilot_worker.PilotWorkerAttempt, "_read_lease")
        probe.hook(
            stack,
            attribution.worker_runtime,
            "pin_worker_source_inventory",
            "source_inventory",
            enter="inventory",
        )
        probe.hook(stack, Path, "read_bytes", "source_file_read", scope="inventory")
        probe.hook(stack, attribution.hashlib, "sha256", "source_hash", scope="inventory")
        cpu = time.thread_time_ns()
        probe.wrap(action, "endpoint")()
        cpu = time.thread_time_ns() - cpu
    assert not probe.stack and not phase
    assert sum(probe.exclusive.values()) == probe.inclusive["endpoint"]
    return {
        "calls": probe.calls,
        "call_sites_in_order": calls_in_order,
        "inclusive_wall_ns": probe.inclusive,
        "exclusive_wall_ns": probe.exclusive,
        "wall_ns": probe.inclusive["endpoint"],
        "cpu_ns": cpu,
        "injected_wait_wall_ns": delays,
    }


def measure(owner, planner, binding, reverse):
    runtime = live.worker_runtime.VisualWorkerRuntime(
        owner.source,
        episode_id="software-guard-episode",
        instruction=owner.instruction,
        role_binding=binding,
        model_snapshot_hash=planner.model_snapshot.digest(),
        verification_limits=live.VerificationBudget(**binding.edge_policy["verification_budget"]),
    )
    fixture = live.GuardFixture(owner, runtime)
    state = fixture.robot.get_state()
    capture = runtime.reserve_capture(state, initial=True)
    runtime.complete_capture(capture, live.capture_frame(), state)
    claim = runtime.reserve_plan(state)
    current = runtime.bootstrap
    assert current.revision == 3 and current.pending_claim_id == claim
    assert len(current.to_json()) > 1_000_000 and len(owner.source.source_hashes) == 53
    endpoints = {
        "active": (fixture.check_active, 1, 2),
        "owned_wait": (lambda: runtime.assert_owned_plan_wait(claim, state), 4, 4),
        "wait_policy": (lambda: runtime.validates_wait_policy(state), 3, 3),
        "optional_sources": (lambda: runtime._check_optional_sources(), 1, 1),
    }
    measured = {}
    for name, (action, roles, leases) in endpoints.items():
        direct, probes = [], []
        for _ in range(12):
            if reverse:
                probes.append(observe(action))
            direct.append(live.timed(action)[1])
            if not reverse:
                probes.append(observe(action))
        control = observe(action, inject=True)
        assert len(control["injected_wait_wall_ns"]) == roles
        assert min(control["injected_wait_wall_ns"]) >= DELAY_NS
        for row in probes:
            assert row["calls"] == control["calls"]
            assert row["call_sites_in_order"] == control["call_sites_in_order"]
            calls = row["calls"]
            assert calls["source_inventory"] == roles
            assert calls["source_file_read"] == calls["source_hash"] == 53 * roles
            assert (
                sum(count for label, count in calls.items() if label.startswith("_read_lease@"))
                == leases
            )
        measured[name] = {"direct": direct, "probed": probes, "control": control}
    assert runtime.bootstrap.digest() == current.digest()
    return {
        "raw_chars": len(current.to_json()),
        "actual_source_files": len(owner.source.source_hashes),
        "empty_probe_median_ns": statistics.median(
            observe(lambda: None)["wall_ns"] for _ in range(12)
        ),
        "order": "BA" if reverse else "AB",
        "endpoints": measured,
        "new_physics_steps": 0,
        "cloud_requests": 0,
    }


def run(args):
    prior = json.loads(args.reopen_result.read_bytes())
    assert all(
        row["retained_descriptor_accepted_old_bytes"] for row in prior["replacements"].values()
    )
    pins = json.loads((HERE / "plan.json").read_bytes())["inputs_sha256"]
    for name, digest in pins.items():
        assert live.cold.sha(Path(name)) == digest, name
    sys.addaudithook(live.cold.no_network)
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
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
    with live.PilotWorkerAttempt(
        planner=planner,
        binding=binding,
        assignment=assignment,
        directory=directory,
        runtime_directory=args.output / "runtime",
        timeout_s=120,
    ) as owner:
        result = measure(owner, planner, binding, args.reverse)
    result.update(source=origin, reopen_result_sha256=live.cold.sha(args.reopen_result))
    with (args.output / "result.json").open("x") as stream:
        json.dump(result, stream, sort_keys=True, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reopen-result", type=Path, required=True)
    parser.add_argument("--reverse", action="store_true")
    run(parser.parse_args())
