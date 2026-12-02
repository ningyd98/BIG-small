"""Attribute source checks on a new SQLite lease using the actual B0 candidate tree."""

import hashlib
import importlib
import json
import os
import runpy
import statistics
import sys
import threading
import time
from collections import Counter
from contextlib import ExitStack
from functools import wraps
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
ROUNDS = HERE.parent
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
FLOAT = runpy.run_path(
    str(ROUNDS / "round-proposal-b0-capture-float-native-20261202/run_float_wait.py")
)
TREE = FLOAT["PRIVATE"] / "candidate"
OUTPUT = CACHE / "b0-owner-source-audit-01"
PROBE = ROUNDS / "round-proposal-b0-live-guard-post-projection-20261202"


def plain(path):
    return json.loads(path.read_bytes())


def file_sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def measure_direct(action):
    wall, cpu = time.perf_counter_ns(), time.thread_time_ns()
    action()
    return {"wall_ns": time.perf_counter_ns() - wall, "cpu_ns": time.thread_time_ns() - cpu}


def measure_probed(action, attribution, timer_class, heavy=False, positive=False):
    timer = timer_class()
    runtime_module = attribution.worker_runtime
    owner_module = attribution.worker_owner
    bindings = importlib.import_module("cloud_edge_robot_arm.vision.runtime_binding")
    roles = importlib.import_module("cloud_edge_robot_arm.vision.role_models")
    othread = threading.get_native_id()
    role_depth = pin_depth = 0
    reads = Counter()
    bytes_read = Counter()
    hashed = Counter()
    most_recent = None

    def owner_thread():
        return threading.get_native_id() == othread

    def hook(stack, module, attr, label, enabled=lambda: True):
        original = getattr(module, attr)
        timed = timer.wrap(original, attr, label)

        @wraps(original)
        def wrapper(*args, **kwargs):
            operation = timed if owner_thread() and enabled() else original
            return operation(*args, **kwargs)

        stack.enter_context(patch.object(module, attr, wrapper))

    def with_role(original):
        @wraps(original)
        def wrapper(*args, **kwargs):
            nonlocal role_depth
            if not owner_thread():
                return original(*args, **kwargs)
            role_depth += 1
            try:
                with timer.span("_validate_role_sources", "whole_role"):
                    if positive:
                        with timer.span("known_fake_delay", "positive_delay"):
                            time.sleep(0.001)
                    return original(*args, **kwargs)
            finally:
                role_depth -= 1

        return wrapper

    def with_pin(original):
        @wraps(original)
        def wrapper(*args, **kwargs):
            nonlocal pin_depth
            if not owner_thread() or not role_depth:
                return original(*args, **kwargs)
            pin_depth += 1
            try:
                with timer.span("pin_worker_source_inventory", "inventory"):
                    return original(*args, **kwargs)
            finally:
                pin_depth -= 1

        return wrapper

    read_original, sha_original, resolve_original = Path.read_bytes, hashlib.sha256, Path.resolve

    def read_record(path):
        nonlocal most_recent
        if not owner_thread() or not pin_depth:
            return read_original(path)
        with timer.span("read_bytes", "read_source"):
            content = read_original(path)
        name = path.relative_to(TREE).as_posix()
        reads[name] += 1
        bytes_read[name] += len(content)
        most_recent = (name, content)
        return content

    def sha_record(*args, **kwargs):
        nonlocal most_recent
        if not owner_thread() or not pin_depth:
            return sha_original(*args, **kwargs)
        assert most_recent is not None and args[0] is most_recent[1]
        with timer.span("file_sha256", "hash_source"):
            digest = sha_original(*args, **kwargs)
        hashed[most_recent[0]] += 1
        most_recent = None
        return digest

    def resolve_record(path, *args, **kwargs):
        if not owner_thread() or not role_depth:
            return resolve_original(path, *args, **kwargs)
        group = "root_resolve" if path == TREE else "file_resolve"
        with timer.span("resolve", group):
            return resolve_original(path, *args, **kwargs)

    with ExitStack() as stack:
        klass = runtime_module.VisualWorkerRuntime
        stack.enter_context(
            patch.object(klass, "_validate_role_sources", with_role(klass._validate_role_sources))
        )
        original_pin = runtime_module.pin_worker_source_inventory
        stack.enter_context(
            patch.object(runtime_module, "pin_worker_source_inventory", with_pin(original_pin))
        )
        for module, attr, group in (
            (bindings.RoleRuntimeBinding, "evidence", "binding_evidence"),
            (roles.RoleModelBundle, "digest", "bundle_digest"),
            (roles.RoleProviderSnapshot, "digest", "provider_digest"),
            (runtime_module, "configuration_hash", "configuration_digest"),
        ):
            hook(stack, module, attr, group, lambda: role_depth > 0)
        hook(stack, klass, "_read_lease", "worker_lease")
        hook(stack, attribution.pilot_worker.PilotWorkerAttempt, "_read_lease", "pilot_lease")
        hook(stack, klass, "_runtime_option_sources", "worker_options")
        if heavy:
            for module, attr, group in (
                (owner_module, "_plain_worker_sources", "inventory_normalization"),
                (Path, "is_file", "regular_check"),
                (Path, "is_symlink", "symlink_check"),
                (os, "lstat", "lstat"),
                (os, "stat", "stat"),
            ):
                hook(stack, module, attr, group, lambda: pin_depth > 0)
            stack.enter_context(patch.object(Path, "read_bytes", read_record))
            stack.enter_context(patch.object(Path, "resolve", resolve_record))
            stack.enter_context(patch.object(hashlib, "sha256", sha_record))
        with timer.enabled(), timer.span("actual_guard_endpoint", "endpoint"):
            action()
    trace = timer.report()
    assert not role_depth and not pin_depth and most_recent is None and not trace["other_threads"]
    counts = trace["owner_calls_by_group"]
    assert sum(trace["owner_self_wall_ns_by_group"].values()) == trace["owner_wall_ns"]
    assert reads == hashed
    return {
        "wall_ns": trace["owner_wall_ns"],
        "cpu_ns": trace["owner_cpu_ns"],
        "counts": counts,
        "exclusive_wall_ns": trace["owner_self_wall_ns_by_group"],
        "exclusive_cpu_ns": dict(
            Counter(
                {
                    label: sum(
                        span["self_cpu_ns"] for span in trace["spans"] if span["group"] == label
                    )
                    for label in counts
                }
            )
        ),
        "inclusive_role_wall_ns": sum(
            span["inclusive_wall_ns"] for span in trace["spans"] if span["group"] == "whole_role"
        ),
        "inclusive_inventory_wall_ns": sum(
            span["inclusive_wall_ns"] for span in trace["spans"] if span["group"] == "inventory"
        ),
        "real_reads": dict(reads),
        "real_file_bytes": dict(bytes_read),
        "real_file_hashes": dict(hashed),
    }


