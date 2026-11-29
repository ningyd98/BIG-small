"""Identify the mass representation at the actual registered encoder; no native run."""
from hashlib import sha256
import json
from pathlib import Path

import mujoco
import numpy as np


def read(f):
    return json.loads(f.read_bytes())


here=Path(__file__).resolve().parent
p=read(here/"plan.json")
for f,h in p["inputs"].items():
    assert sha256(Path(f).read_bytes()).hexdigest()==h,f
raw=Path(p["old_live"])
seal=read(raw/"seal.json")
def bound(name):
    key="g1-lift-grid-04/"+name
    assert sha256((raw/key).read_bytes()).hexdigest()==seal[key]
    return read(raw/key)
row,=[r for r in bound("rgbd-index.json")["rows"] if r["robot"]["physics_step"]==2040]
enc=row["robot"]
model=mujoco.MjModel.from_xml_path(p["xml"])
report={}
for stage in ("crb","forward_position"):
    d=mujoco.MjData(model)
    q=np.array(enc["camera_joint_positions_rad"])
    d.qpos[:7]=q
    d.qpos[7:9]=enc["camera_finger_positions_m"]
    if stage=="crb":
        mujoco.mj_kinematics(model,d)
        mujoco.mj_comPos(model,d)
        mujoco.mj_crb(model,d)
    else:
        mujoco.mj_fwdPosition(model,d)
    mass=np.zeros((model.nv,model.nv))
    mujoco.mj_fullM(model,mass,d.qM)
    native=np.zeros_like(mass)
    for i,unit in enumerate(np.eye(model.nv)):
        product=np.empty(model.nv)
        mujoco.mj_mulM(model,d,product,unit)
        native[:,i]=product
    arm=mass[:7,:7]
    report[stage]=dict(norm=float(np.linalg.norm(arm)),rank=int(np.linalg.matrix_rank(arm)),
                       min_eigen=float(np.linalg.eigvalsh(arm).min()),native_diff=float(abs(native-mass).max()))
    if stage=="forward_position":
        assert np.allclose(arm,arm.T) and report[stage]["min_eigen"]>0 and report[stage]["native_diff"]<1e-12
        from target import target_for
        from unittest.mock import patch
        gate,=[r for r in bound("actual-gates.json")["checks"] if r["step"]==2040]
        pose=gate["verdict"]["payload_observation"]["pose"]
        old=bound("native-commands.json")[339]
        assert old["command_seq"]==gate["command_seq"]==340 and gate["frame_id"]==enc["frame_id"]
        with patch.object(mujoco,"mj_crb",mujoco.mj_fwdPosition):
            report["corrected_target"]=target_for(p["xml"],pose,enc,old["applied_target_positions_rad"])
assert report["crb"]["rank"]<7
print(json.dumps(report,indent=2))
