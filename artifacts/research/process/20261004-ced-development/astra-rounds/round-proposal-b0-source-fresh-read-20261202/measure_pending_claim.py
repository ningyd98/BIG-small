"""Measure the WAIT claim projection on a verified software SQLite job."""

import argparse
import json
import os
import statistics
import sys
import time
from pathlib import Path
from unittest.mock import patch

from check_link_window import HERE, PREVIOUS, digest, support

sys.path.insert(0, str(PREVIOUS))
import measure_wait_boundaries as previous  # noqa: E402

from cloud_edge_robot_arm.repositories.event_autonomy import visual_bootstrap  # noqa: E402

live = previous.live
CHANGED = {
    "src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py",
    "src/cloud_edge_robot_arm/vision/worker_runtime.py",
}


def verify_tree(root, baseline, manifest, candidate):
    inputs = json.loads((HERE / "plan.json").read_bytes())["inputs_sha256"]
    for path, frozen in inputs.items():
        assert digest(Path(path)) == frozen, path
    old = json.loads(baseline.read_bytes())
    actual = json.loads(manifest.read_bytes())
    assert old.keys() == actual.keys() and len(actual) == 426
    changed = {name for name in actual if actual[name] != old[name]}
    assert changed == (CHANGED if candidate else set())
    for relative, expected in actual.items():
        assert digest(root / relative) == expected, relative
    for module in (live.worker_runtime, visual_bootstrap):
        source = Path(module.__file__).resolve().relative_to(root).as_posix()
        assert source in CHANGED
        assert digest(root / source) == actual[source]
    return sorted(changed)


def trace_claim(action, inject=False):
    original_load = visual_bootstrap._load
    full_record_loads = []

    def count(raw):
        if len(raw) > 1_000_000:
            started = time.monotonic_ns()
            try:
                return original_load(raw)
            finally:
                full_record_loads.append(time.monotonic_ns() - started)
        return original_load(raw)

    with patch.object(visual_bootstrap, "_load", count):
        receipt = previous.observe(action, inject=inject)
    return receipt | {"full_record_load_ns": full_record_loads}


def measure(owner, planner, binding, args):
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
    before = runtime.bootstrap
    assert before.revision == 3 and before.pending_claim_id == claim
    assert len(before.to_json()) > 1_000_000 and len(owner.source.source_hashes) == 53
    endpoints = {
        "active": (fixture.check_active, 1, 2),
        "owned_wait": (lambda: runtime.assert_owned_plan_wait(claim, state), 4, 4),
    }
    results = {}
    order = list(reversed(endpoints)) if args.reverse else list(endpoints)
    for name in order:
        action, inventories, leases = endpoints[name]
        action()
        if not args.trace:
            results[name] = {"direct": [live.timed(action)[1] for _ in range(12)]}
            continue
        traced = [trace_claim(action) for _ in range(12)]
        control = trace_claim(action, inject=True)
        assert len(control["injected_wait_wall_ns"]) == inventories
        assert min(control["injected_wait_wall_ns"]) >= previous.DELAY_NS
        for row in traced:
            calls = row["calls"]
            assert calls == control["calls"]
            assert row["call_sites_in_order"] == control["call_sites_in_order"]
            assert calls["source_inventory"] == inventories
            assert calls["source_file_read"] == calls["source_hash"] == 53 * inventories
            assert (
                sum(count for site, count in calls.items() if site.startswith("_read_lease@"))
                == leases
            )
            assert len(row["full_record_load_ns"]) == int(
                name == "owned_wait" and not args.candidate
            )
            if name == "owned_wait":
                assert (
                    sum(
                        count
                        for site, count in calls.items()
                        if site.startswith("_job_configuration@")
                    )
                    == 2
                )
        results[name] = {"probed": traced, "control": control}
    assert runtime.bootstrap.to_json() == before.to_json()
    return {
        "raw_chars": len(before.to_json()),
        "actual_source_files": len(owner.source.source_hashes),
        "endpoints": results,
        "endpoint_order": order,
        "empty_probe_median_ns": (
            statistics.median(trace_claim(lambda: None)["wall_ns"] for _ in range(12))
            if args.trace
            else None
        ),
        "cloud_requests": 0,
        "new_physics_steps": 0,
    }


def run(args):
    sys.addaudithook(support.no_network)
    cpu = min(os.sched_getaffinity(0))
    os.sched_setaffinity(0, {cpu})
    root = args.source.resolve()
    changed = verify_tree(root, args.baseline, args.manifest, args.candidate)
    model_setup = live.profile.previous
    planner, binding = model_setup.bind_offline_role(model_setup.check_pins())
    assert binding.root.resolve() == root
    registration = live.cold.read(live.NATIVE / "registration.json")
    scene = model_setup.SceneSpec.model_validate(registration["scene"])
    assignment = model_setup.assignment(scene, registration)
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
        receipt = measure(owner, planner, binding, args)
        actual_job_sources = owner.source.source_hashes
        assert CHANGED <= actual_job_sources.keys()
        assert all(actual_job_sources[name] == digest(root / name) for name in actual_job_sources)
    receipt.update(
        cpu=cpu,
        manifest_sha256=digest(args.manifest),
        changed_sources=changed,
    )
    with (args.output / "result.json").open("x") as stream:
        json.dump(receipt, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--candidate", action="store_true")
    parser.add_argument("--reverse", action="store_true")
    parser.add_argument("--trace", action="store_true")
    run(parser.parse_args())
