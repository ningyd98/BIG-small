"""Run ordinary wait guards on a new SQLite job in either isolated source tree."""

import argparse
import hashlib
import importlib
import json
import os
import runpy
import statistics
import sys
import time
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
BASE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
OUTPUT = BASE / "b0-eight-step-runtime-bottleneck-01"
TRIAL = BASE / "b0-vector-depth-worker-admission-01"
VECTOR = HERE.parent / "round-proposal-b0-vector-depth-worker-admission-20261202"
OWNER = "src/cloud_edge_robot_arm/vision/worker_owner.py"
LIVE_PROBE = HERE.parent / "round-proposal-b0-live-guard-post-projection-20261202"


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cpu_state(cpu):
    name = f"cpu{cpu} "
    return [
        int(value)
        for line in Path("/proc/stat").read_text().splitlines()
        if line.startswith(name)
        for value in line.split()[1:]
    ]


def measure(action):
    wall, thread = time.perf_counter_ns(), time.thread_time_ns()
    action()
    return {"wall_ns": time.perf_counter_ns() - wall, "thread_ns": time.thread_time_ns() - thread}


def summarize(rows, metric):
    values = sorted(row[metric] for row in rows)
    return {"median_ns": statistics.median(values), "p90_ns": values[21]}


def run(order, variant, cpu):
    assert order in ("AB", "BA") and variant in ("a", "b")
    assert sys.flags.isolated and sys.dont_write_bytecode and os.sched_getaffinity(0) == {cpu}
    tree = OUTPUT / f"variant-{variant}"
    assert Path.cwd() == tree
    for path, digest in read(HERE / "plan.json")["input_sha256"].items():
        assert sha(ROOT / path) == digest, path
    driver = runpy.run_path(str(VECTOR / "run_vector_wait.py"))
    old = driver["old"]
    previous = old.bind_imports(tree).previous
    sys.path.insert(0, str(LIVE_PROBE))
    live = importlib.import_module("attribute_guard").live
    sys.addaudithook(previous.forbid_network)
    for name in list(os.environ):
        if name.endswith(("_API_KEY", "_TOKEN")):
            del os.environ[name]
    authority = {"derived_bundle_hash": driver["NEW_BUNDLE"]}
    with patch.object(previous, "NOMINAL", driver["NOMINAL"]):
        role, (planner, binding) = old.checked_roles(previous, tree, authority)
    original = read(TRIAL / "actual-worker-sources.json")
    assert role["inventory"].keys() == original.keys()
    diff = {name for name in original if original[name] != role["inventory"][name]}
    assert diff == (set() if variant == "a" else {OWNER})
    alternative = read(TRIAL / "actual-worker-sources.json")
    alternative[OWNER] = sha(OUTPUT / ("variant-b" if variant == "a" else "variant-a") / OWNER)
    owner_source = importlib.import_module("cloud_edge_robot_arm.vision.worker_owner")
    try:
        owner_source.pin_worker_source_inventory(tree, alternative)
    except ValueError as error:
        assert str(error) == "current source bytes differ from registered source"
    else:
        raise AssertionError("opposite source generation was accepted")
    registration = read(TRIAL / "registration.json")
    scene = previous.SceneSpec.model_validate(registration["scene"])
    assignment = previous.assignment(scene, registration)
    assignment["assignment_id"] = f"source-reference-software-only-{order}-{variant}"
    location = OUTPUT / f"measure-{order}-{variant}"
    location.mkdir(mode=0o700)
    (location / "case").mkdir()
    with live.PilotWorkerAttempt(
        planner=planner,
        binding=binding,
        assignment=assignment,
        directory=location / "case",
        runtime_directory=location / "runtime",
        timeout_s=120,
    ) as owner:
        assert dict(owner.source.source_hashes) == role["inventory"]
        runtime = live.worker_runtime.VisualWorkerRuntime(
            owner.source,
            episode_id="software-guard-episode",
            instruction=owner.instruction,
            role_binding=binding,
            model_snapshot_hash=planner.model_snapshot.digest(),
            verification_limits=live.VerificationBudget(
                **binding.edge_policy["verification_budget"]
            ),
        )
        fixture = live.GuardFixture(owner, runtime)
        state = fixture.robot.get_state()
        runtime.complete_capture(
            runtime.reserve_capture(state, initial=True), live.capture_frame(), state
        )
        claim = runtime.reserve_plan(state)
        assert runtime.bootstrap.pending_claim_id == claim
        tests = (
            ("active", fixture.check_active),
            ("owned_wait", lambda: runtime.assert_owned_plan_wait(claim, state)),
        )
        initial = runtime.bootstrap.digest()
        before_cpu = cpu_state(cpu)
        measurements = {}
        for name, action in tests:
            first = measure(action)
            for _ in range(3):
                action()
            rows = [measure(action) for _ in range(24)]
            measurements[name] = {
                "first": first,
                "raw": rows,
                "stats": {metric: summarize(rows, metric) for metric in ("wall_ns", "thread_ns")},
            }
        after_cpu = cpu_state(cpu)
        assert runtime.bootstrap.digest() == initial
    [lease] = owner.jobs.list_leases(owner.run_id)
    [attempt] = owner.jobs.list_attempts(owner.run_id)
    assert lease.released_at is not None and attempt.ended_at is not None
    result = {
        "distinct_source_hash": role["inventory"][OWNER],
        "role_sources": len(role["inventory"]),
        "variant": variant,
        "order": order,
        "cpu": cpu,
        "before_cpu_ticks": before_cpu,
        "after_cpu_ticks": after_cpu,
        "paired_source_generation_rejected": True,
        "lease_released": True,
        "attempt_ended": True,
        "cloud_requests": 0,
        "physical_steps": 0,
        "measurements": measurements,
    }
    (location / "measurements.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("order", choices=("AB", "BA"))
    cli.add_argument("variant", choices=("a", "b"))
    cli.add_argument("cpu", type=int)
    args = cli.parse_args()
    run(args.order, args.variant, args.cpu)