def main(order):
    assert sys.flags.isolated and sys.dont_write_bytecode and Path.cwd() == TREE
    plan = plain(HERE / "plan.json")
    assert all(file_sha(ROOT / name) == sha for name, sha in plan["input_sha256"].items())
    prior = FLOAT["bind_imports"](TREE)
    core = prior.previous
    core.NOMINAL = FLOAT["NOMINAL"]
    authority = FLOAT["validate_inputs"](core)
    sys.path.insert(0, str(PROBE))
    attribution = importlib.import_module("attribute_guard")
    live, timer = attribution.live, prior.profile.WaitTiming
    sys.addaudithook(core.forbid_network)
    candidate_role, (planner, binding) = FLOAT["checked_roles"](core, TREE, authority)
    assert candidate_role == plain(FLOAT["PRIVATE"] / "candidate.role.json")
    inventory = plain(FLOAT["TRIAL"] / "actual-worker-sources.json")
    registration = plain(FLOAT["TRIAL"] / "registration.json")
    scene = core.SceneSpec.model_validate(registration["scene"])
    assignment = core.assignment(scene, registration)
    assignment["assignment_id"] = "software-only-role-cost"
    output = OUTPUT / order
    output.mkdir(mode=0o700)
    (output / "case").mkdir()
    assert order in {"AB", "BA"}
    with live.PilotWorkerAttempt(
        planner=planner,
        binding=binding,
        assignment=assignment,
        directory=output / "case",
        runtime_directory=output / "runtime",
        timeout_s=120,
    ) as owner:
        assert dict(owner.source.source_hashes) == inventory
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
        current = runtime.bootstrap
        assert current.pending_claim_id == claim and current.revision == 3
        estimates = {}
        for name, action, nroles, leases in (
            ("active", fixture.check_active, 1, 2),
            ("owned_wait", lambda: runtime.assert_owned_plan_wait(claim, state), 4, 4),
        ):
            methods = {
                "direct": measure_direct,
                "light": lambda call: measure_probed(call, attribution, timer),
                "heavy": lambda call: measure_probed(call, attribution, timer, heavy=True),
            }
            modes = list(methods) if order == "AB" else list(reversed(methods))
            observations = {}
            for method in modes:
                for _ in range(3):
                    methods[method](action)
                observations[method] = [methods[method](action) for _ in range(12)]
            for method in ("light", "heavy"):
                for item in observations[method]:
                    counters = Counter(item["counts"])
                    assert counters["whole_role"] == counters["inventory"] == nroles
                    assert counters["pilot_lease"] + counters["worker_lease"] == leases
                    if method == "heavy":
                        assert (
                            item["real_reads"]
                            == item["real_file_hashes"]
                            == dict.fromkeys(inventory, nroles)
                        )
            positive = measure_probed(action, attribution, timer, positive=True)
            assert positive["counts"]["positive_delay"] == nroles
            assert positive["exclusive_wall_ns"]["positive_delay"] >= nroles * 1_000_000
            estimates[name] = {
                "measurements": observations,
                "positive": positive,
                "role_calls": nroles,
            }
        assert runtime.bootstrap.digest() == current.digest()
    leases = owner.jobs.list_leases(owner.run_id)
    attempts = owner.jobs.list_attempts(owner.run_id)
    assert len(leases) == len(attempts) == 1 and leases[0].released_at is not None
    assert attempts[0].ended_at is not None
    result = {
        "order": order,
        "trial_root": str(TREE),
        "cpu": min(os.sched_getaffinity(0)),
        "source_files": len(inventory),
        "bootstrap_characters": len(current.to_json()),
        "endpoints": estimates,
        "empty_direct_median_ns": statistics.median(
            measure_direct(lambda: None)["wall_ns"] for _ in range(12)
        ),
        "released_real_lease": True,
        "terminal_real_attempt": True,
        "cloud_requests": 0,
        "native_steps": 0,
    }
    core.write(output / "result.json", result)


if __name__ == "__main__":
    main(sys.argv[1])
