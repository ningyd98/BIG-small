"""Read actual hold state, speed, contact and corridor evidence without the simulator."""
import hashlib
from itertools import groupby
import json
import math
from pathlib import Path

here=Path(__file__).parent
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
plan=read(here/"plan.json")
out=Path(plan["output"])
r=read(out/"receipt.json")
for f,s in r["files"].items():assert sha(out/f)==s
attempt=read(out/"attempt.json")
assert attempt["plan_sha256"]==sha(here/"plan.json") and attempt["driver_sha256"]==sha(here/"probe.py")
p,=[Path(n) for n in plan["inputs"] if n.endswith("/offline-truth.json")]
assert sha(p)==plan["inputs"][str(p)]
original=read(p)["samples"]
prefix=[json.loads(line) for line in (out/"prefix.jsonl").read_bytes().splitlines()]
assert len(prefix)==2057 and all(row["step"]==i and row["clock"]==original[i]["sim_time_s"] for i,row in enumerate(prefix))
rows=[json.loads(line) for line in (out/"hold.jsonl").read_bytes().splitlines()]
assert len(rows)==r["hold_steps"]+1 and r["retained"]["physics_step"]<2056 and prefix[-1]["command_count"]==r["prefix_commands"]
z0=original[0]["object_position_m"][2]
qualified=[]; heights=[]; drift=[]; speeds=[]
for i,s in enumerate(rows):
    assert s["physics_step"]==2056+i and abs(s["sim_time_s"]-rows[0]["sim_time_s"]-i/240)<1e-9
    height=s["object_position_m"][2]-z0
    v=math.hypot(*s["object_linear_velocity_m_s"]); w=math.hypot(*s["object_angular_velocity_rad_s"])
    grips={tuple(sorted(pair)) for pair in s["contact_pairs"]}
    expected={tuple(sorted((f,"object_geom"))) for f in ("left_finger_geom","right_finger_geom")}
    drift.append(math.dist(s["tcp_position_m"][:2],original[1504]["tcp_position_m"][:2]))
    heights.append(height);speeds.append(v)
    qualified.append(height>=.05-1e-12 and grips==expected and not s["gripper_open"] and v<=.02 and w<=.5)
blocks=[list(g) for flag,g in groupby(range(len(rows)),key=lambda i:qualified[i]) if flag]
first=next((g[0] for g in blocks if len(g)>=121),None)
reference = Path("cache/research/raw/20261129-g1-t02-early-native-hold-01")
assert sha(reference/"prefix.jsonl") == sha(out/"prefix.jsonl")
with (reference/"hold.jsonl").open() as f:
    previous_start=json.loads(next(f))
assert all(rows[0][k]==v for k,v in previous_start.items() if k!="episode_id")
print(json.dumps(dict(last_command_step=r["retained"]["physics_step"],
    max_target_difference_rad=max(map(abs,r["initial_target_minus_measured_rad"])),receipt_sha256=sha(out/"receipt.json"),terminal=r["reason"],prefix_states=len(prefix),
    prefix_commands=r["prefix_commands"],prefix_residual=r["residual"],hold_steps=r["hold_steps"],
    initial_height_mm=1000*heights[0],minimum_height_mm=1000*min(heights),
    last_height_mm=1000*heights[-1],peak_lift_entry_tcp_xy_drift_mm=1000*max(drift),
    terminal_linear_mm_s=1000*speeds[-1],first_qualified_offset=first,
    first_complete_offset=first+120 if first is not None else None,
    longest_qualified_s=max((len(g)-1 for g in blocks),default=0)/240,
    qualified_samples=sum(qualified)),indent=2))
