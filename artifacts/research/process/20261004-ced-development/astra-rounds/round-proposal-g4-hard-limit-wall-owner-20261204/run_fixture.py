"""Run one short private fixture through the unmodified production wall hooks."""
import fcntl
import hashlib
import importlib.metadata
import json
import os
import shutil
import signal
import sys
import time
import traceback
from contextlib import ExitStack
from pathlib import Path

import mujoco
import numpy as np
from OpenGL import GL

from cloud_edge_robot_arm.datasets.rgbd import teacher
from cloud_edge_robot_arm.research import protocol_generation as generation
from cloud_edge_robot_arm.simulation.models import GripperCommand, JointCommand
from cloud_edge_robot_arm.simulation.mujoco import episode_evaluator as evaluation
from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend
from cloud_edge_robot_arm.simulation.mujoco.skill_robot import MuJoCoSkillRobot
from cloud_edge_robot_arm.vision.capture import MuJoCoCaptureSession

root, outer, original = map(lambda value: Path(value).resolve(strict=True), sys.argv[1:4])
mode = sys.argv[4]
assert mode in {"fault", "safe"}
output = root / mode
assert not any(output.iterdir())
inputs = root / "inputs"
plan = json.loads((inputs / f"{mode}.json").read_bytes())
assert plan["protocol_hash"] == hashlib.sha256((inputs / "protocol.json").read_bytes()).hexdigest()
assert plan["eligible"] is False
assert generation._RECOVERY_WALL_PLATFORM_EVIDENCE.is_relative_to(root / "export")
for module in (evaluation, teacher, generation):
    assert Path(module.__file__).is_relative_to(root / "export")
criteria = evaluation.CompletionCriteria("object", "target_region")
original_step = MuJoCoPhysicsBackend._advance_unobserved_physics_step
original_apply_control = MuJoCoPhysicsBackend._apply_control
original_notify = MuJoCoPhysicsBackend._notify_physics_observer
original_move = MuJoCoSkillRobot.move_above
original_scene = MuJoCoCaptureSession.apply_scene

observation = {
    "case": mode, "native_steps": [], "applied_for_steps": [], "retry_rejections": {},
    "renderer": None,
    "dependency_versions": {name: importlib.metadata.version(name)
                            for name in ("mujoco", "numpy", "pydantic", "pillow")},
    "project_imports": {module.__name__: hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest()
                        for module in (evaluation, teacher, generation)},
}
checkpoint = None

class FixtureCap(RuntimeError):
    """Artificial end for the no-fault development control."""

def boot_ns():
    return time.clock_gettime_ns(time.CLOCK_BOOTTIME)

def timer():
    remaining, interval = signal.getitimer(signal.ITIMER_REAL)
    handler = signal.getsignal(signal.SIGALRM)
    return {"remaining_s": remaining, "interval_s": interval,
            "handler": getattr(handler, "__qualname__", str(handler)), "boottime_ns": boot_ns()}

def apply_scene(self, scene):
    original_scene(self, scene)
    observation["outer_timer"] = timer()

def inject_and_move(self, *args, **kwargs):
    global checkpoint
    backend = self._backend
    owners = list(generation._RECOVERY_WALL_OWNERS.values())
    assert len(owners) == 1 and owners[0]._backend is backend
    assert generation._ACTIVE_WALL_ALARMS
    observation["fault_timer"] = timer()
    assert 0 < observation["fault_timer"]["remaining_s"] <= 60
    assert observation["fault_timer"]["interval_s"] == 0
    checkpoint = backend.total_physics_steps
    initial = plan["fixtures"][mode]
    if initial is not None:
        joint = backend._model.joint("finger_right_joint")
        backend._data.qpos[joint.qposadr[0]] = initial["right_m"]
        backend._data.qvel[joint.dofadr[0]] = initial["velocity_m_s"]
        backend._mujoco.mj_forward(backend._model, backend._data)
    snapshot = backend.current_physics_observation()
    assert evaluation.first_joint_limit_breach(snapshot) is None
    observation["skill_start_step"] = checkpoint
    observation["skill_start_right_m"] = snapshot.finger_positions_m[1]
    return original_move(self, *args, **kwargs)

