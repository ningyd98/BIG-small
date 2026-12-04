"""Check native WAIT frames and guard boundaries in a standalone MuJoCo fixture."""

import argparse
import fcntl
import hashlib
import json
import os
import sys
import time
from contextlib import ExitStack
from pathlib import Path
from threading import get_ident
from types import SimpleNamespace

ROOT = next(path for path in Path(__file__).resolve().parents if (path / ".git").exists())
LOCKS = (
    ROOT
    / "cache/worktrees/harness-candidate-v10-phase2-20261121"
    / "experiments/results/g1-visibility-pose-repair-20261124/egl.lock",
    ROOT
    / "artifacts/research/process/20261004-ced-development"
    / "astra-repair-execution/R07/producer/renderer.lock",
)


class LocalCheckpointFailure(RuntimeError):
    pass


def prohibit_network(event, args):
    if event == "socket.getaddrinfo" or (
        event in {"socket.connect", "socket.sendto"} and args[0].family in {2, 10}
    ):
        raise PermissionError("internet sockets prohibited for native WAIT fixture")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def run(mode, directory):
    from cloud_edge_robot_arm.edge.runtime.skill_executor import SkillExecutor
    from cloud_edge_robot_arm.edge.runtime.skill_registry import SkillRegistry
    from cloud_edge_robot_arm.research import clock as clock_module
    from cloud_edge_robot_arm.simulation.config import SimulatorConfig
    from cloud_edge_robot_arm.simulation.models import PhysicalScenarioConfig
    from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend
    from cloud_edge_robot_arm.simulation.mujoco.camera import MuJoCoRGBDCamera
    from cloud_edge_robot_arm.simulation.mujoco.skill_robot import MuJoCoSkillRobot
    from cloud_edge_robot_arm.vision.capture import MuJoCoCaptureSession
    from cloud_edge_robot_arm.vision.execution import _VisualEpisode
    from cloud_edge_robot_arm.vision.raw_recorder_v3 import (
        RECORDER_SOURCE_PATHS,
        VisualRawRecorderV3,
    )

    config = SimulatorConfig(
        seed=2026120403, domain_randomization=False, render_rgb=True, render_depth=True
    )
    scenario = PhysicalScenarioConfig.scenario("S01_NORMAL_STATIC", seed=config.seed)
    backend = MuJoCoPhysicsBackend()
    output = {}
    durations = []
    source_root = Path.cwd()
    sources = {name: digest(source_root / name) for name in sorted(RECORDER_SOURCE_PATHS)}
    outer_thread = get_ident()
    fake_time = SimpleNamespace(now=0.0)
    clock_module.time = SimpleNamespace(monotonic=lambda: fake_time.now)

    try:
        backend.initialize(config)
        backend._sensor_noise_std_m = 0.0
        robot = MuJoCoSkillRobot(backend)
        executor = SkillExecutor(robot=robot, registry=SkillRegistry.default())
        with (
            MuJoCoCaptureSession(config, backend=backend) as capture,
            VisualRawRecorderV3(
                backend,
                capture,
                executor,
                directory=directory / "raw",
                source_root=source_root,
                source_hashes=sources,
            ) as recorder,
        ):
            backend.reset(scenario)
            output["reset_state_sha256"] = MuJoCoRGBDCamera._physics_state_hash(backend._data)
            with recorder.purpose("SETTLE"):
                backend.step(steps=120)
            output["settled_state_sha256"] = MuJoCoRGBDCamera._physics_state_hash(backend._data)

            # The standalone fixture has no job, lease, or provider. Its active check
            # records the same call sites on both arms, while backend guards are real.
            run = object.__new__(_VisualEpisode)
            run.backend = backend
            run.policy = SimpleNamespace(raw_recorder=recorder)
            run.require_continuous_grasp = False
            run._physics_observer_thread = outer_thread
            active_checks = []
            guard_checks = []
            observed_steps = []
            callback_steps = []

            def check_active():
                assert get_ident() == outer_thread
                active_checks.append(backend.total_physics_steps)

            def guard(boundary):
                assert get_ident() == outer_thread
                guard_checks.append([boundary.kind, boundary.phase, boundary.physics_step])

            def observe(sample):
                observed_steps.append(sample.physics_step)
                run.monitor_physics_state()
                callback = getattr(run, "_wait_step_checkpoint", None)
                if callback is not None:
                    callback()

            def checkpoint():
                callback_steps.append(backend.total_physics_steps)
                if mode == "aborted" and backend.total_physics_steps == 121:
                    raise LocalCheckpointFailure("controlled failure immediately after step 121")

            run.check_active = check_active
            clock = clock_module.ExperimentClock(
                config.physics_dt_s,
                run._advance_wait_steps,
                read_progress=lambda: (backend._episode_id, backend.total_physics_steps),
            )
            clock.begin_wait()
            try:
                with backend.enforce_execution_guard(guard), backend.observe_physics_steps(observe):
                    for expected in (8, 12):
                        fake_time.now = config.physics_dt_s * (expected + 0.25)
                        started = time.monotonic_ns()
                        try:
                            if mode == "original":
                                clock.advance_wait()
                            else:
                                clock.advance_wait_cooperatively(
                                    run._advance_wait_steps, checkpoint
                                )
                        finally:
                            durations.append(time.monotonic_ns() - started)
                    assert mode != "aborted"
            except LocalCheckpointFailure:
                assert mode == "aborted"
            finally:
                run._physics_observer_thread = None
            assert getattr(run, "_wait_step_checkpoint", None) is None
            stop_commands = [
                (entry["type"], entry["physics_step"], entry["accepted"])
                for entry in backend.command_records
            ]
            final_step = 121 if mode == "aborted" else 132
            assert backend.total_physics_steps == final_step
            assert observed_steps == list(range(121, final_step + 1))
            assert stop_commands == [
                ("hold_current_joints", final_step, True),
                ("emergency_stop", final_step, True),
            ]
            assert abs(clock.sim_elapsed_s() - (final_step - 120) * config.physics_dt_s) < 1e-9
            output.update(
                active_checks=active_checks,
                guard_checks=guard_checks,
                observed_steps=observed_steps,
                callback_steps=callback_steps,
                final_step=final_step,
                wait_sim_seconds=clock.sim_elapsed_s(),
                final_state_sha256=MuJoCoRGBDCamera._physics_state_hash(backend._data),
                stop_commands=stop_commands,
            )
    finally:
        backend.shutdown()

    raw = directory / "raw"
    ledger = json.loads((raw / "allocation-ledger.json").read_bytes())
    assert ledger["actual_observed_reset"] and ledger["source_binding"] == "UNBOUND"
    assert not ledger["observer_failures"] and not ledger["allocated_action_span_ids"]
    operations = [
        [row["kind"], row["phase"], row["physics_step"], row["error_type"]]
        for row in ledger["backend_operation_ledger"]
    ]
    captures = [step for kind, phase, step, _ in operations if (kind, phase) == ("CAPTURE", "END")]
    assert captures == ([0, 120] if mode == "aborted" else [0, 120, 128, 132])
    frame_hashes = {
        str(path.relative_to(raw)): digest(path)
        for path in sorted((raw / "frames").rglob("*"))
        if path.name in {"rgb.png", "depth.f32", "mask.u8"}
    }
    return {
        "scope": "NATIVE_BACKEND_FIXTURE_NO_WORKER_ROLE_OR_PROVIDER",
        "mode": mode,
        "batch_wall_ns": durations,
        "guard_and_sensor": output
        | {
            "operations": operations,
            "capture_steps": captures,
            "frame_hashes": frame_hashes,
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("original", "cooperative", "aborted"))
    parser.add_argument("directory", type=Path)
    parser.add_argument("host_network_namespace")
    args = parser.parse_args()
    os.umask(0o077)
    assert str(Path("/proc/self/ns/net").readlink()) != args.host_network_namespace
    sys.addaudithook(prohibit_network)
    sys.path[:0] = [str(Path.cwd() / "src"), str(Path.cwd())]
    with ExitStack() as locks:
        for path in LOCKS:
            fcntl.flock(locks.enter_context(path.open("rb")), fcntl.LOCK_EX | fcntl.LOCK_NB)
        args.directory.mkdir()
        result = run(args.mode, args.directory)
        with (args.directory / "result.json").open("x") as stream:
            json.dump(result, stream, sort_keys=True, indent=2, allow_nan=False)
            stream.write("\n")
