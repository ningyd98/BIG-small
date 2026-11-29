"""Exercise both frozen lift entry points with the registered T5 height and timeout."""
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

from compare_motion import HERE, PLAN, digest, run_side


def probe(version):
    # Reuse the reviewed archive import hook and run its positive controls first.
    source = run_side(version)["project_imports"]
    import numpy as np
    from cloud_edge_robot_arm.simulation.mujoco import motion_controller as motion
    from cloud_edge_robot_arm.simulation.mujoco.skill_robot import MuJoCoSkillRobot

    def exercise(case):
        backend = motion.MuJoCoPhysicsBackend()
        events = []
        def log(kind, *args):
            events.append([backend.total_physics_steps, kind, *args])

        joint_ids = {"finger_left_joint": 7, "finger_right_joint": 8}
        backend._model = SimpleNamespace(site=lambda _: SimpleNamespace(id=0),
                                         joint=lambda name: SimpleNamespace(id=joint_ids[name]),
                                         jnt_qposadr=list(range(9)))
        backend._data = SimpleNamespace(time=0., qpos=np.zeros(9), qvel=np.zeros(9))
        backend._config = SimpleNamespace(physics_dt_s=PLAN["runtime_config"]["physics_dt_s"],
                                          control_dt_s=.02)
        backend._mujoco = SimpleNamespace(mj_step=lambda *_: log("logical_advance"))
        backend._apply_control = lambda: None
        backend._update_sensor_frame = lambda: log("cache")
        backend.hold_current_joints = lambda: log("hold")
        backend.apply_joint_targets = lambda cmd: log("target", cmd.positions)
        def contacts():
            step = backend.total_physics_steps
            lost = ((case == "transient" and step == 7) or
                    (case == "sustained" and step >= 7) or case == "missing_at_start")
            fingers = ["left"] if lost else ["left", "right"]
            return [SimpleNamespace(geom1=f"{side}_finger_geom", geom2="object_geom", illegal=False)
                    for side in fingers]
        backend._read_contacts = contacts
        backend._last_contacts = contacts()
        def tcp():
            lifted = backend.total_physics_steps >= 5 and case != "shortfall"
            return motion.Pose(x=.4, y=0., z=.20 if lifted else .10)
        backend.get_tcp_pose = tcp
        step = backend.step
        def step_with_log(steps):
            log("step", steps)
            return step(steps)
        backend.step = step_with_log
        robot = MuJoCoSkillRobot(backend)
        robot._holding_object_id = "object"
        robot._motion._inverse_kinematics = lambda *_: np.ones(7)
        robot._motion._pose_error = lambda *_: (float(backend.total_physics_steps < 5), 0.)
        result = robot.lift(height_m=.10, timeout_ms=8000)
        return {"success": result.success, "error_code": result.error_code,
                "details": result.details, "logical_steps": backend.total_physics_steps,
                "events": events}

    return {"project_imports": source, "cases": {case: exercise(case) for case in
            ["bilateral", "transient", "sustained", "shortfall", "missing_at_start"]}}


if __name__ == "__main__":
    if len(sys.argv) == 2:
        print(json.dumps(probe(sys.argv[1])))
    else:
        sides = {v: json.loads(subprocess.check_output([sys.executable, "-B", __file__, v], text=True))
                 for v in ("v2", "v3")}
        old, new = [side["cases"] for side in sides.values()]
        assert old["bilateral"]["success"] and new["bilateral"]["success"]
        for ver, row, count in [("v2", old, 24), ("v3", new, 120)]:
            assert row["bilateral"]["logical_steps"] == 125
            assert sum(e[1] == "cache" and e[0] > 5 for e in row["bilateral"]["events"]) == count
            assert row["missing_at_start"]["error_code"] == "NO_GRASP_CONTACT"
            assert row["missing_at_start"]["events"] == []
            assert row["shortfall"]["error_code"] == "LIFT_SHORTFALL"
            assert row["sustained"]["error_code"] == "GRASP_LOST"
        assert old["sustained"]["logical_steps"] == 10 and new["sustained"]["logical_steps"] == 7
        assert old["transient"]["success"] and new["transient"]["error_code"] == "GRASP_LOST"
        assert new["transient"]["details"]["held_steps"] == 2
        assert new["transient"]["events"][-1] == [7, "hold"]
        for field in ["output", "allocation"]:
            assert not Path(PLAN["future_development_only"][field]).exists()
        print(json.dumps({"decision":"BLOCKED_FOR_ACTUAL", "sides":sides,
                          "input_sha256":{f:digest(HERE/f) for f in
                                          ["plan.json","compare_motion.py","camera_fixture.py","compare_lift.py"]}},
                         ensure_ascii=False, separators=(",", ":")))
