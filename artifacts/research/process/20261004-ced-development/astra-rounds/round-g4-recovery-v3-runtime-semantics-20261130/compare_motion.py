"""Compare the frozen controller and public backend step against CPU fixtures."""
import hashlib
import importlib.abc
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
PLAN = json.loads((HERE / "plan.json").read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_side(version):
    archive = Path(PLAN[version + "_protocol"]) / "source-archive"
    for name, row in PLAN["runtime_delta"].items():
        expected = row[version + "_sha256"]
        path = archive / name
        if (digest(path) if path.exists() else None) != expected:
            raise ValueError(f"archive mismatch: {name}")

    class FrozenModules(importlib.abc.MetaPathFinder):
        def find_spec(self, fullname, path=None, target=None):
            if fullname == "mujoco" or fullname.startswith(("mujoco.", "OpenGL")):
                raise RuntimeError(f"native import in CPU fixture: {fullname}")
            if fullname.startswith("cloud_edge_robot_arm"):
                source = archive / "src" / (fullname.replace(".", "/") + ".py")
                if source.is_file():
                    return importlib.util.spec_from_file_location(fullname, source)
            return None

    sys.meta_path.insert(0, FrozenModules())
    import numpy as np
    from cloud_edge_robot_arm.simulation.mujoco import motion_controller as motion
    from cloud_edge_robot_arm.simulation.mujoco.skill_robot import MuJoCoSkillRobot

    def exercise(case):
        events = []
        backend = motion.MuJoCoPhysicsBackend()
        def record(kind, *values):
            events.append([backend.total_physics_steps, kind, *values])

        backend._model = SimpleNamespace(site=lambda name: SimpleNamespace(id=0))
        backend._data = SimpleNamespace(time=0., qpos=np.zeros(7), qvel=np.zeros(7))
        backend._config = SimpleNamespace(physics_dt_s=0.0041666667, control_dt_s=0.02)
        backend._mujoco = SimpleNamespace(mj_step=lambda model, data: record("logical_advance"))
        backend._apply_control = lambda: record("apply")
        backend._read_contacts = lambda: []
        backend._update_sensor_frame = lambda: record("sensor_cache_request")
        backend.apply_joint_targets = lambda command: record("target", command.positions)
        backend.hold_current_joints = lambda: record("hold", backend._data.qpos.tolist())
        step = backend.step
        def record_step(steps):
            record("step", steps)
            return step(steps)
        backend.step = record_step
        controller = motion.MuJoCoMotionController(backend)
        success_at = {"already_there": 0, "two_chunks": 10, "timeout": 100}.get(case, 5)
        controller._pose_error = lambda *_: (float(backend.total_physics_steps < success_at), 0.)
        controller._inverse_kinematics = lambda *_: None if case == "unreachable" else np.ones(7)
        pose = motion.Pose(x=0.4, y=0., z=0.1)
        target = motion.MotionTarget(pose, (1., 0., 0., 0.))
        kwargs = {}
        if version == "v3" and case != "unprotected_control":
            backend.get_tcp_pose = lambda: pose
            robot = MuJoCoSkillRobot(backend)
            robot._holding_object_id = "target"
            def state():
                lost = case == "transient_loss" and backend.total_physics_steps == 2
                return SimpleNamespace(holding_object_id=None if lost else "target")
            robot.get_state = state
            kwargs["state_guard"] = robot._motion_guard("LIFT", pose)
        try:
            status = controller.move_tcp(target, 0.05, **kwargs).status
        except Exception as error:
            if getattr(error, "code", "") != "GRASP_LOST":
                raise
            status = error.code
        return {"events": events, "status": status, "logical_steps": backend.total_physics_steps}

    cases = ["unprotected_control", "already_there", "one_chunk", "two_chunks",
             "unreachable", "timeout", "transient_loss"]
    results = {case: exercise(case) for case in cases}
    from camera_fixture import compare_camera
    camera_result = compare_camera(version)
    origins = {}
    for name, module in sorted(sys.modules.items()):
        if name.startswith("cloud_edge_robot_arm") and getattr(module, "__file__", None):
            path = Path(module.__file__).resolve()
            origins[name] = {"path": str(path), "sha256": digest(path)}
    for suffix in ["backend", "skill_robot", "motion_controller"]:
        assert Path(origins["cloud_edge_robot_arm.simulation.mujoco." + suffix]["path"]).is_relative_to(archive)
    return {"results": results, "project_imports": origins, "camera_fixture": camera_result}


if __name__ == "__main__":
    if len(sys.argv) == 2:
        print(json.dumps(run_side(sys.argv[1])))
    else:
        sides = {side: json.loads(subprocess.check_output(
            [sys.executable, "-B", __file__, side], text=True)) for side in ("v2", "v3")}
        old, new = [sides[side]["results"] for side in ("v2", "v3")]
        assert old["unprotected_control"] == new["unprotected_control"]
        for kind, expected in [("step", (1, 5)), ("sensor_cache_request", (1, 5)), ("hold", (1, 2))]:
            actual = tuple(sum(event[1] == kind for event in side["one_chunk"]["events"]) for side in (old, new))
            assert actual == expected
        assert new["transient_loss"]["status"] == "GRASP_LOST"
        assert new["transient_loss"]["logical_steps"] == 2
        assert old["transient_loss"]["status"] == "SUCCEEDED"
        assert sides["v2"]["camera_fixture"] == sides["v3"]["camera_fixture"]
        allocation = PLAN["future_development_only"]
        for field in ("allocation", "output"):
            assert not Path(allocation[field]).exists()
        print(json.dumps({"decision": "BLOCKED_FOR_ACTUAL", "driver_sha256": digest(Path(__file__)),
                          "camera_fixture_sha256": digest(HERE / "camera_fixture.py"),
                          "plan_sha256": digest(HERE / "plan.json"), "sides": sides},
                         ensure_ascii=False, indent=2))
