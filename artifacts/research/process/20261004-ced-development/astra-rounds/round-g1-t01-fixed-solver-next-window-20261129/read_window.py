"""Read all brake delays and compare geometry with the original selected support bounds."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

here = Path(__file__).resolve().parent
plan = json.loads((here/"plan.json").read_bytes())
out = Path(plan["output"])
seal = json.loads((out/"seal.json").read_bytes())
rt = Path(plan["runtime"]).resolve()
sys.path[:0] = [str(rt),str(rt/"src")]
from scripts.graduation.g1_complete_cv_geometry import Model
from scripts.graduation.g1_complete_cv_motion import MotionGeometry
from scripts.graduation.g1_complete_cv_payload import AXES, PayloadClearance, object_matrix, positive_support, snapshot
from scripts.graduation.perception_io import read, pinned, sha

for name,digest in plan["inputs"].items():
    assert sha(Path(name)) == digest
case = Path(plan["case"])
receipt = read(case/"instance/receipt.json")
allocation = pinned(case/"allocation.json",receipt["allocation_sha256"])
local = pinned(case/"instance/local-clearance.json",read(case/"instance/local-clearance-seal.json")["local_clearance_sha256"])
row, = [r for r in local["rows"] if r["physics_step"]==1712 and r["phase"]=="FEEDBACK"]
speed_class = row["evidence"]["short_motion"]["speed_class"]
profile = read(rt/"scripts/graduation/g1_complete_cv_payload_profile.json")
mg = MotionGeometry(Model(rt/allocation["case"]["asset_path"]))
source = pinned(rt/"scripts/graduation/g1_complete_cv_refit_source_motion_profile.json","a798114d905d00166c83ca45575f609503927faf04150224a0464f5d759d3ab3")
gate = PayloadClearance(mg,profile,source)
source_key = row["evidence"]["short_motion"]["registered_source_speed_class"]
candidate = read(here.parent/"round-g1-t01-fixed-solver-source-fit-20261129/candidate.json")
assert candidate["speed_class"] == source_key and candidate["parts"] == mg.names
world_pad = np.asarray(candidate["unscaled_world_m"])*1.25+.0005
# 1720 rejected before selecting any speed class. Apply the prior class only if eligible.
denied, = [r for r in local["rows"] if r["phase"]=="FEEDBACK" and r["physics_step"]==1720]
assert denied["status"]=="UNKNOWN" and max(map(abs,denied["robot"]["joint_velocities_rad_s"])) <= float(speed_class)

bounds = gate.data["LIFT"]["classes"][speed_class]
allowed = {tuple(sorted(("object_geom",other))) for other in ("left_finger_geom","right_finger_geom","table")}
result = []
origin = None
for k in range(1720,1729):
    trajectory = pinned(out/str(k)/"trajectory.json",seal[str(k)])
    rows = trajectory["rows"]
    assert [r["step"] for r in rows] == list(range(1720,k+241))
    assert all(r["closed"] for r in rows)
    assert origin is None or origin == rows[0]
    origin = rows[0]
    held = rows[k-1720:]
    assert len(held)==241
    if k == 1720:
        previous = Path("experiments/results/g1-t01-fixed-solver-stop-window-20261129")
        authority = read(here.parent/"round-g1-t01-fixed-solver-stop-window-20261129/result.public.json")
        assert pinned(previous/"1720/trajectory.json",authority["source"]["1720"])["rows"][-241:] == held
    q,dq = (np.array([r[key] for r in rows]) for key in ("q","dq"))
    world,v,rel,rv = snapshot(mg,q,dq,q[:,9:12],object_matrix(q))
    w = positive_support(world,v,world[0],AXES)
    h = positive_support(rel,rv,rel[0],gate.axes)
    contacts = [{tuple(sorted(p)) for p in r["contacts"]} for r in held]
    centers = np.array([r["center"] for r in rows])
    result.append(dict(stop=k,delay=k-1720,max_center_from_1720_mm=float(1000*np.linalg.norm(centers-centers[0],axis=1).max()),
        max_center_from_hold_mm=float(1000*np.linalg.norm(centers[k-1720:]-centers[k-1720],axis=1).max()),
        max_tcp_from_hold_mm=max(float(1000*np.linalg.norm(np.subtract(r["tcp"],held[0]["tcp"]))) for r in held),
        end_object_speed_mm_s=float(1000*np.linalg.norm(held[-1]["object_speed"])),
        missing_contacts={name:sum(tuple(sorted((name,"object_geom"))) not in c for c in contacts)
                          for name in ("table","left_finger_geom","right_finger_geom")},
        extra_pairs=sorted(set.union(*contacts)-allowed),
        min_source_world_margin_mm=float(1000*np.min(world_pad-w)),
        limiting_world_body=mg.names[np.unravel_index(np.argmin(world_pad-w),w.shape)[0]],
        limiting_world_axis=AXES[np.unravel_index(np.argmin(world_pad-w),w.shape)[1]].tolist(),
        min_hand_relative_margin_mm=float(1000*np.min((bounds["relative"]-h)[mg.hand_start:])),
        limiting_hand_body=mg.names[mg.hand_start+np.unravel_index(np.argmin((bounds["relative"]-h)[mg.hand_start:]),h[mg.hand_start:].shape)[0]]))
print(json.dumps(dict(raw_seal=sha(out/"seal.json"),immediate_hold_equal_prior_endpoints=241,source=seal,speed_class=speed_class,branches=result,
    total_physics_steps=sum(k+240 for k in range(1720,1729)),formal=0,exposures=0),indent=2))
