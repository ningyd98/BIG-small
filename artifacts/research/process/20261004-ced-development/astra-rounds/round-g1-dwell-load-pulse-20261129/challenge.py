"""Replay one closed hold and challenge it with single-step external wrenches."""
import hashlib
import inspect
import json
from pathlib import Path

import mujoco as mj
import numpy as np
from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend


def read(path, digest=None):
    data=path.read_bytes()
    if digest and hashlib.sha256(data).hexdigest()!=digest:
        raise ValueError(str(path))
    return json.loads(data)


here=Path(__file__).resolve().parent
plan=read(here/"plan.json")
for f,h in plan["inputs"].items():
    assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h
case=Path(plan["case"])
source=Path(plan["runtime"]).resolve()
assert Path(inspect.getfile(MuJoCoPhysicsBackend)).resolve()==source/"src/cloud_edge_robot_arm/simulation/mujoco/backend.py"
receipt=read(case/"instance/receipt.json")
seal=read(case/"instance/acquisition-seal.json",receipt["capture_sha256"])
truth=read(case/"instance/offline-truth.json",seal["truth_sha256"])
assert truth["episode"]==receipt["physical_reset"]["episode_id"]
trace=read(case/"lift-qualification-trace.json")
archive={r["physics_step"]:r for r in trace["before_integrations"]}
pad=read(Path(plan["fit"]))["fits"]["all"]["relative_max"]
assert read(case/"instance/solver-reset.json")=={"noslip_iterations":5}
model=mj.MjModel.from_xml_path(str(Path(plan["asset"]).resolve()))
model.geom("object_geom").friction[0]=trace["native_scenario_friction_coefficient"]
from fractions import Fraction
model.opt.timestep=float(Fraction(read(case/"allocation.json",receipt["allocation_sha256"])["case"]["physics_dt_s"]))
model.opt.noslip_iterations=5
assert model.body("object").mass[0]==trace["native_scenario_mass_kg"] and model.opt.timestep==1/240
obj=model.body("object").id
site=model.site("tcp").id
pairs={frozenset((model.geom(s+"_finger_geom").id,model.geom("object_geom").id)) for s in ("left","right")}
jp=np.zeros((3,model.nv))
jr=np.zeros_like(jp)
first,last=3064,3184
assert all(archive[k]["arm_target"]==archive[first]["arm_target"] and not archive[k]["pending"]
           and not archive[k]["gripper_open"] for k in range(first,last))


def branch(name,wrench):
    d=mj.MjData(model)
    fk=mj.MjData(model)
    mj.mj_setState(model,d,np.array(archive[first]["integration"]),trace["state_signature"])
    backend=MuJoCoPhysicsBackend()
    backend._model,backend._data=model,d
    backend._target_positions=np.array(archive[first]["arm_target"])
    report=[]
    for k in range(first,last+1):
        assert abs(d.time-k/240)<1e-9
        if name=="control":
            if k<last:
                before=archive[k]["integration"]
                np.testing.assert_array_equal(d.qpos,before[1:17])
                np.testing.assert_array_equal(d.qvel,before[17:32])
            else:
                end=truth["samples"][k]
                np.testing.assert_array_equal(d.qpos[:9],end["joint_positions_rad"]+end["finger_positions_m"])
                np.testing.assert_array_equal(d.qpos[9:12],end["object_position_m"])
                np.testing.assert_array_equal(d.qvel,end["joint_velocities_rad_s"]+end["finger_velocities_m_s"]+
                                             end["object_linear_velocity_m_s"]+end["object_angular_velocity_rad_s"])
        fk.qpos[:]=d.qpos
        mj.mj_kinematics(model,fk)
        mj.mj_comPos(model,fk)
        mj.mj_collision(model,fk)
        mj.mj_jacSite(model,fk,jp,jr,site)
        omega=float(np.linalg.norm(jr[:,:7]@d.qvel[:7]))
        arm=[float(np.linalg.norm(jp[:,:7]@d.qvel[:7]))+.1*omega+pad[0],omega+pad[1]]
        actual=[float(np.linalg.norm(d.qvel[9:12])),float(np.linalg.norm(d.qvel[12:15]))]
        g=fk.geom("object_geom")
        bottom=float(g.xpos[2]-np.abs(g.xmat.reshape(3,3)[2])@model.geom("object_geom").size)
        table=float(fk.geom("table").xpos[2]+model.geom("table").size[2])
        contacts={frozenset((c.geom1,c.geom2)) for c in fk.contact}
        report.append(dict(step=k,arm=arm,actual=actual,bilateral_only=contacts==pairs,
                           clearance=bottom-table,lever=float(np.linalg.norm(g.xpos-fk.site_xpos[site]))))
        if k==last:
            break
        if k!=first:
            backend._total_physics_steps=k
            backend._apply_control()
        if name=="control":
            np.testing.assert_array_equal(d.ctrl,archive[k]["ctrl"])
        assert not np.any(d.xfrc_applied)
        if k==3124:
            d.xfrc_applied[obj]=wrench
        mj.mj_step(model,d)
        d.xfrc_applied[obj]=0
    return report


if __name__=="__main__":
    assert next(iter(plan["conditions"]))=="control"
    result={}
    for name,wrench in plan["conditions"].items():
        result[name]=branch(name,wrench)
    print(json.dumps(result,separators=(",",":"),allow_nan=False))
