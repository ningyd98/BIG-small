"""Separate rigid hand transport from the payload's motion in the moving grasp frame."""
from hashlib import sha256
import json
from pathlib import Path

import mujoco
import numpy as np


def read(f):
    return json.loads(f.read_bytes())


p=read(Path(__file__).with_name("plan.json"))
for f,h in p["inputs"].items():
    assert sha256(Path(f).read_bytes()).hexdigest()==h,f
root=Path(p["brake"])
old=Path(p["retained"])
receipt=read(root/"receipt.json")
assert receipt["poses"]==p["inputs"][str(root/"poses.npz")]
assert read(Path(p["result"]))["receipt"]==receipt
assert read(old/"receipt.json")["hold_sha256"]==p["inputs"][str(old/"hold.jsonl")]
assert read(Path(p["mechanical_summary"]))["cases"]["04"]["trigger"]==2040
commands=read(root/"commands.json")
assert len(commands)==343 and [c["command_seq"] for c in commands]==list(range(1,344))
drive,hold1,hold2,brake=commands[-4:]
assert [v["type"] for v in commands[-4:]]==["joint_target","hold_current_joints","hold_current_joints","emergency_stop"]
assert [v["physics_step"] for v in commands[-4:]]==[2035,2088,2088,2088]
assert drive["applied_target_positions_rad"]==read(old/"receipt.json")["retained_target"]
assert hold1["applied_target_positions_rad"]==hold2["applied_target_positions_rad"]
continued=[json.loads(line) for line in (old/"hold.jsonl").read_bytes().splitlines()][48:]
assert [r["physics_step"] for r in continued]==list(range(2088,2281))
assert hold1["applied_target_positions_rad"]==continued[0]["joint_positions_rad"]
model=mujoco.MjModel.from_xml_path(p["asset"])
with np.load(root/"poses.npz") as data:
    centers=data["centers"]
    orientations=data["rotations"]
assert centers.shape==(241,93,3)
obj,hand,left,right=[model.geom(name).id for name in ("object_geom","hand","left_finger_geom","right_finger_geom")]
O=centers[:,obj]
H=centers[:,hand]
R=orientations[:,hand]
np.testing.assert_array_equal(O[0],continued[0]["object_geom_position_m"])
np.testing.assert_array_equal(orientations[0,obj].flatten(),continued[0]["object_geom_rotation_row_major"])
local=R[0].T@(O[0]-H[0])
carried=H+R@local
transport=carried-O[0]
relative=O-carried
displacement=O-O[0]
np.testing.assert_allclose(displacement,transport+relative,rtol=0,atol=1e-15)
hand_frame=np.einsum("tji,tj->ti",R,O-H)
np.testing.assert_allclose(np.linalg.norm(relative,axis=1),np.linalg.norm(hand_frame-local,axis=1),atol=1e-14)
local_rotation=R.transpose(0,2,1)@orientations[:,obj]
angle=np.rad2deg(np.arccos(np.clip((np.trace(local_rotation[0].T@local_rotation,axis1=1,axis2=2)-1)/2,-1,1)))
finger=np.linalg.norm(centers[:,left]-centers[:,right],axis=1)
continued_z=np.array([r["object_geom_position_m"][2] for r in continued])
gap=O[:,2]-(np.abs(orientations[:,obj,2,:])@model.geom_size[obj])-continued[0]["table_top_m"]
np.testing.assert_allclose(gap[0],continued[0]["object_bottom_z_m"]-continued[0]["table_top_m"],atol=1e-12)
rows=[]
for t in (0,8,113,173,192,240):
    rows.append(dict(offset=t,object_dz_mm=1000*displacement[t,2],rigid_dz_mm=1000*transport[t,2],
                     relative_dz_mm=1000*relative[t,2],relative_norm_mm=1000*np.linalg.norm(relative[t]),
                     relative_angle_deg=angle[t],bottom_clearance_mm=1000*gap[t],
                     retained_dz_mm=float(1000*(continued_z[t]-continued_z[0])) if t<len(continued_z) else None))
report=dict(steps=len(O)-1,common_endpoints=len(continued),
            target_delta_rad=(np.array(hold1["applied_target_positions_rad"])-drive["applied_target_positions_rad"]).tolist(),
            max_relative_mm=1000*np.linalg.norm(relative,axis=1).max(),max_relative_angle_deg=angle.max(),
            max_abs_finger_span_change_mm=1000*np.abs(finger-finger[0]).max(),
            min_table_clearance_mm=1000*gap.min(),rows=rows)
print(json.dumps(report,indent=2))
