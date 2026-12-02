"""Measure the original worker check on fresh software-only SQLite attempts."""

import argparse
import hashlib
import json
import statistics
import tempfile
import time
from collections import defaultdict
from contextlib import ExitStack, contextmanager
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from tests.test_visual_worker_runtime import capture, runtime_source
from wait_controls import CACHE, preflight

from cloud_edge_robot_arm.contracts.models import RobotState
from cloud_edge_robot_arm.edge.recovery.verification_router import VerificationBudget
from cloud_edge_robot_arm.research.pilot_worker import PILOT_WORKER_SOURCE_PATHS
from cloud_edge_robot_arm.vision.role_models import RoleModelBundle, RoleProviderSnapshot
from cloud_edge_robot_arm.vision.runtime_binding import RoleRuntimeBinding
from cloud_edge_robot_arm.vision.worker_runtime import VisualWorkerRuntime

ARCHIVE = CACHE / "b0-g1-original-source-recovery-01/single-native-01"
DT_NS = 4_166_667


def read(path):
    return json.loads(path.read_bytes())


@contextmanager
def original_shape_fixture(directory):
    directory.mkdir()
    factory = runtime_source.__wrapped__(SimpleNamespace(param="sqlite"), directory)
    data = next(factory)
    try:
        source = data["source"]
        profile = read(ARCHIVE / "role-probe/role-probe-report.json")
        frozen = profile["bundle"]
        cloud = RoleProviderSnapshot(**frozen["cloud_snapshot"])
        edge = RoleProviderSnapshot(**profile["edge_snapshot"])
        bundle = RoleModelBundle(
            cloud,
            frozen["edge_provider_id"],
            frozen["edge_provider_hash"],
            frozen["device_pipeline_hash"],
        )
        assert bundle.digest() == profile["bundle_hash"]
        binding = RoleRuntimeBinding(
            bundle,
            edge,
            profile["device_source_hashes"],
            profile["edge_policy"],
            root=source.source_root,
        )
        inventory = {
            path: value
            for sources in (cloud.source_hashes, edge.source_hashes, binding.device_source_hashes)
            for path, value in sources.items()
        }
        for path in PILOT_WORKER_SOURCE_PATHS:
            value = hashlib.sha256((ARCHIVE / "source" / path).read_bytes()).hexdigest()
            assert inventory.setdefault(path, value) == value
        bytes_total = 0
        for name, digest in inventory.items():
            archived = ARCHIVE / "source" / name
            content = archived.read_bytes()
            assert (
                hashlib.sha256(content).hexdigest() == digest and Path(name).read_bytes() == content
            )
            copied = source.source_root / name
            copied.parent.mkdir(parents=True, exist_ok=True)
            copied.write_bytes(content)
            bytes_total += len(content)
        source = replace(source, source_hashes=inventory)
        case = next((ARCHIVE / "cases").iterdir())
        policy = read(case / "policy.json")
        runtime = VisualWorkerRuntime(
            source,
            episode_id="software-runtime-episode",
            instruction=policy["instruction"],
            role_binding=binding,
            model_snapshot_hash=policy["model_snapshot_hash"],
            verification_limits=VerificationBudget(**profile["edge_policy"]["verification_budget"]),
        )
        assert runtime._local_mode is False
        state = RobotState(connected=True)
        capture(runtime, initial=True)
        runtime.reserve_plan(state)
        runtime.check_active(state)
        yield runtime, state, {"inventory_paths": len(inventory), "inventory_bytes": bytes_total}
    finally:
        data["jobs"].release_lease(data["source"].lease_id)
        data["events"].close()
        factory.close()


