"""Validate and reduce the matched trajectories and instantaneous load pair."""
from hashlib import sha256
import json
from pathlib import Path

import mujoco
import numpy as np


def read(f):
    return json.loads(f.read_bytes())


def sha(f):
    return sha256(f.read_bytes()).hexdigest()


here=Path(__file__).resolve().parent
p=read(here/"plan.json")
for f,h in p["inputs"].items():
    assert sha(Path(f))==h
out,prior=Path(p["output"]),Path(p["reference_output"])
assert read(out/"attempt.json")==dict(plan_sha256=sha(here/"plan.json"),driver_sha256=sha(here/"recover.py"))
assert read(out/"receipt.json")==dict(checked=75,steps=2328,commands=343,poses=sha(out/"poses.npz"))
with np.load(out/"poses.npz") as new,np.load(prior/"poses.npz") as old:
    for k in ("centers","rotations"):
        assert len(old[k])==241 and np.array_equal(new[k],old[k])
for a,b in zip(read(out/"commands.json"),read(prior/"commands.json"),strict=True):
    assert {k:v for k,v in a.items() if k!="episode_id"}=={k:v for k,v in b.items() if k!="episode_id"}
pair=read(out/"paired.json")
a,b=pair["retained"],pair["brake"]
for field in ("bias","passive","hand_jacobian_z","fingers"):
    assert a[field]==b[field]
accel=float(np.dot(b["hand_jacobian_z"],np.subtract(b["qacc"],a["qacc"])))
loads=read(out/"loads.json")
assert [s["tick"] for s in loads]==list(range(2088,2329))
assert all(s["fingers"]==b["fingers"] and s["command_target"]==loads[0]["q"] for s in loads)
model=mujoco.MjModel.from_xml_path(p["asset"])
def at_bound(values,ranges):
    return np.any((values<=ranges[:,0]) | (values>=ranges[:,1]),axis=0).tolist()
samples=[dict(offset=i,q2_speed_rad_s=s["v"][1],q2_tracking_error_rad=s["command_target"][1]-s["q"][1],
              q2_actuator_Nm=s["torque"][1],q2_bias_Nm=s["bias"][1],q2_constraint_Nm=s["constraint"][1],
              q2_passive_Nm=s["passive"][1]) for i,s in enumerate(loads) if i in (0,8,113,173,240)]
print(json.dumps(dict(input_seal={f.name:sha(f) for f in sorted(out.iterdir()) if f.is_file()},
         paired=pair,brake_minus_retained_hand_point_z_acceleration_m_s2=accel,
         brake_minus_retained_torque_Nm=np.subtract(b["torque"],a["torque"]).tolist(),
         any_arm_control_at_bound=at_bound(np.array([s["ctrl"] for s in loads]),model.actuator_ctrlrange[:7]),
         actuator_force_limited=model.actuator_forcelimited[:7].tolist(),q2_samples=samples,
         boundary_contact_sets={str(i):loads[i]["contacts"] for i in (0,113,173,240)}),indent=2))
