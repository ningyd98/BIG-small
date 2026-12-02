"""The offline teacher optimization is selected only for the verified runtime."""

from contextlib import nullcontext
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from cloud_edge_robot_arm.research.protocol_generation import _offline_teacher_capture_scope
from cloud_edge_robot_arm.simulation.models import SensorFrame
from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend
from cloud_edge_robot_arm.simulation.mujoco.camera import MuJoCoRGBDCamera
from cloud_edge_robot_arm.simulation.mujoco.skill_robot import MuJoCoSkillRobot


@pytest.fixture
def registered_call():
    backend = object.__new__(MuJoCoPhysicsBackend)
    robot = MuJoCoSkillRobot(backend)
    backend._camera = object.__new__(MuJoCoRGBDCamera)
    backend._episode_id = "offline-episode"
    backend._sensor_frame = SensorFrame(
        frame_id="current",
        sim_time_s=1.5,
        width=1,
        height=1,
        rgb=b"rgb",
        depth=(1.0,),
        captured_at=datetime(2026, 12, 2, tzinfo=UTC),
        episode_id=backend._episode_id,
    )
    backend.get_sim_time = Mock(return_value=1.5)
    backend._execution_guard_used = False
    backend._sensor_capture_on_demand = False
    backend._sensor_noise_std_m = 0.0
    backend._operation_observer = None
    backend._step_capture_active = False
    backend._step_observer = None
    backend._actuator_observer = object()
    active = nullcontext("offline scoped")
    backend.sensor_capture_on_demand = Mock(return_value=active)
    return backend, robot, SimpleNamespace(scene_parameters={"depth_noise_m": 0.0}), active


def test_verified_development_path_uses_existing_capture_scope(registered_call):
    backend, robot, scene, active = registered_call
    assert _offline_teacher_capture_scope(backend, robot, scene, active_wall_owner=True) is active
    backend.sensor_capture_on_demand.assert_called_once_with()


@pytest.mark.parametrize(
    ("target", "attribute", "value"),
    [
        ("backend", "_sensor_noise_std_m", 0.01),
        ("backend", "_execution_guard_used", True),
        ("backend", "_sensor_capture_on_demand", True),
        ("backend", "_step_capture_active", True),
        ("backend", "_operation_observer", object()),
        ("backend", "_step_observer", object()),
        ("backend", "_actuator_observer", None),
        ("backend", "_training_slot_meter", object()),
        ("backend", "_camera", None),
        ("backend", "_sensor_frame", None),
        ("backend", "_episode_id", "foreign-episode"),
        ("backend", "get_sim_time", Mock(return_value=2.0)),
        ("robot", "_visual_servo_session", object()),
        ("robot", "_training_approach_context", object()),
        ("camera", "_training_slot_meter", object()),
        ("scene", "scene_parameters", {"depth_noise_m": 0.01}),
    ],
)
def test_unverified_call_keeps_default_rendering(registered_call, target, attribute, value):
    backend, robot, scene, _ = registered_call
    objects = {"backend": backend, "robot": robot, "camera": backend._camera, "scene": scene}
    setattr(objects[target], attribute, value)
    with _offline_teacher_capture_scope(backend, robot, scene, active_wall_owner=True) as result:
        assert result is None
    backend.sensor_capture_on_demand.assert_not_called()


def test_without_wall_owner_keeps_default_rendering(registered_call):
    backend, robot, scene, _ = registered_call
    with _offline_teacher_capture_scope(backend, robot, scene, active_wall_owner=False) as result:
        assert result is None
    backend.sensor_capture_on_demand.assert_not_called()
