"""Calibrate wrist-relative velocity on t02 and evaluate untouched t01 traces."""
import hashlib
import json
from pathlib import Path

import mujoco
import numpy as np

def read(path):
    return json.loads(path.read_bytes())

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

plan=read(Path(__file__).with_name("plan.json"))
for path,h in plan["inputs"].items():
    assert sha(Path(path)) == h
m=mujoco.MjModel.from_xml_path(str(Path(plan["asset"]).resolve()))
d=mujoco.MjData(m)
tcp=m.site("tcp").id
obj=m.joint("object_free")
assert (m.nq,m.nv,int(obj.qposadr[0]),int(obj.dofadr[0]))==(16,15,9,9)
assert [int(m.joint("joint"+str(i+1)).dofadr[0]) for i in range(7)]==list(range(7))
jp=np.zeros((3,m.nv)); jr=np.zeros_like(jp)
norm=np.linalg.norm
def measure(q, dq, center, rot, v, omega_local, archived_tcp):
    d.qpos[:7]=q
    mujoco.mj_kinematics(m,d)
    mujoco.mj_comPos(m,d)
    mujoco.mj_jacSite(m,d,jp,jr,tcp)
    tcp_v=jp[:,:7]@dq
    tcp_w=jr[:,:7]@dq
    offset=center-d.site_xpos[tcp]
    return [norm(tcp_v)+0.1*norm(tcp_w),norm(tcp_w),norm(v),norm(omega_local),
            norm(v-tcp_v-np.cross(tcp_w,offset)),norm(rot@omega_local-tcp_w),
            norm(offset),norm(archived_tcp-d.site_xpos[tcp])]

def archives(case):
    p=Path(plan["archive"])/case
    receipt=read(p/"receipt.json")
    traces=[]
    for stage in receipt["stages"]:
        for s in stage["stops"]:
            path=p/f"{stage['mode']}-{s['step']}.npz"
            assert sha(path)==s["sha256"]
            with np.load(path,allow_pickle=False) as f:
                q,v,t=f["q"],f["qvel"],f["tcp"]
            assert len(q)==len(v)==len(t)==241
            rows=[]
            for a,b,c in zip(q,v,t):
                rot=np.zeros(9)
                mujoco.mju_quat2Mat(rot,a[12:16])
                rows.append(measure(a[:7],b[:7],a[9:12],rot.reshape(3,3),b[9:12],b[12:15],c))
            traces.append(np.array(rows))
    assert len(traces)==27
    return np.vstack(traces)

train=archives("t02")
brakes=archives("t01")
b=Path(plan["case"])
receipt=read(b/"instance/receipt.json")
assert sha(b/"instance/acquisition-seal.json")==receipt["capture_sha256"]
assert sha(b/"instance/offline-truth.json")==read(b/"instance/acquisition-seal.json")["truth_sha256"]
truth=read(b/"instance/offline-truth.json")["samples"]
live=[]
for step,s in enumerate(truth[1504:3185],1504):
    assert step==s["physics_step"] and s["episode_id"]==receipt["physical_reset"]["episode_id"]
    live.append(measure(np.array(s["joint_positions_rad"]),np.array(s["joint_velocities_rad_s"]),
        np.array(s["object_position_m"]),np.array(s["object_geom_rotation_row_major"]).reshape(3,3),
        np.array(s["object_linear_velocity_m_s"]),np.array(s["object_angular_velocity_rad_s"]),np.array(s["tcp_position_m"])))
live=np.array(live)
def domain(data,slow):
    valid=data[:,6]<=0.1
    if slow:
        valid &= (data[:,0]<=0.005)&(data[:,1]<=0.125)
    return valid
def check(data,pads,slow):
    mask=domain(data,slow)
    base=data[:,:2]
    actual=data[:,2:4]
    physical=(actual<=[0.02,0.5]).all(axis=1)
    pred=((base+pads)<=[0.02,0.5]).all(axis=1)&mask
    missed=mask & ((actual>base+pads+1e-12).any(axis=1))
    first=int(np.flatnonzero(missed)[0]) if missed.any() else None
    witness=None if first is None else dict(index=first, actual=actual[first].tolist(),
        predicted_upper=(base[first]+pads).tolist(), lever_m=float(data[first,6]))
    return dict(first_underestimate=witness, linear_underestimates=int((mask&(actual[:,0]>base[:,0]+pads[0]+1e-12)).sum()),
                angular_underestimates=int((mask&(actual[:,1]>base[:,1]+pads[1]+1e-12)).sum()),rows=len(data),domain=int(mask.sum()),passed=int(pred.sum()),
                over_bound=int(missed.sum()),first_over_bound_index=int(np.flatnonzero(missed)[0]) if missed.any() else None,
                false_pass=int((pred&~physical).sum()),false_pass_without_pad=int((mask&~physical&(base<=[0.02,0.5]).all(axis=1)).sum()))
out={}
for name,slow in (("all",False),("slow",True)):
    eligible=train[domain(train,slow)]
    if not len(eligible):
        out[name]={"training_rows":0}
        continue
    pads=eligible[:,4:6].max(axis=0)
    out[name]=dict(training_rows=len(eligible),relative_max=pads.tolist(),
        held_out_brakes=check(brakes,pads,slow),held_out_live=check(live,pads,slow),
        ascent=check(live[2129-1504:2250-1504],pads,slow),dwell=check(live[-121:],pads,slow))
for arr in (train,brakes,live):
    assert np.isfinite(arr).all()
print(json.dumps(dict(fits=out,max_fk_difference_m=[float(a[:,7].max()) for a in (train,brakes,live)],
    authority="offline hypothesis only",new_integrations=0),indent=2))
