"""Intersect frame-qualified height and clearance with the recorded continuous mechanical run."""
import hashlib
import json
import math
from pathlib import Path

here=Path(__file__).resolve().parent
def read(path):
    return json.loads(path.read_bytes())
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
p=read(here/"plan.json")
r=read(here/"result.public.json")
m=read(here/"mechanical.public.json")["cases"]["04"]
out=Path(p["output"])
assert sha(out/"seal.json")==r["seal_sha256"]
raw=Path(p["mechanical"])/"04"
assert all(sha(raw/f)==h for f,h in m["files"].items())
receipt=read(raw/"receipt.json")
states={s["physics_step"]:s for s in map(json.loads,(raw/"hold.jsonl").read_bytes().splitlines())}
def qualified(s):
    pairs={tuple(sorted(pair)) for pair in s["contact_pairs"]}
    return (pairs=={tuple(sorted((side+"_finger_geom","object_geom"))) for side in ("left","right")}
            and not s["gripper_open"] and not s["estop_engaged"]
            and s["object_position_m"][2]-receipt["reset_z"]>=.05
            and math.dist(s["tcp_position_m"][:2],receipt["tcp_entry"][:2])<=.001
            and math.hypot(*s["object_linear_velocity_m_s"])<=.02
            and math.hypot(*s["object_angular_velocity_rad_s"])<=.5)
frames=[x for x in r["critical"] if x["phase"]=="DWELL"]
assert r["termination"]=="registered_feedback_cutoff" and r["first_refusal"] is None
assert [x["step"] for x in frames]==list(range(p["trigger"]+8,p["trigger"]+241,8))
windows=[]
for i in range(len(frames)-15):
    group=frames[i:i+16]
    first,last=group[0]["step"],group[-1]["step"]
    if all(v["status"]=="CLEAR" and v["measured_lower_m"]>=.05 for v in group) and all(qualified(states[k]) for k in range(first,last+1)):
        windows.append(dict(begin=first,end=last,minimum_optical_lower_mm=1000*min(v["measured_lower_m"] for v in group),
                            minimum_mechanical_height_mm=min((states[k]["object_position_m"][2]-receipt["reset_z"])*1000 for k in range(first,last+1))))
print(json.dumps(dict(windows=windows,live_sha256=sha(here/"result.public.json"),mechanical_sha256=sha(here/"mechanical.public.json")),indent=2))
