"""Bounded native test. Only this fixture can write the starting finger state."""
import inspect
import json
import sys
from pathlib import Path

import numpy as np

from cloud_edge_robot_arm.research import protocol_generation as generation
from cloud_edge_robot_arm.simulation.models import GripperCommand, JointCommand
from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend
from cloud_edge_robot_arm.simulation.mujoco.episode_evaluator import (
    CompletionCriteria, sample_physical_observation,
)
from cloud_edge_robot_arm.simulation.mujoco.skill_robot import MuJoCoSkillRobot

original, output, mode = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
output.mkdir()
plan = json.loads(original.read_bytes())
model = Path(plan["config"]["model_path"])
if model.is_absolute():
    model = Path("assets") / model.name if (Path("assets") / model.name).exists() else next(
        Path("assets").rglob(model.name)
    )
plan["config"].update(model_path=str(model), camera_width=80, camera_height=60)
plan["budgets"].update(wall_s=40, retained_bytes=64 * 1024**2)
plan["fault"]["parameters"]["duration_s"] = plan["config"]["physics_dt_s"] * 3
plan["settle_steps"] = 5
plan["row"]["assignment_id"] = f"local-development-stop-fixture-{mode}"
scene = plan["row"]["scene"]
scene.update(seed=98710, group_id="G4_dev_hard_limit_98710")
params = scene["scene_parameters"]
params["target"]["position"][0] = 0.47
params["target"]["position"][1] = -0.07

criteria = CompletionCriteria("object", "target_region")
result = {"mode": mode, "source": generation.__file__, "native_steps": []}
genuine_move = MuJoCoSkillRobot.move_above
genuine_advance = MuJoCoPhysicsBackend._advance_unobserved_physics_step
genuine_notify = MuJoCoPhysicsBackend._notify_physics_observer
backend_instance = None
checkpoint = None

class FixtureCap(RuntimeError):
    """Ceiling for the development probe, never a safety assertion."""

def inject_then_move(self, *args, **kwargs):
    global backend_instance, checkpoint
    backend_instance = self._backend
    backend = backend_instance
    checkpoint = backend.total_physics_steps
    assert checkpoint < 15
    if mode != "safe":
        joint = backend._model.joint("finger_right_joint")
        backend._data.qpos[joint.qposadr[0]] = 0.0399
        backend._data.qvel[joint.dofadr[0]] = 0.32
        backend._mujoco.mj_forward(backend._model, backend._data)
    snapshot = backend.current_physics_observation()
    assert not sample_physical_observation(snapshot, criteria).joint_limit_violation
    result["before_skill_step"] = checkpoint
    result["before_skill_right_m"] = snapshot.finger_positions_m[1]
    return generation._dispatch_teacher_action(
        plan, output, backend, 1, lambda: genuine_move(self, *args, **kwargs)
    )

def count_native(self):
    if self.total_physics_steps >= 25:
        raise FixtureCap("fixture native step ceiling")
    start = self.total_physics_steps
    genuine_advance(self)
    assert self.total_physics_steps == start + 1
    result["native_steps"].append(self.total_physics_steps)
    if checkpoint is not None:
        snap = self.current_physics_observation()
        if sample_physical_observation(snap, criteria).joint_limit_violation:
            result.setdefault("native_first_excess_step", self.total_physics_steps)
            result.setdefault("native_first_excess_right_m", snap.finger_positions_m[1])

def probe_after_real_observer(self, observer):
    try:
        return genuine_notify(self, observer)
    except Exception as primary:
        if type(primary).__name__ != "RecoveryHardLimitStop":
            raise
        frozen = (self._data.ctrl.copy(), self._target_positions.copy(), self.command_records,
                  self.total_physics_steps, len(self._pending_joint_targets))
        operations = {
            "step": lambda: self.step(),
            "batch_step": lambda: self.step(2),
            "joint": lambda: self.apply_joint_targets(JointCommand([0.0] * 7)),
            "gripper": lambda: self.apply_gripper_command(GripperCommand(False)),
            "hold": self.hold_current_joints,
            "reset": lambda: self.reset(self._scenario),
            "native": self._advance_unobserved_physics_step,
            "control": self._apply_control,
            "dispatch": lambda: generation._dispatch_teacher_action(
                plan, output, self, 2, lambda: self.step()
            ),
        }
        result["retry"] = {}
        for name, operation in operations.items():
            try:
                operation()
            except RuntimeError as secondary:
                result["retry"][name] = type(secondary).__name__
                assert secondary is primary, (name, str(secondary))
            else:
                raise AssertionError(f"unguarded retry: {name}")
        assert np.array_equal(self._data.ctrl, frozen[0])
        assert np.array_equal(self._target_positions, frozen[1])
        assert (self.command_records, self.total_physics_steps,
                len(self._pending_joint_targets)) == frozen[2:]
        raise

MuJoCoSkillRobot.move_above = inject_then_move
MuJoCoPhysicsBackend._advance_unobserved_physics_step = count_native
MuJoCoPhysicsBackend._notify_physics_observer = probe_after_real_observer

try:
    generation._collect_physical(plan, output)
except Exception as error:
    result["collection_exception"] = f"{type(error).__name__}: {error}"
terminal = output / "physical-terminal.json"
result["terminal"] = json.loads(terminal.read_bytes()) if terminal.exists() else None
journal = [json.loads(line) for line in (output / "raw-step-journal.jsonl").open()]
result["journal_last"] = [journal[-1]["kind"], journal[-1]["payload"]["physics_step"]]
commands = json.loads((output / "backend-commands.json").read_bytes())
first = result.get("native_first_excess_step")
result["accepted_from_stop"] = [
    [row["command_seq"], row["type"], row["physics_step"]]
    for row in commands if first and row["accepted"] and row["physics_step"] >= first
]
result["last_commands"] = commands[-3:]
dispatch = output / "teacher-dispatch-01-end.json"
result["dispatch"] = json.loads(dispatch.read_bytes()) if dispatch.exists() else None
(output / "test-readback.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result))
assert Path(inspect.getfile(MuJoCoPhysicsBackend)).is_relative_to(Path.cwd())
assert result["terminal"] is not None
if mode == "safe":
    assert result["native_steps"][-1] == 25
    assert "native_first_excess_step" not in result and "FixtureCap" in result["terminal"]["failure"]
else:
    assert first == checkpoint + 1, result
    assert result["native_steps"][-1] == first, "integrated after the first actual excess"
    assert result["accepted_from_stop"] == []
    assert result["journal_last"] == ["PHYSICS", first]
    assert "RecoveryHardLimitStop" in result["terminal"]["failure"]
    assert result["dispatch"]["state"] == "INTERRUPTED"
    assert result["dispatch"]["end_step"] == first
    assert (output / "teacher-dispatch-02-end.json").exists()
    assert len(result["retry"]) == 9
