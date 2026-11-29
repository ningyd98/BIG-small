"""Validate archived high-clearance wrist-speed estimates without integrating dynamics."""
import hashlib
import json
from pathlib import Path

import mujoco
import numpy as np

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def read(p):
    return json.loads(p.read_bytes())

p=read(Path(__file__).with_name("plan.json"))
for path,digest in p["inputs"].items():
    assert sha(Path(path))==digest
base=Path(p["base"])
model=mujoco.MjModel.from_xml_path(str(Path(p["asset"]).resolve()))
data=mujoco.MjData(model)
tcp=model.site("tcp").id
assert [int(model.joint(f"joint{i+1}").dofadr[0]) for i in range(7)]==list(range(7))
assert model.nq==16 and model.nv==15 and model.joint("object_free").qposadr[0]==9
extent=model.geom("object_geom").size
assert tuple(extent)==(.035,)*3
jp=np.zeros((3,15))
jr=np.zeros_like(jp)
rot=np.zeros(9)
normal={r["tick"]:r for r in read(base/"normal.json")}
archives=read(base/"result.json")["archives"]
fits=read(Path(p["fit"]))["fits"]
assert len(archives)==821
pairs={frozenset((f+"_finger_geom","object_geom")) for f in ("left","right")}
result={k:dict(domain=0,under_linear=0,under_angular=0,false_pass=0,pass_endpoints=0,
              pass_windows=0,false_windows=0,branches_with_full_window=0,true_unsafe_endpoints=0,covered_branches=0,first_under=None,first_false=None) for k in fits}
worst_tcp=0.
for tick in sorted(map(int,archives)):
    meta=archives[str(tick)]
    root=normal[tick]
    state=base/f"stop-{tick}.npz"
    contact=state.with_suffix(".json")
    assert sha(state)==meta["state_sha256"] and sha(contact)==meta["contacts_sha256"]
    contacts=read(contact)
    with np.load(state,allow_pickle=False) as archive:
        q,dq=archive["q"],archive["dq"]
    assert q.shape==(241,16) and dq.shape==(241,15) and len(contacts)==241
    assert np.isfinite(q).all() and np.isfinite(dq).all()
    assert np.array_equal(q[0],root["q"]) and np.array_equal(dq[0],root["dq"])
    assert meta["phase_sha256"]==root["phase_sha256"]
    data.qpos[:7]=q[0,:7]
    mujoco.mj_kinematics(model,data)
    worst_tcp=max(worst_tcp,float(np.linalg.norm(data.site_xpos[tcp]-root["tcp"])))
    covered={k:False for k in fits}
    first_window={k:False for k in fits}
    streak={k:0 for k in fits}
    last_unsafe=-1000
    for i,(a,b,pairs_at_step) in enumerate(zip(q,dq,contacts,strict=True)):
        mujoco.mju_quat2Mat(rot,a[12:16])
        bottom=a[11]-abs(rot[6:9])@extent
        high=bottom>=.05 and {frozenset(pair) for pair in pairs_at_step}==pairs
        if high:
            data.qpos[:7]=a[:7]
            mujoco.mj_kinematics(model,data)
            mujoco.mj_comPos(model,data)
            mujoco.mj_jacSite(model,data,jp,jr,tcp)
            high=np.linalg.norm(a[9:12]-data.site_xpos[tcp])<=.1
            w=np.linalg.norm(jr[:,:7]@b[:7])
            v=np.linalg.norm(jp[:,:7]@b[:7])+.1*w
        speeds=np.array([np.linalg.norm(b[9:12]),np.linalg.norm(b[12:15])])
        unsafe=bool((speeds>[.02,.5]).any())
        if unsafe:
            last_unsafe=i
        for k,fit in fits.items():
            r=result[k]
            inside=high and (k=="all" or (v<=.005 and w<=.125))
            if not inside:
                streak[k]=0
                continue
            covered[k]=True
            r["domain"]+=1
            r["true_unsafe_endpoints"]+=int(unsafe)
            bound=np.array([v,w])+fit["relative_max"]
            under=speeds>bound+1e-12
            r["under_linear"]+=int(under[0])
            r["under_angular"]+=int(under[1])
            witness=dict(branch=tick,offset=i,actual=speeds.tolist(),upper=bound.tolist(),bottom_m=float(bottom))
            if under.any() and r["first_under"] is None:
                r["first_under"]=witness
            admitted=bool((bound<=[.02,.5]).all())
            r["pass_endpoints"]+=int(admitted)
            r["false_pass"]+=int(admitted and unsafe)
            if admitted and unsafe and r["first_false"] is None:
                r["first_false"]=witness
            streak[k]=streak[k]+1 if admitted else 0
            if streak[k]>=121:
                first_window[k]=True
                r["pass_windows"]+=1
                r["false_windows"]+=int(i-last_unsafe<=120)
    for k in fits:
        result[k]["branches_with_full_window"]+=int(first_window[k])
        result[k]["covered_branches"]+=int(covered[k])
print(json.dumps(dict(branches=len(archives),endpoints=241*len(archives),max_root_tcp_difference_m=worst_tcp,
                      fits=result,online_permission=False),indent=2))
