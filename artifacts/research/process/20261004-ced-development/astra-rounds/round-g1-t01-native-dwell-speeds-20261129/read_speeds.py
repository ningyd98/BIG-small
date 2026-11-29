"""Measure sealed training states only; never return an online verdict."""
import hashlib
import json
import math
from fractions import Fraction
from pathlib import Path

def read(path, expected=None):
    data = path.read_bytes()
    if expected is not None and hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(str(path))
    return json.loads(data)

plan = read(Path(__file__).with_name("plan.json"))
for path, digest in plan["inputs"].items():
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest
b = Path(plan["case"])
raw = b/"instance"
receipt = read(raw/"receipt.json")
alloc = read(b/"allocation.json", receipt["allocation_sha256"])
seal = read(raw/"acquisition-seal.json", receipt["capture_sha256"])
truth = read(raw/"offline-truth.json", seal["truth_sha256"])
index = read(raw/"pixel-index.json", seal["index_sha256"])
run = read(raw/"run.json", seal["run_sha256"])
act, = [a for a in run["actions"] if a["skill"]=="LIFT"]
assert act["status"]=="STOPPED" and act["controller_result"]["success"] and run["safe_stop"]["success"]
assert truth["episode"]==receipt["physical_reset"]["episode_id"]
assert truth["allocation_sha256"]==receipt["allocation_sha256"] and truth["scene"]==alloc["case"]["scene_id"]
assert truth["asset_sha256"]==alloc["asset_sha256"]
rows = truth["samples"]
dt = Fraction(alloc["case"]["physics_dt_s"])
assert dt==Fraction(1,240)
def sequence(samples, start, finish):
    if [s["physics_step"] for s in samples] != list(range(start, finish+1)):
        raise ValueError("physics coverage")
    if not all(s["episode_id"]==truth["episode"] and abs(s["sim_time_s"]-float(i*dt))<1e-9
               for i,s in enumerate(samples,start)):
        raise ValueError("wrong clock or episode")
sequence(rows,0,receipt["actual_physics_steps"])
start,end = act["dwell_start_step"],act["end_step"]
assert end-start==120 and start==act["controller_return_step"]
frames=[f for f in index["frames"] if f["label"].startswith("LIFT/dwell-")]
assert [f["physics_step"] for f in frames] == list(range(start,end+1,8))
assert frames[-1]["frame_id"]==act["post"]["frame_id"]
trace=read(b/"lift-qualification-trace.json")
states=trace["before_integrations"]
assert [s["physics_step"] for s in states]==list(range(act["dispatch_step"],end))
for state in states:
    s=rows[state["physics_step"]]
    data=state["integration"]
    assert data[0]==s["sim_time_s"]
    assert data[17:26]==s["joint_velocities_rad_s"]+s["finger_velocities_m_s"]
    assert data[26:32]==s["object_linear_velocity_m_s"]+s["object_angular_velocity_rad_s"]
z0=rows[0]["object_position_m"][2]
def measure(s):
    v=math.hypot(*s["object_linear_velocity_m_s"])
    w=math.hypot(*s["object_angular_velocity_rad_s"])
    h=s["object_position_m"][2]-z0
    touches={frozenset(p) for p in s["contact_pairs"]}
    held=all(frozenset((finger+"_finger_geom","object_geom")) in touches for finger in ("left","right"))
    assert all(math.isfinite(x) for x in (v,w,h))
    return dict(step=s["physics_step"],v=v,w=w,h=h,eligible=held and not s["gripper_open"] and h>=0.05,
                stable=v<=0.02 and w<=0.5)
m=[measure(s) for s in rows]
def summarize(samples):
    good=[r for r in samples if r["eligible"] and r["stable"]]
    v=max(samples,key=lambda r:r["v"])
    w=max(samples,key=lambda r:r["w"])
    return dict(start=samples[0]["step"],end=samples[-1]["step"],states=len(samples),qualified=len(good),
                min_lift_m=min(r["h"] for r in samples),max_linear_m_s=v["v"],linear_peak_step=v["step"],
                max_angular_rad_s=w["w"],angular_peak_step=w["step"])
window=rows[start:end+1]
dwell=summarize(m[start:end+1])
first=next(r["step"] for r in m[act["dispatch_step"]:start] if r["eligible"])
ascent=summarize(m[first:first+121])
assert ascent["qualified"]<121
def missed(rows):
    return rows[0]["stable"] and rows[-1]["stable"] and any(not r["stable"] for r in rows[1:-1])
gaps=[m[i:i+9] for i in range(act["dispatch_step"],end,8)]
unseen=[g[0]["step"] for g in gaps if missed(g)]
controls={}
for label,bad in (("missing",window[:-1]),("duplicate",window[:2]+window[1:-1])):
    try:
        sequence(bad,start,end)
    except ValueError:
        controls[label]="rejected"
    else:
        raise ValueError(label)
g=[measure(s) for s in window[:9]]
g[4]=measure(dict(window[4],object_linear_velocity_m_s=[0.021,0,0]))
assert missed(g)
controls["isolated_interexposure_speed_violation"]="missed at both endpoints; detected by full-step check"
print(json.dumps(dict(dwell=dwell,ascent=ascent,matched_preintegration_velocities=len(states),
    dwell_before_states=end-start,terminal_state_source="sealed offline-truth only",camera_intervals=len(frames)-1,
    actual_8step_intervals_with_hidden_speed_violation=unseen,controls=controls,
    online_status=next(x["status"] for x in act["post"]["conditions"] if x["name"]=="object_stable"),
    new_physics_steps=0,formal=0),indent=2))
