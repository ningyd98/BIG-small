"""Counterfactual contact dropout from three independently restored native states."""
import hashlib
import json
from pathlib import Path
import mujoco as mj
import numpy as np

def read(path):
    return json.loads(Path(path).read_bytes())

p=read(Path(__file__).with_name("plan.json"))
for f,h in p["inputs"].items():
    assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h
case=Path(p["case"])
trace=read(case/"lift-qualification-trace.json")
states={r["physics_step"]:r["integration"] for r in trace["before_integrations"]}
asset=Path(p["asset"]).read_bytes()
assert asset.count(b'name="object_geom"')==1
clone=asset.replace(b'name="object_geom"',b'name="other_payload"')
dt=1/240
calls=0
def model(renamed):
    m=mj.MjModel.from_xml_string((clone if renamed else asset).decode())
    name="other_payload" if renamed else "object_geom"
    m.geom(name).friction[0]=trace["native_scenario_friction_coefficient"]
    assert m.body("object").mass[0]==trace["native_scenario_mass_kg"]
    assert read(case/"instance/solver-reset.json")=={"noslip_iterations":5}
    m.opt.noslip_iterations=5
    m.opt.timestep=dt
    return m,m.geom(name).id
def advance(step,modes,renamed=False):
    global calls
    m,obj=model(renamed)
    d=mj.MjData(m)
    mj.mj_setState(m,d,np.array(states[step]),trace["state_signature"])
    fingers=[m.geom(s+"_finger_geom").id for s in ("left","right")]
    m.opt.timestep=dt/len(modes)
    labels=[]
    for sides in modes:
        for finger,on in zip(fingers,sides,strict=True):
            m.geom_contype[finger]=2 if on else 0
            m.geom_conaffinity[finger]=2 if on else 0
        mj.mj_step(m,d)
        calls+=1
        pairs={frozenset((c.geom1,c.geom2)) for c in d.contact}
        labels.append([frozenset((f,obj)) in pairs for f in fingers])
        assert labels[-1]==list(sides)
    return d.qpos.copy(), d.qvel.copy(), labels
both=(True,True)
none=(False,False)
result=[]
for step in p["steps"]:
    q,v,labels=advance(step,[both])
    orig=states[step+1]
    assert q.tolist()==orig[1:17] and v.tolist()==orig[17:32], (step,max(abs(q-orig[1:17])),max(abs(v-orig[17:32])))
    m,_=model(False)
    d=mj.MjData(m)
    m.opt.disableflags |= mj.mjtDisableBit.mjDSBL_CONTACT
    # The observer only sees the arm/finger state and control.
    s=states[step]
    d.qpos[:9]=s[1:10]; d.qvel[:9]=s[17:26]
    source=next(r for r in trace["before_integrations"] if r["physics_step"]==step)
    d.ctrl[:]=source["ctrl"]
    mj.mj_forward(m,d)
    M=np.zeros((m.nv,m.nv))
    mj.mj_fullM(m,M,d.qM)
    mj.mj_step(m,d)
    calls+=1
    free=d.qvel[:9].copy()
    def row(measured,contacts):
        force=M[7:9,:9]@(measured[:9]-free)/dt
        return dict(equivalent_N=force.tolist(),side_positive=(force>1).tolist(),contacts=contacts)
    cases={"native":row(v,labels)}
    for name,modes in (("absent",[none]),("left_only",[(True,False)]),("right_only",[(False,True)]),
                       ("both_halves",[both,both]),("release_second_half",[both,none]),("release_first_half",[none,both])):
        _,measured,labs=advance(step,modes)
        cases[name]=row(measured,labs)
    cq,cv,cl=advance(step,[both],True)
    assert np.array_equal(cq,q) and np.array_equal(cv,v)
    cases["renamed_geom"]=row(cv,cl)
    result.append(dict(step=step,cases=cases))
print(json.dumps(dict(calls=calls,renamed_sha256=hashlib.sha256(clone).hexdigest(),
    original_sha256=hashlib.sha256(asset).hexdigest(),rows=result,formal=0),indent=2))