class ExclusiveTimers:
    """Time nested passthrough calls without summing inclusive durations."""

    def __init__(self):
        self.stack = []
        self.children = defaultdict(list)

    def wrap(self, name, original):
        def measured(instance, *args, **kwargs):
            entry = [0]
            self.stack.append(entry)
            started = time.perf_counter_ns()
            try:
                return original(instance, *args, **kwargs)
            finally:
                elapsed = time.perf_counter_ns() - started
                self.stack.pop()
                if self.stack:
                    self.stack[-1][0] += elapsed
                self.children[name].append(elapsed - entry[0])

        return measured

    def install(self, stack):
        for name in ("_read_lease", "_validate_role_sources"):
            original = getattr(VisualWorkerRuntime, name)
            stack.enter_context(patch.object(VisualWorkerRuntime, name, self.wrap(name, original)))
        for name in ("bootstrap", "verification_state"):
            original = getattr(VisualWorkerRuntime, name)
            stack.enter_context(
                patch.object(
                    VisualWorkerRuntime,
                    name,
                    property(self.wrap(name, original.fget)),
                )
            )


def timed(function):
    cpu = time.thread_time_ns()
    elapsed = time.perf_counter_ns()
    function()
    return {
        "wall_ns": time.perf_counter_ns() - elapsed,
        "thread_cpu_ns": time.thread_time_ns() - cpu,
    }


def run_positive(directory):
    with original_shape_fixture(directory) as (runtime, state, inventory):
        deadline = time.monotonic() + 30
        direct, wrapped = [], []
        timers = ExclusiveTimers()
        for _ in range(12):
            assert time.monotonic() < deadline
            direct.append(timed(lambda: runtime.check_active(state)))
            with ExitStack() as stack:
                timers.install(stack)
                wrapped.append(timed(lambda: runtime.check_active(state)))
        inclusive = sum(row["wall_ns"] for row in wrapped)
        return {
            **inventory,
            "original": direct,
            "passthrough_instrumented": wrapped,
            "exclusive_subcalls_wall_ns": dict(timers.children),
            "unclassified_wall_ns": inclusive - sum(sum(rows) for rows in timers.children.values()),
        }


def refuse(check):
    try:
        check()
    except (RuntimeError, ValueError) as error:
        return f"{type(error).__name__}: {error}"
    raise AssertionError("expected original active check to refuse")


def run_negative(root):
    result = {}
    with original_shape_fixture(root / "hard-safety") as (runtime, state, _):
        for change in ("estop_engaged", "collision_detected", "connected"):
            unsafe = state.model_copy(update={change: change != "connected"})
            result[change] = refuse(lambda unsafe=unsafe: runtime.check_active(unsafe))
            assert "safety" in result[change]
    with original_shape_fixture(root / "release") as (runtime, state, _):
        source = runtime.source
        source.job_repository.release_lease(source.lease_id)
        result["released_lease"] = refuse(lambda: runtime.check_active(state))
        assert "lease" in result["released_lease"]
    with original_shape_fixture(root / "drift") as (runtime, state, _):
        name = next(iter(runtime.role_binding.edge_snapshot.source_hashes))
        frozen = runtime.source.source_root / name
        frozen.write_bytes(frozen.read_bytes() + b"\n# distinct offline negative fixture\n")
        result["source_drift"] = refuse(lambda: runtime.check_active(state))
        assert "source" in result["source_drift"]
    return result


def main(output):
    preflight()
    with tempfile.TemporaryDirectory(prefix="bigsmall-source-cost-") as temporary:
        root = Path(temporary)
        fixtures = [run_positive(root / f"measurement-{index}") for index in range(2)]
        baseline = [timed(lambda: None) for _ in range(24)]
        negative = run_negative(root)
    medians = [statistics.median(row["wall_ns"] for row in f["original"]) for f in fixtures]
    floor = statistics.median(row["wall_ns"] for row in baseline)
    with output.open("x") as stream:
        json.dump(
            {
                "scope": "FRESH_SYNTHETIC_SQLITE_ATTEMPTS_WITH_FROZEN_B0_SOURCE_COPIES",
                "major_source_shape": "ordinary SQLite source and pending plan",
                "fixtures": fixtures,
                "empty_call": baseline,
                "direct_median_wall_ns": medians,
                "empty_median_wall_ns": floor,
                "expected_step_wall_budget_ns": DT_NS,
                "exceeds_step_budget_in_both": min(medians) > DT_NS and floor < DT_NS / 10,
                "negative_controls": negative,
                "cloud_calls": 0,
                "physical_steps": 0,
            },
            stream,
            sort_keys=True,
            indent=2,
        )
        stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    main(args.output)
