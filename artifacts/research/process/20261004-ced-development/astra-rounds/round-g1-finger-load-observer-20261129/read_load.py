"""Compare proprioceptive finger-axis loads with separately scored native contacts."""
import hashlib
import json
from pathlib import Path

import mujoco
import numpy as np

def read(path, digest=None):
    blob=path.read_bytes()
    if digest is not None and hashlib.sha256(blob).hexdigest()!=digest:
        raise ValueError(path)
    return json.loads(blob)

plan=read(Path(__file__).with_name("plan.json"))
for name,h in plan["inputs"].items():
    assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==h
b=Path(plan["case"])
p=b/"instance"
receipt=read(p/"receipt.json")
seal=read(p/"acquisition-seal.json",receipt["capture_sha256"])
samples=read(p/"offline-truth.json",seal["truth_sha256"])["samples"]
commands=read(p/"backend-commands.json",receipt["full_commands_sha256"])
close,=[r for r in commands if r["type"]=="gripper" and r["accepted"]]
assert close["target_open"] is False and close["episode_id"]==receipt["physical_reset"]["episode_id"]
action=next(a for a in read(p/"run.json",seal["run_sha256"])["actions"] if a["skill"]=="LIFT")
start,end=action["dwell_start_step"],action["end_step"]
m=mujoco.MjModel.from_xml_path(str(Path(plan["asset"]).resolve()))
m.opt.disableflags |= mujoco.mjtDisableBit.mjDSBL_CONTACT
d=mujoco.MjData(m)
mass=np.zeros((m.nv,m.nv))
assert [int(m.joint(n).dofadr[0]) for n in ("finger_left_joint","finger_right_joint")]==[7,8]
def joints(s):
    return (s["joint_positions_rad"]+s["finger_positions_m"],
            s["joint_velocities_rad_s"]+s["finger_velocities_m_s"])
def observe(q,v,v_next,targets):
    d.qpos[:9]=q
    d.qvel[:9]=v
    d.ctrl[7:9]=targets
    mujoco.mj_forward(m,d)
    mujoco.mj_fullM(m,mass,d.qM)
    assert np.all(mass[7:9,9:]==0)
    acc=(np.array(v_next)-v)*240
    return (mass[7:9,:9]@acc+d.qfrc_bias[7:9]-d.qfrc_passive[7:9]-d.qfrc_actuator[7:9]).copy()
trace={r["physics_step"]:r for r in read(b/"lift-qualification-trace.json")["before_integrations"]}
def contacts(s):
    pairs={frozenset(pair) for pair in s["contact_pairs"]}
    return [frozenset((f+"_finger_geom","object_geom")) in pairs for f in ("left","right")]
def checked(i):
    s=samples[i]
    assert s["physics_step"]==i and s["episode_id"]==close["episode_id"]
    assert abs(s["sim_time_s"]-i/240)<1e-9
    return s
def evaluate(first,last):
    forces=[]
    counts={"true_positive":0,"true_negative":0,"false_positive":0,"false_negative":0,"transition":0}
    errors=[]
    transitions=[]
    for i in range(first,last):
        s,n=checked(i),checked(i+1)
        q,v=joints(s)
        target=[0.039 if i<close["physics_step"] else 0.0]*2
        if i in trace:
            a=trace[i]
            assert a["integration"][1:10]==q and a["integration"][17:26]==v and a["ctrl"][7:9]==target
        f=observe(q,v,joints(n)[1],target)
        assert np.isfinite(f).all()
        forces.append(f)
        estimated=bool((f>1.).all())
        old,new=contacts(s),contacts(n)
        if old!=new:
            transitions.append(dict(step=i,before=old,after=new,estimated=estimated))
            counts["transition"]+=1
            continue
        actual=all(new)
        key=("true_" if actual==estimated else "false_")+("positive" if estimated else "negative")
        counts[key]+=1
        if actual!=estimated:
            errors.append(dict(step=i,force_N=f.tolist(),actual=new))
    arr=np.array(forces)
    return dict(start=first,end=last,intervals=len(arr),minimum_N=arr.min(axis=0).tolist(),
                maximum_N=arr.max(axis=0).tolist(),counts=counts,errors=errors,transitions=transitions)
result=dict(open_control=evaluate(120,1260),from_close=evaluate(close["physics_step"],end),
            dwell=evaluate(start,end),threshold_per_finger_N=1.,online_permission=False)
print(json.dumps(result,indent=2))
