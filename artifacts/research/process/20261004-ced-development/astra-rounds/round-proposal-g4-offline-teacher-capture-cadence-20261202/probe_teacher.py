"""Compare native teacher captures through LIFT without allocating an episode."""

import argparse
import copy
import fcntl
import hashlib
import json
import os
import signal
import sys
import time
from collections import Counter
from contextlib import ExitStack, nullcontext
from dataclasses import asdict
from functools import wraps
from pathlib import Path
from unittest.mock import patch

import numpy as np
from OpenGL import GL

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
DATA = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
FROZEN = DATA / "g4-native-independent-development-20261202-01"
NESTED = ROOT / "cache/worktrees/harness-candidate-v10-phase2-20261121"
sys.path.insert(0, str(FROZEN / "runtime/src"))

from cloud_edge_robot_arm.datasets.rgbd.teacher import (  # noqa: E402
    EpisodeRecorder,
    run_teacher_episode,
)
from cloud_edge_robot_arm.research.protocol_evidence import _scene  # noqa: E402
from cloud_edge_robot_arm.simulation.config import SimulatorConfig  # noqa: E402
from cloud_edge_robot_arm.simulation.models import PhysicalFault, PhysicalFaultType  # noqa: E402
from cloud_edge_robot_arm.simulation.mujoco.camera import MuJoCoRGBDCamera  # noqa: E402
from cloud_edge_robot_arm.simulation.mujoco.skill_robot import MuJoCoSkillRobot  # noqa: E402
from cloud_edge_robot_arm.vision.capture import MuJoCoCaptureSession  # noqa: E402


class PrefixComplete(Exception):
    """Stop after the recorder has accepted the fourth post-action frame."""


class DiagnosticDeadline(BaseException):
    """Stop native work at the diagnostic BOOTTIME budget."""


def now():
    return time.clock_gettime_ns(time.CLOCK_BOOTTIME)


def sha(value):
    return hashlib.sha256(value).hexdigest()


def array_sha(values, dtype):
    return sha(np.asarray(values, dtype=dtype).tobytes())


def read(path):
    return json.loads(path.read_bytes())


def save(path, value):
    with path.open("x") as out:
        json.dump(value, out, sort_keys=True, indent=2)
        out.write("\n")


def config_for_probe():
    pools = read(FROZEN / "v1/pools.json")
    schedules = read(FROZEN / "v1/schedules.json")
    rows = [row for row in pools["recovery"] if schedules[row["assignment_id"]]["eligible"]]
    row = rows[1]
    assert row["assignment_id"] == "recovery-0002"
    assert row["scene_hash"] == "95350de0b5362bb47ab0c37674f8eb4e260485e9545e7713a6fa4d2f8ab2409f"
    assert row["scene"]["scene_parameters"]["depth_noise_m"] == 0.0
    plan = read(FROZEN / "preflight-live.stdout")
    assert plan["settle_steps"] == 120 and plan["budgets"]["rcap_s"] == 60.0
    return row, schedules[row["assignment_id"]]["fault"], plan


class CaptureTrace:
    def __init__(self, backend):
        self.backend = backend
        self.counts = Counter()
        self.capture_ns = Counter()
        self.explicit = []
        self.render_passes = []
        self.phase = "setup"
        self.kind = "implicit"

    def wrap_capture(self):
        original = MuJoCoRGBDCamera._capture

        @wraps(original)
        def observe(camera, *args, **kwargs):
            self.kind = "explicit" if kwargs.get("include_instances") else "implicit"
            label = f"{self.phase}.{self.kind}"
            start = now()
            image = original(camera, *args, **kwargs)
            self.counts[label] += 1
            self.capture_ns[label] += now() - start
            if self.phase == "teacher" and self.kind == "explicit":
                frame, segmentation, labels, hashes = image
                self.explicit.append(
                    {
                        "step": self.backend.total_physics_steps,
                        "shape": [frame.height, frame.width],
                        "rgb_dtype": "uint8",
                        "depth_dtype": "<f8",
                        "rgb_sha256": sha(frame.rgb),
                        "depth_sha256": array_sha(frame.depth, "<f8"),
                        "valid_mask_sha256": sha(frame.valid_mask),
                        "instances_sha256": array_sha(segmentation, "<i4"),
                        "labels": labels,
                        "physics_pass_sha256": hashes,
                        "intrinsics": frame.intrinsics,
                        "camera_to_world": frame.camera_to_world,
                        "calibration_version": frame.calibration_version,
                        "sim_time_s": frame.sim_time_s,
                        "frame_id": frame.frame_id,
                        "captured_at": frame.captured_at.isoformat(),
                    }
                )
            return image

        return observe

    def wrap_render(self):
        original = MuJoCoRGBDCamera._render_pass

        @wraps(original)
        def observe(camera):
            renderer = camera._renderer
            label = "depth" if renderer._depth_rendering else "rgb"
            if renderer._segmentation_rendering:
                label = "instances"
            started = now()
            data = original(camera)
            self.render_passes.append((self.phase, self.kind, label, now() - started))
            return data

        return observe


