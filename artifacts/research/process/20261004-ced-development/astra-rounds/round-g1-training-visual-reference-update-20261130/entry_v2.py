"""Explicit development entry for a registered training APPROACH on an owned backend."""
import hashlib
import importlib.util
import json
import time
from pathlib import Path

import numpy as np
from training_trace import TrainingTrace
from causal_reference import correct_suffix, verified_sample
from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend

from cloud_edge_robot_arm.contracts import Pose
from cloud_edge_robot_arm.simulation.mujoco.skill_robot import MuJoCoSkillRobot
from cloud_edge_robot_arm.simulation.mujoco.visual_servo import (
    MuJoCoVisualServoController, VisualServoConfig, VisualServoSession,
)

HERE = Path(__file__).resolve().parent
GENERATOR = HERE.parent / "round-g1-bounded-training-handoff-20261130" / "trajectory.py"
INPUTS = json.loads((HERE / "plan.json").read_text())["inputs"]
REGISTRATIONS = {
    "fit-a": (90101, (0.447, 0.0, 0.045000000000000005)),
    "fit-b": (90102, (0.4435, 0.005, 0.047)),
}


def bound_source(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class TrainingReference:
    settle_s = 0.1
    max_compensation_rad = 0.0

    def __init__(self, backend, nodes, duration, episode_id, trace):
        self.backend = backend
        self.trace = trace
        self.nodes = nodes
        self.duration_s = duration
        self.episode_id = episode_id
        self.last_tick = backend.total_physics_steps
        self.last_time = backend.get_sim_time()

    def joint_target(self, elapsed, control_steps):
        if (self.backend._episode_id != self.episode_id
                or self.backend.total_physics_steps != self.start_step + elapsed
                or abs(self.backend.get_sim_time()-self.start_time-elapsed/240)>1e-9
                or time.monotonic()-self.session.started_at_monotonic >= 10):
            raise ValueError("training dispatch clock or deadline expired")
        if control_steps != 5 or elapsed % 5:
            raise ValueError("training command grid changed")
        return self.nodes[min(elapsed // 5, len(self.nodes) - 1)]

    def observe_step(self):
        backend = self.backend
        now = backend.get_sim_time()
        if (backend._episode_id != self.episode_id or
                backend.total_physics_steps != self.last_tick + 1 or
                not np.isclose(now - self.last_time, 1 / 240, atol=1e-10, rtol=0)):
            raise ValueError("training observation clock changed")
        if not np.isfinite(np.r_[backend._data.qpos[:7], backend._data.qvel[:7]]).all():
            raise ValueError("nonfinite observed joint state")
        self.trace.capture(backend)
        self.last_tick += 1
        self.last_time = now


class TrainingController(MuJoCoVisualServoController):
    def __init__(self, backend, reference):
        super().__init__(backend)
        self.reference = reference

    def _check_reference_endpoint(self, reference, position, initial):
        # Standard jump, envelope and orientation checks run before correction.
        return None

    def _update_approach_reference(self, reference, position, elapsed, command, velocity):
        if not np.array_equal(position, reference.endpoint):
            correct_suffix(reference, position, elapsed, command, velocity)

    def _approach_reference(self):
        return self.reference


class _TrainingRobot(MuJoCoSkillRobot):
    def _servo_controller(self, action_type):
        if action_type != "APPROACH":
            raise ValueError("training reference is valid only for APPROACH")
        return TrainingController(self._backend, self.reference)


def run_registered_approach(backend, *, role, case, episode_id, session, trace: TrainingTrace, read_exposure):
    if isinstance(backend, MuJoCoPhysicsBackend):
        raise ValueError("training owner not registered for physical dispatch")
    trace.bind(backend, role, case, episode_id)
    try:
        result = _registered(backend, role, case, episode_id, session, trace, read_exposure)
        trace.terminal.update(success=result.success, reason=result.error_code, details=result.details)
        return result
    except BaseException as error:
        trace.terminal.update(success=False, reason=f"{type(error).__name__}:{error}")
        raise
    finally:
        trace.finish(backend, session)


def _registered(backend, role, case, episode_id, session, trace, read_exposure):
    """Caller owns installed execution guard, vision sampler and current HOLD."""
    if role != "train" or case not in REGISTRATIONS:
        raise ValueError("unregistered training allocation")
    seed, endpoint = REGISTRATIONS[case]
    if (not episode_id or backend._episode_id != episode_id or backend._scenario.seed != seed
            or not callable(backend._execution_guard)):
        raise ValueError("training episode, seed or execution guard missing")
    cfg = backend._config
    asset_sha = next(v for k, v in INPUTS.items() if k.endswith(".xml"))
    if (bound_source(Path(cfg.model_path)) != asset_sha or backend._model_parameters
            or backend._mjspec_xml_sha256 or cfg.physics_dt_s != 1 / 240
            or round(cfg.control_dt_s / cfg.physics_dt_s) != 5):
        raise ValueError("training model or dispatch clock mismatch")
    if (not isinstance(session, VisualServoSession) or session.config != VisualServoConfig()
            or session.started or session.vertical_clearance is not None or not callable(session.sample)):
        raise ValueError("original fresh visual session required")
    rows = backend.command_records
    last = rows[-1] if rows else {}
    q0 = np.array(backend._data.qpos[:7])
    if (last.get("type") != "hold_current_joints" or last.get("accepted") is not True
            or last.get("episode_id") != episode_id or last.get("physics_step") != backend.total_physics_steps
            or last.get("sim_time_s") != backend.get_sim_time()
            or not np.array_equal(last.get("applied_target_positions_rad"), q0)
            or not np.isfinite(np.r_[q0, backend._data.qvel[:7]]).all()):
        raise ValueError("current measured HOLD required")
    if bound_source(GENERATOR) != next(v for k, v in INPUTS.items() if k.endswith("trajectory.py")):
        raise ValueError("training generator digest mismatch")
    spec = importlib.util.spec_from_file_location("bounded_training_reference", GENERATOR)
    generator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(generator)
    spline, nodes, _, duration = generator.nominal(backend._model, q0, np.array(endpoint))
    limits = generator.bounds(spline)
    bounds = backend._model.jnt_range[:7]
    if (not np.isfinite(limits).all() or np.any(limits[:, 0, 0] < bounds[:, 0] + .001)
            or np.any(limits[:, 0, 1] > bounds[:, 1] - .001)
            or abs(limits[:, 1]).max() > .5 or abs(limits[:, 2]).max() > .5 / .3):
        raise ValueError("reference exceeds registered joint bounds")
    if (backend.total_physics_steps != last["physics_step"] or backend._episode_id != episode_id
            or backend.command_records[-1] != last or backend.get_sim_time() != last["sim_time_s"]):
        raise ValueError("training handoff changed during preparation")
    robot = _TrainingRobot(backend)
    robot.reference = TrainingReference(backend, nodes, duration, episode_id, trace)
    robot.reference.endpoint = np.array(endpoint)
    robot.reference.session = session
    robot.reference.start_step = backend.total_physics_steps
    robot.reference.start_time = backend.get_sim_time()
    trace.start_sampling(backend)
    sample = session.sample
    session.sample = trace.sample_wrapper(backend, verified_sample(backend, sample, read_exposure, episode_id, trace))
    try:
        with robot.visual_servo(session):
            return robot.approach("object", resolved_target=Pose(**dict(zip("xyz", endpoint))),
                              tcp_velocity=.15, acceleration=.5, timeout_ms=10000)
    finally:
        session.sample = sample
