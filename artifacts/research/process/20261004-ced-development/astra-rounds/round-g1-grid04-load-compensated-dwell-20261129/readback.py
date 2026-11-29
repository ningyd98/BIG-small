"""Recompute candidate hold criteria without importing the simulator."""
from hashlib import sha256
import json
import math
from pathlib import Path


def read(f):
    return json.loads(f.read_bytes())


def sha(f):
    return sha256(f.read_bytes()).hexdigest()


here=Path(__file__).resolve().parent
p=read(here/"plan.json")
out=Path(p["mechanical"])
f=out/"04"
for filename,h in p["inputs"].items():
    assert sha(Path(filename))==h
assert read(out/"attempt.json")==dict(plan_sha256=sha(here/"plan.json"),driver_sha256=sha(here/"recover.py"))
r=read(f/"receipt.json")
corr=read(here/"reader-amendment.json")
assert sha(f/"receipt.json")==corr["receipt_sha256"] and sha(here/"probe.py")==corr["source_sha256"]
live=Path(p["old_live"])
g=live/"g1-lift-grid-04/actual-gates.json"
assert sha(g)==read(live/"seal.json")[str(g.relative_to(live))]
assert r["anchors"]==read(g)["checks"]
cap=Path(p["capture"])
idx=cap/"g1-lift-grid-04/rgbd-index.json"
assert sha(idx)==read(cap/"capture-seal.json")["sealed_sha256"][str(idx.relative_to(cap))]
anchors=sum(row["robot"]["physics_step"]<=r["cut"] for row in read(idx)["rows"])
assert anchors==68
assert sha(f/"hold.jsonl")==r["hold_sha256"]
candidate=read(f/"candidate.json")
assert r["retained_target"]==candidate["optical"]["target"]==candidate["command"]["applied_target_positions_rad"]
rows=[json.loads(l) for l in (f/"hold.jsonl").read_bytes().splitlines()]
old=[json.loads(l) for l in Path(p["old_hold"]).read_bytes().splitlines()]
assert {k:v for k,v in rows[0].items() if k!="episode_id"}=={k:v for k,v in old[0].items() if k!="episode_id"}
assert len(rows)==r["hold_steps"]+1 and r['last_seq']==341
counts=read(f/"sensor-counts.json")
assert counts==dict(capture_attempts=0,updates=2040+len(rows))
contacts={tuple(sorted([side+"_finger_geom","object_geom"])) for side in ("left","right")}
summary=[]
for i,s in enumerate(rows):
    assert s["physics_step"]==2040+i and abs(s["sim_time_s"]-(2040+i)/240)<1e-9
    drift=lambda a:1000*math.dist(a["tcp_position_m"][:2],r["tcp_entry"][:2])
    assert {tuple(sorted(pair)) for pair in s["contact_pairs"]}==contacts and not s["gripper_open"] and not s["estop_engaged"]
    summary.append(dict(offset=i,xy_mm=drift(s),retained_xy_mm=drift(old[i]),height_mm=1000*(s["object_position_m"][2]-r["reset_z"]),
                        speed_mm_s=1000*math.hypot(*s["object_linear_velocity_m_s"]),omega_rad_s=math.hypot(*s["object_angular_velocity_rad_s"])))
assert all(x["xy_mm"]<=1 for x in summary[:-1]) and summary[-1]["xy_mm"]>1 and r["reason"]=="corridor"
assert len(rows)<121
print(json.dumps(dict(source_sha256={x.name:sha(x) for x in (here/"probe.py",here/"recover.py",here/"target.py")},
     raw_sha256={str(x.relative_to(out)):sha(x) for x in sorted(out.rglob("*")) if x.is_file()},
     anchors=anchors,prefix_commands=340,candidate_commands=1,final_step=rows[-1]["physics_step"],
     first_failure=r["reason"],criterion_half_second_completed=False,counts=counts,optical=candidate["optical"],states=summary),indent=2))
