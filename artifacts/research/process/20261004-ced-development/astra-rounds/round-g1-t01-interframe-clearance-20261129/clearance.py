"""Minimum motion from optical pose needed for an extra contact at an encoder step."""
import contextlib
import hashlib
import io
import itertools
import json
import math
from pathlib import Path
import runpy

import mujoco
import numpy as np

here=Path(__file__).parent
plan=json.loads((here/"plan.json").read_bytes())
for path,digest in plan["inputs"].items():
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==digest
prev=here.parent/"round-g1-t01-online-dwell-inputs-20261129"
with contextlib.redirect_stdout(io.StringIO()) as output:
    prior=runpy.run_path(str(prev/"read_inputs.py"))
assert json.loads(output.getvalue())==json.loads((prev/"result.public.json").read_bytes())
m=prior["model"]
d=mujoco.MjData(m)
body=m.geom("object_geom").bodyid[0]
attached=[i for i in range(m.ngeom) if m.geom_bodyid[i]==body and (m.geom_contype[i] or m.geom_conaffinity[i])]
fingers={m.geom(x+"_finger_geom").id for x in ("left","right")}
def collidable(i,j):
    return (m.geom_contype[i]&m.geom_conaffinity[j]) or (m.geom_contype[j]&m.geom_conaffinity[i])
pairs=[(i,j) for i in attached for j in range(m.ngeom) if m.geom_bodyid[j]!=body and collidable(i,j)
       and not (i==m.geom("object_geom").id and j in fingers)]
assert m.npair==0 and len(attached)==7 and len(pairs)==19
assert all(m.geom_type[i]==mujoco.mjtGeom.mjGEOM_BOX for pair in pairs for i in pair)
assert all(m.geom_margin[i]==0 for pair in pairs for i in pair)
signs=np.array(list(itertools.product((-1,1),repeat=3)))
radius={i:max(np.linalg.norm(m.geom_pos[i]+signs*m.geom_size[i],axis=1)) for i in attached}
assert all(np.array_equal(m.geom_quat[i],[1,0,0,0]) for i in attached)

def projection_gap(a,b,ra,rb,ea,eb):
    axes=np.vstack((ra.T,rb.T,np.cross(ra.T[:,None,:],rb.T[None,:,:]).reshape(-1,3)))
    sizes=np.linalg.norm(axes,axis=1)
    axes=axes[sizes>1e-9]/sizes[sizes>1e-9,None]
    return float(np.max(abs(axes@(a-b))-abs(axes@ra)@ea-abs(axes@rb)@eb))

def witness(q,pose):
    d.qpos[:9]=q
    d.qpos[9:12]=pose["center_m"]
    mujoco.mju_mat2Quat(d.qpos[12:16],np.asarray(pose["rotation"]).ravel())
    mujoco.mj_kinematics(m,d)
    lower=[]
    for i,j in pairs:
        gap=projection_gap(d.geom_xpos[i],d.geom_xpos[j],d.geom_xmat[i].reshape(3,3),
                           d.geom_xmat[j].reshape(3,3),m.geom_size[i],m.geom_size[j])
        error=pose["center_error_m"]+2*radius[i]*math.sin(pose["rotation_error_rad"]/2)
        lower.append((gap-error-1e-9,m.geom(i).name,m.geom(j).name))
    return min(lower)

shots=prior["shots"]
start,end=prior["start"],prior["end"]
trace=json.loads((Path(plan["case"])/"lift-qualification-trace.json").read_bytes())
coords={s["physics_step"]:s["integration"][1:10] for s in trace["before_integrations"] if start<=s["physics_step"]<end}
coords[end]=shots[-1]["robot"]["joint_positions_rad"]+shots[-1]["robot"]["finger_positions_m"]
assert sorted(coords)==list(range(start,end+1))
for s in shots:
    assert coords[s["physics_step"]]==s["robot"]["joint_positions_rad"]+s["robot"]["finger_positions_m"]
records=[]
for step,q in coords.items():
    shot=min(shots,key=lambda s:abs(step-s["physics_step"]))
    anchor=shot["physics_step"]
    gap,part,other=witness(q,shot["evidence"]["pose"])
    delta=abs(step-anchor)
    records.append(dict(step=step,exposure=anchor,delta_steps=delta,gap_m=gap,part=part,other=other,
                        point_speed_required_m_s=gap*240/delta if delta else None))
low=prior["entry"]
gap,part,other=witness(low["robot"]["joint_positions_rad"]+low["robot"]["finger_positions_m"],low["evidence"]["pose"])
assert gap<=0 and other=="table"
seen=[r for r in records if not r["delta_steps"]]
unseen=[r for r in records if r["delta_steps"]]
print(json.dumps(dict(forbidden_pairs=len(pairs),parts=[m.geom(i).name for i in attached],exposures=len(seen),
    unobserved_states=len(unseen),minimum_observed=min(seen,key=lambda r:r["gap_m"]),
    minimum_unobserved_reference_gap=min(unseen,key=lambda r:r["gap_m"]),
    minimum_required_point_speed=min(unseen,key=lambda r:r["point_speed_required_m_s"]),
    low_control=dict(gap_m=gap,part=part,other=other),online_permission=False),indent=2))
