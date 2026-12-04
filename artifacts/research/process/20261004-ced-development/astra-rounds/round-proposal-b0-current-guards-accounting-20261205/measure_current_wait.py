"""Measure the existing WAIT guard path with genuine SQLite ownership and zero physics."""

import argparse
import os
import sys
import threading
import time
from collections import defaultdict
from contextlib import ExitStack
from datetime import UTC, datetime
from functools import wraps
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "round-proposal-g3-workbench-bound-positive-20261205"))
from run_workbench_bound import (  # noqa: E402
    ROLE_ROOT,
    ROOT,
    digest,
    options,
    prohibit_network,
    read,
    save,
    setup,
)


class Accounting:
    def __init__(self):
        self.running = []
        self.exclusive_ns = defaultdict(int)
        self.calls = defaultdict(int)

    def measure(self, name, function):
        @wraps(function)
        def call(*args, **kwargs):
            frame = [0]
            self.running.append(frame)
            started = time.perf_counter_ns()
            try:
                return function(*args, **kwargs)
            finally:
                elapsed = time.perf_counter_ns() - started
                assert self.running.pop() is frame
                self.exclusive_ns[name] += elapsed - frame[0]
                self.calls[name] += 1
                if self.running:
                    self.running[-1][0] += elapsed

        return call