def advance(self):
    previous = self.total_physics_steps
    assert previous < 64
    original_step(self)
    assert self.total_physics_steps == previous + 1
    observation["native_steps"].append(self.total_physics_steps)

def apply_control(self):
    if self.total_physics_steps >= plan["diagnostic_step_cap"]:
        raise FixtureCap("diagnostic cap before next CONTROL/PRE")
    original_apply_control(self)
    observation["applied_for_steps"].append(self.total_physics_steps + 1)

def inspect_stop(self, observer):
    try:
        return original_notify(self, observer)
    except generation.RecoveryHardLimitStop as primary:
        observed = self.current_physics_observation()
        observation["first_stop"] = {
            "step": observed.physics_step,
            "episode_id": observed.episode_id,
            "sim_time_s": observed.sim_time_s,
            "right_m": observed.finger_positions_m[1],
        }
        assert evaluation.first_joint_limit_breach(observed)[0] == 8
        ctrl = self._data.ctrl.copy()
        targets = self._target_positions.copy()
        commands = self.command_records
        retries = {
            "step": self.step, "batch_step": lambda: self.step(2),
            "joint": lambda: self.apply_joint_targets(JointCommand([0.0] * 7)),
            "gripper": lambda: self.apply_gripper_command(GripperCommand(False)),
            "hold": self.hold_current_joints,
            "reset": lambda: self.reset(self._scenario),
            "native": self._advance_unobserved_physics_step,
            "control": self._apply_control,
        }
        for name, retry in retries.items():
            try:
                retry()
            except generation.RecoveryHardLimitStop as after:
                assert after is primary
                observation["retry_rejections"][name] = type(after).__name__
            else:
                raise AssertionError(f"mutation or step accepted after stop: {name}")
        assert np.array_equal(ctrl, self._data.ctrl)
        assert np.array_equal(targets, self._target_positions)
        assert commands == self.command_records
        observation["control_unchanged_across_retries"] = True
        raise

MuJoCoPhysicsBackend._advance_unobserved_physics_step = advance
MuJoCoPhysicsBackend._apply_control = apply_control
MuJoCoPhysicsBackend._notify_physics_observer = inspect_stop
MuJoCoSkillRobot.move_above = inject_and_move
MuJoCoCaptureSession.apply_scene = apply_scene

error = None
with ExitStack() as locks:
    held = [locks.enter_context(path.open("rb")) for path in (outer, original)]
    lock_ids = [(os.fstat(handle.fileno()).st_dev, os.fstat(handle.fileno()).st_ino) for handle in held]
    assert len(set(lock_ids)) == 2
    for handle in held:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    observation["shared_lock_identities"] = lock_ids
    context = mujoco.GLContext(8, 8)
    try:
        context.make_current()
        observation["renderer"] = GL.glGetString(GL.GL_RENDERER).decode()
        observation["gl_version"] = GL.glGetString(GL.GL_VERSION).decode()
        observation["egl_device_index"] = os.environ["MUJOCO_EGL_DEVICE_ID"]
        assert "llvmpipe" in observation["renderer"].lower()
    finally:
        context.free()
    observation["disk_free_before_bytes"] = shutil.disk_usage(output).free
    observation["before"] = timer()
    assert observation["before"]["remaining_s"] == 0
    try:
        with generation.renderer_exclusive(root / "renderer.lock") as lease:
            generation._run_physical(plan, output, wall_lease=lease)
    except Exception as raised:
        error = raised
    observation["after"] = timer()
    assert not generation._ACTIVE_WALL_ALARMS
    assert not generation._RECOVERY_WALL_OWNERS
    assert observation["after"]["remaining_s"] == 0
    assert observation["after"]["handler"] == observation["before"]["handler"]
    observation["disk_free_after_bytes"] = shutil.disk_usage(output).free

observation["exception"] = {"type": type(error).__name__, "message": str(error),
                            "notes": getattr(error, "__notes__", [])}
with (root / "audit" / f"{mode}-native.json").open("x") as evidence:
    json.dump(observation, evidence, indent=2, sort_keys=True)
    evidence.write("\n")
if error is not None:
    traceback.print_exception(error)
assert isinstance(error, generation.RecoveryHardLimitStop if mode == "fault" else FixtureCap)
sys.exit(3)