def capture_identity(recorder):
    return [
        {
            "observation_id": frame.observation.observation_id,
            "next_observation_id": frame.next_observation.observation_id,
            "observation_checksum": frame.observation.checksum_sha256,
            "next_checksum": frame.next_observation.checksum_sha256,
            "action_id": frame.action.action_id,
            "scene_id": frame.observation.scene_id,
            "sim_time_s": frame.sim_time_s,
        }
        for frame in recorder.frames
    ]


def run(mode, output):
    row, fault, config = config_for_probe()
    assert Path.cwd() == FROZEN / "runtime"
    assert os.environ["MUJOCO_GL"] == "egl" and os.environ["LIBGL_ALWAYS_SOFTWARE"] == "1"
    output.mkdir(mode=0o700)
    callbacks, actions, physical, actuators = [], [], [], []
    state_hashes = []
    phase = "setup"
    started = now()
    stop_at = started + 1_800_000_000_000
    elapsed = None
    outcome = "NOT_STARTED"
    recorder = EpisodeRecorder()
    actuator_observer = actuators.append
    alarm_original = signal.getsignal(signal.SIGALRM)
    outer = NESTED / "experiments/results/g1-visibility-pose-repair-20261124/egl.lock"
    inner = (
        ROOT
        / "artifacts/research/process/20261004-ced-development"
        / "astra-repair-execution/R07/producer/renderer.lock"
    )

    def check_time(*_unused):
        remaining = stop_at - now()
        if remaining <= 0:
            raise DiagnosticDeadline("diagnostic BOOTTIME limit reached")
        signal.setitimer(signal.ITIMER_REAL, remaining / 1e9)

    def physical_observer(observation):
        physical.append(observation)
        state_hashes.append(MuJoCoRGBDCamera._physics_state_hash(backend._data))
        if observation.physics_step % 32 == 0 and now() >= stop_at:
            raise DiagnosticDeadline("diagnostic BOOTTIME limit reached during physics")

    def checkpoint(kind):
        check_time()
        assert_observer()
        callbacks.append((kind, backend.total_physics_steps, backend.get_sim_time(), now()))
        if kind == "AFTER_CAPTURE" and len(recorder.frames) == 4:
            assert len(actions) == 4 and recorder.frames[-1].action.action_type == "LIFT"
            raise PrefixComplete()

    def reject_cached_read(*_args, **_kwargs):
        raise AssertionError("teacher attempted a cached RGB-D read")

    def assert_observer():
        assert backend._actuator_observer is actuator_observer
        assert backend._episode_id == episode

    with ExitStack() as locks:
        for path in (outer, inner):
            lock = locks.enter_context(path.open("rb"))
            fcntl.flock(lock, fcntl.LOCK_EX)
        signal.signal(signal.SIGALRM, check_time)
        check_time()
        try:
            with MuJoCoCaptureSession(SimulatorConfig(**config["config"])) as session:
                backend = session._backend
                robot = MuJoCoSkillRobot(backend)
                trace = CaptureTrace(backend)
                with (
                    patch.object(MuJoCoRGBDCamera, "_capture", trace.wrap_capture()),
                    patch.object(MuJoCoRGBDCamera, "_render_pass", trace.wrap_render()),
                    patch.object(backend, "get_sensor_frame", reject_cached_read),
                    patch.object(robot, "observe", reject_cached_read),
                    ExitStack() as installed,
                ):
                    session.apply_scene(_scene(row))
                    episode = backend._episode_id
                    installed.enter_context(backend.observe_actuator_steps(actuator_observer))
                    assert_observer()
                    assert backend._sensor_noise_std_m == 0.0
                    assert robot._visual_servo_session is None and not backend._execution_guard_used
                    random_before = copy.deepcopy(backend._rng.bit_generator.state)
                    with backend.observe_physics_steps(physical_observer):
                        backend.step(steps=config["settle_steps"])
                        assert_observer()
                        initial_frame = backend._sensor_frame
                        assert initial_frame.rgb is not None and initial_frame.depth
                        assert initial_frame.episode_id == backend._episode_id
                        assert initial_frame.sim_time_s == backend.get_sim_time()
                        assert backend._camera is not None
                        backend._camera._renderer._gl_context.make_current()
                        renderer = GL.glGetString(GL.GL_RENDERER).decode()
                        assert "llvmpipe" in renderer.lower() or "softpipe" in renderer.lower(), (
                            renderer
                        )
                        fault_start = now()
                        stop_at = min(stop_at, fault_start + 60_000_000_000)
                        check_time()
                        backend.inject_fault(
                            PhysicalFault(PhysicalFaultType.TARGET_MOTION, fault["parameters"])
                        )
                        for _ in range(241):
                            if backend.fault_records[-1]["event"] == "TARGET_MOTION_FINISHED":
                                break
                            backend.step(steps=1)
                    finished = backend.fault_records[-1]
                    assert finished["event"] == "TARGET_MOTION_FINISHED"
                    recovery_step = backend.total_physics_steps
                    assert finished["physics_step"] == 360 and recovery_step == 361
                    assert_observer()
                    phase = "teacher"
                    trace.phase = phase
                    scope = (
                        backend.sensor_capture_on_demand() if mode == "candidate" else nullcontext()
                    )
                    try:
                        with scope:
                            run_teacher_episode(
                                _scene(row),
                                robot,
                                recorder,
                                settle_steps=0,
                                physical_observer=physical_observer,
                                action_observer=actions.append,
                                execution_checkpoint=checkpoint,
                            )
                    except PrefixComplete:
                        outcome = "LIFT_PREFIX_COMPLETE"
                    except DiagnosticDeadline:
                        outcome = "BOOTTIME_EXPIRED"
                    assert not backend._sensor_capture_on_demand
                    elapsed = now() - fault_start
                    fault_events = backend.fault_records
                    random_after = copy.deepcopy(backend._rng.bit_generator.state)
                    terminal_step = backend.total_physics_steps
                    assert_observer()
                    commands = backend.command_records
                assert backend._actuator_observer is None
                signal.setitimer(signal.ITIMER_REAL, 0.0)
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0.0)
            signal.signal(signal.SIGALRM, alarm_original)
    evidence = {
        "mode": mode,
        "episode_id": episode,
        "scope": "NATIVE_LIFT_PREFIX_DIAGNOSTIC",
        "outcome": outcome,
        "frame_chain": capture_identity(recorder),
        "fault_to_prefix_wall_ns": elapsed,
        "row_scene_hash": row["scene_hash"],
        "renderer": renderer,
        "fault_events": fault_events,
        "fault_end_event_step": finished["physics_step"],
        "teacher_start_step": recovery_step,
        "random_before": random_before,
        "random_after": random_after,
        "terminal_step": terminal_step,
        "capture_counts": dict(trace.counts),
        "capture_ns": dict(trace.capture_ns),
        "render_passes": trace.render_passes,
        "explicit": trace.explicit,
        "checkpoints": callbacks,
        "actions": actions,
        "canonical_allocations": 0,
        "native_state_hashes": state_hashes,
    }
    save(output / "trace.json", evidence)
    save(output / "physics.json", [asdict(row) for row in physical])
    save(output / "actuators.json", [asdict(row) for row in actuators])
    save(output / "commands.json", commands)
    print(
        json.dumps(
            {
                "outcome": outcome,
                "mode": mode,
                "step": terminal_step,
                "fault_to_prefix_wall_ns": elapsed,
                "captures": trace.counts,
            },
            indent=2,
        )
    )
    return 0 if outcome == "LIFT_PREFIX_COMPLETE" else 3


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("baseline", "candidate"))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    raise SystemExit(run(args.mode, args.output))
