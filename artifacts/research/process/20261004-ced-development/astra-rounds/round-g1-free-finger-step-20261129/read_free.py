"""Score a one-step, contact-free proprioceptive predictor against frozen contact labels."""
from collections import Counter, defaultdict
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import mujoco
import numpy as np

def read(p,h=None):
    raw=p.read_bytes()
    if h and hashlib.sha256(raw).hexdigest()!=h:
        raise ValueError(str(p))
    return json.loads(raw)

plan=read(Path(__file__).with_name("plan.json"))
for name,h in plan["inputs"].items():
    assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==h
m=mujoco.MjModel.from_xml_path(str(Path(plan["asset"]).resolve()))
m.opt.disableflags |= mujoco.mjtDisableBit.mjDSBL_CONTACT
assert m.opt.integrator==mujoco.mjtIntegrator.mjINT_RK4
def joints(row):
    return (row["joint_positions_rad"]+row["finger_positions_m"],
            row["joint_velocities_rad_s"]+row["finger_velocities_m_s"])
def label(row):
    pairs={frozenset(p) for p in row["contact_pairs"]}
    return [frozenset((side+"_finger_geom","object_geom")) in pairs for side in ("left","right")]
def score(case,trace):
    p=case/"instance"
    receipt=read(p/"receipt.json")
    alloc=read(case/"allocation.json",receipt["allocation_sha256"])
    assert hashlib.sha256(Path(plan["asset"]).read_bytes()).hexdigest()==alloc["asset_sha256"]
    seal=read(p/"acquisition-seal.json",receipt["capture_sha256"])
    samples=read(p/"offline-truth.json",seal["truth_sha256"])["samples"]
    cmds=read(p/"backend-commands.json",receipt["full_commands_sha256"])
    by_step=defaultdict(list)
    for c in cmds:
        assert c["episode_id"]==receipt["physical_reset"]["episode_id"]
        if c["accepted"]: by_step[c["physics_step"]].append(c)
    dt=float(Fraction(alloc["case"]["physics_dt_s"]))
    assert dt==1/240
    m.opt.timestep=dt
    d=mujoco.MjData(m)
    mass=np.zeros((m.nv,m.nv))
    target=None
    finger_target=.039
    rows=[]
    max_control_delta=0.
    for i in range(120,receipt["actual_physics_steps"]):
        for c in by_step[i]:
            if c["type"] in ("hold_current_joints","joint_target"):
                target=np.array(c["applied_target_positions_rad"])
            elif c["type"]=="gripper":
                finger_target=.039 if c["target_open"] else 0.
            else:
                raise ValueError(c["type"])
        s,n=samples[i:i+2]
        assert target is not None and s["physics_step"]==i and n["physics_step"]==i+1
        assert s["episode_id"]==n["episode_id"]==receipt["physical_reset"]["episode_id"]
        assert abs(n["sim_time_s"]-s["sim_time_s"]-dt)<1e-12
        q,v=joints(s)
        after=np.array(joints(n)[1])
        mujoco.mj_resetData(m,d)
        d.qpos[:9]=q
        d.qvel[:9]=v
        mujoco.mj_forward(m,d)
        mujoco.mj_fullM(m,mass,d.qM)
        assert np.all(mass[7:9,9:]==0)
        arm=d.qpos[:7]
        control=arm+np.clip(target-arm,-.1,.1)+d.qfrc_bias[:7]/m.actuator_gainprm[:7,0]
        d.ctrl[:7]=np.clip(control,*m.actuator_ctrlrange[:7].T)
        d.ctrl[7:9]=finger_target
        if i in trace:
            r=trace[i]
            assert r["integration"][1:10]==q and r["integration"][17:26]==v and r["ctrl"][7:]==[finger_target]*2
            max_control_delta=max(max_control_delta,float(max(abs(d.ctrl[:7]-r["ctrl"][:7]))))
            d.ctrl[:]=r["ctrl"]
        mujoco.mj_step(m,d)
        force=mass[7:9,:9]@(after-d.qvel[:9])/dt
        assert np.isfinite(force).all()
        pred=bool((force>1.).all())
        a,b=label(s),label(n)
        outcome="transition" if a!=b else ("true_" if pred==all(b) else "false_")+("positive" if pred else "negative")
        rows.append(dict(step=i,equivalent_N=force.tolist(),before=a,after=b,outcome=outcome))
    def summary(seq):
        fs=np.array([r["equivalent_N"] for r in seq])
        return dict(intervals=len(seq),min_N=fs.min(axis=0).tolist(),max_N=fs.max(axis=0).tolist(),
                    counts=dict(Counter(r["outcome"] for r in seq)),
                    errors=[r for r in seq if r["outcome"].startswith("false")][:10])
    out=dict(all_intervals=summary(rows),open_control=summary(rows[:1140]),close_onset=rows[1264-120:1268-120],
             actual_control_rows=len(trace),max_reconstructed_vs_recorded_arm_control_delta_rad=max_control_delta if trace else None)
    if trace:
        out["dwell"]=summary([r for r in rows if 3064<=r["step"]<3184])
    return out
cases=[Path(p) for p in plan["cases"]]
trace={r["physics_step"]:r for r in read(cases[0]/"lift-qualification-trace.json")["before_integrations"]}
print(json.dumps({b.name:score(b,trace if i==0 else {}) for i,b in enumerate(cases)},indent=2))