def measure_batch(owner, runtime, state, claim_id, stack, trace):
    from cloud_edge_robot_arm.repositories.event_autonomy.sqlite import (
        SQLiteEventAutonomyRepository,
    )
    from cloud_edge_robot_arm.simulation_runtime.sqlite_repository import (
        SQLiteSimulationJobRepository,
    )
    from cloud_edge_robot_arm.vision import execution, worker_runtime
    from cloud_edge_robot_arm.vision.request_control import bounded_model_call

    run = object.__new__(execution._VisualEpisode)
    run.worker_runtime = runtime
    run._physics_observer_thread = threading.get_ident()
    run._worker_plan_wait_claim = claim_id
    run.require_continuous_grasp = False
    run.robot = SimpleNamespace(get_state=lambda: state)
    run.deadline = time.monotonic() + 105
    run.policy = SimpleNamespace(cancelled=owner.cancelled, raw_recorder=None)
    run.backend = SimpleNamespace(_episode_id=runtime.episode_id)
    accounting = Accounting()
    if trace:
        entries = (
            (worker_runtime, "pin_worker_source_inventory", "source_inventory"),
            (runtime, "_validate_role_sources", "role_checks_outside_inventory"),
            (runtime, "_read_lease", "owner_lease"),
            (runtime, "_check_optional_sources", "optional_state_outside_its_leaves"),
            (runtime, "_runtime_option_sources", "job_options_outside_sql"),
            (SQLiteSimulationJobRepository, "get_job", "job_sql"),
            (SQLiteEventAutonomyRepository, "get_visual_bootstrap", "bootstrap_sql_decode"),
            (runtime, "check_active", "worker_check_outside_its_leaves"),
            (runtime, "assert_owned_plan_wait", "wait_claim_outside_its_leaves"),
            (run, "check_active", "episode_check_outside_its_leaves"),
        )
        for member, attr, label in entries:
            stack.enter_context(
                patch.object(member, attr, accounting.measure(label, getattr(member, attr)))
            )
        run.policy.cancelled = accounting.measure("cooperative_or_episode_cancel", owner.cancelled)

    def sample():
        entered = threading.Event()
        release = threading.Event()
        phases = []
        callbacks = []

        def provider():
            entered.set()
            assert release.wait(15)
            return "software provider ready"

        def step(steps):
            assert steps == 8
            for count in range(1, steps + 1):
                run.monitor_physics_state()
                run._wait_step_checkpoint()
                callbacks.append(count)

        def cooperative(checkpoint):
            phases.append(len(callbacks))
            if len(phases) == 3:
                assert entered.wait(3)
                run._advance_wait_steps(8, checkpoint)
                release.set()

        run.backend.step = step
        accounting.exclusive_ns.clear()
        accounting.calls.clear()
        beginning = time.perf_counter_ns()
        try:
            result = bounded_model_call(
                provider,
                timeout_s=15,
                cancelled=run.policy.cancelled,
                resource_key="isolated-b0-software-guard",
                cooperative_wait=cooperative,
            )
        finally:
            release.set()
        elapsed = time.perf_counter_ns() - beginning
        assert result == "software provider ready" and callbacks == list(range(1, 9))
        assert run._wait_step_checkpoint is None and phases[:3] == [0, 0, 0]
        measured = dict(accounting.exclusive_ns)
        assert not accounting.running and sum(measured.values()) <= elapsed
        return {
            "wall_ns": elapsed,
            "exclusive_ns": measured,
            "calls": dict(accounting.calls),
            "unattributed_ns": elapsed - sum(measured.values()),
            "callback_phases": phases,
        }

    for _ in range(3):
        sample()
    samples = [sample() for _ in range(12)]
    try:
        runtime.assert_owned_plan_wait("foreign-plan-claim", state)
    except RuntimeError:
        pass
    else:
        raise AssertionError("foreign pending PLAN claim was accepted")
    assert runtime.bootstrap.pending_claim_id == claim_id
    return samples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("parent_network_namespace")
    parser.add_argument("--trace", action="store_true")
    args = parser.parse_args()
    os.umask(0o077)
    assert str(Path("/proc/self/ns/net").readlink()) != args.parent_network_namespace
    sys.addaudithook(prohibit_network)
    previous, role = setup(Path.cwd())
    plan = read(HERE / "plan.json")
    for name, expected in plan["inputs_sha256"].items():
        if not name.startswith("git:"):
            assert digest(ROOT / name) == expected, name
        else:
            assert digest(Path.cwd() / name.split(":", 2)[2]) == expected, name

    from cloud_edge_robot_arm.contracts import RobotState
    from cloud_edge_robot_arm.edge.recovery.verification_router import VerificationBudget
    from cloud_edge_robot_arm.research.freeze_evidence import _registered_observation
    from cloud_edge_robot_arm.research.pilot_worker import PilotWorkerAttempt
    from cloud_edge_robot_arm.vision.observations import RGBDObservation
    from cloud_edge_robot_arm.vision.worker_runtime import VisualWorkerRuntime

    args.output.mkdir(mode=0o700)
    case = args.output / "case"
    case.mkdir()
    planner, binding = options("measurement", args.output, previous, role)
    assignment = read(ROLE_ROOT / "worker-preflight-a.json")["assignment"]
    assignment["assignment_id"] = "software-b0-guard-accounting-no-scene-allocation"
    template = _registered_observation(ROLE_ROOT / "worker/case/frames/001")
    state = RobotState(connected=True)
    with PilotWorkerAttempt(
        planner=planner,
        binding=binding,
        assignment=assignment,
        directory=case,
        runtime_directory=args.output / "jobs",
        timeout_s=120,
    ) as owner:
        episode = "software-guard-" + owner.run_id
        worker = VisualWorkerRuntime(
            owner.source,
            episode_id=episode,
            instruction=owner.instruction,
            role_binding=binding,
            model_snapshot_hash=planner.model_snapshot.digest(),
            verification_limits=VerificationBudget(**binding.edge_policy["verification_budget"]),
        )
        capture_claim = worker.reserve_capture(state, initial=True)
        frame_id = episode + "-capture"
        frame = RGBDObservation.model_validate(
            template.model_dump()
            | {
                "observation_id": frame_id,
                "frame_id": frame_id,
                "episode_id": episode,
                "captured_at": datetime.now(UTC),
                "checksum_sha256": "",
            }
        )
        worker.complete_capture(capture_claim, frame, state)
        claim = worker.reserve_plan(state)
        before = worker.bootstrap.to_json()
        with ExitStack() as patches:
            results = measure_batch(owner, worker, state, claim, patches, args.trace)
        assert before == worker.bootstrap.to_json() and worker.bootstrap.revision == 3
        assert len(owner.source.source_hashes) == 53
    save(
        args.output / "result.json",
        {
            "scope": "LIVE_SQLITE_SOFTWARE_GUARDS_ZERO_PHYSICS_ZERO_CLOUD",
            "eight_observer_callbacks_per_sample": True,
            "trace_enabled": args.trace,
            "cpu_affinity": sorted(os.sched_getaffinity(0)),
            "samples": results,
            "bootstrapped_source_bytes": len(before.encode()),
            "source_inventories": 53,
            "foreign_claim_rejected": True,
            "physics_steps": 0,
            "provider_requests": 0,
        },
    )


if __name__ == "__main__":
    main()
