"""Freeze an empirical world support fit, then evaluate a separate brake trajectory."""
import json
import sys
from pathlib import Path

import numpy as np

here = Path(__file__).resolve().parent
plan = json.loads((here/"plan.json").read_bytes())
rt = Path(plan["runtime"]).resolve()
sys.path[:0] = [str(rt),str(rt/"src")]
from scripts.graduation.g1_complete_cv_geometry import Model
from scripts.graduation.g1_complete_cv_motion import MotionGeometry
from scripts.graduation.g1_complete_cv_payload import AXES, PayloadClearance, object_matrix, positive_support, snapshot
from scripts.graduation.perception_io import pinned, read, sha

for path,digest in plan["inputs"].items():
    assert sha(Path(path)) == digest
case = Path(plan["case"])
alloc = read(case/"allocation.json")
mg = MotionGeometry(Model(rt/alloc["case"]["asset_path"]))
source = read(rt/"scripts/graduation/g1_complete_cv_refit_source_motion_profile.json")
profile = read(rt/"scripts/graduation/g1_complete_cv_payload_profile.json")
gate = PayloadClearance(mg,profile,source)
key = "0.075"
old = np.array(source["classes"][key]["world"])
old_pad = gate.source_classes[key][0]
relative = gate.data["LIFT"]["classes"][key]["relative"]
mode, = sys.argv[1:]
assert mode in ("fit","challenge")
start,root = (1712,Path(plan["training"])) if mode=="fit" else (1688,Path(plan["output"]))
seal = read(root/"seal.json")
candidate = here/"candidate.json"
if mode=="challenge":
    assert read(root/"fit-binding.json")["candidate_sha256"] == sha(candidate)
    pad = np.array(read(candidate)["unscaled_world_m"])*1.25+.0005
    local = pinned(case/"instance/local-clearance.json",read(case/"instance/local-clearance-seal.json")["local_clearance_sha256"])
    feedback, = [r for r in local["rows"] if r["phase"]=="FEEDBACK" and r["physics_step"]==start]
    assert feedback["evidence"]["short_motion"]["registered_source_speed_class"] == key
fitted = old.copy()
checks = []
for delay in range(9):
    stop = start+delay
    rows = pinned(root/str(stop)/"trajectory.json",seal[str(stop)])["rows"]
    assert [r["step"] for r in rows] == list(range(start,stop+241))
    q,dq = (np.array([r[k] for r in rows]) for k in ("q","dq"))
    world,v,rel,rv = snapshot(mg,q,dq,q[:,9:12],object_matrix(q))
    w = positive_support(world,v,world[0],AXES)
    if mode=="fit":
        fitted = np.maximum(fitted,w)
        continue
    hand = positive_support(rel,rv,rel[0],gate.axes)
    pairs = [{tuple(sorted(x)) for x in row["contacts"]} for row in rows]
    fingers = {tuple(sorted(("object_geom",name))) for name in ("left_finger_geom","right_finger_geom")}
    extra = set.union(*pairs) - fingers - {("object_geom","table")}
    body,axis = np.unravel_index(np.argmin(pad-w),w.shape)
    checks.append(dict(delay=delay,stop=stop,old_world_mm=float(np.min(old_pad-w)*1000),
        candidate_world_mm=float(np.min(pad-w)*1000),world_body=mg.names[body],world_axis=AXES[axis].tolist(),
        hand_relative_mm=float(np.min((relative-hand)[mg.hand_start:])*1000),bilateral=all(fingers<=p for p in pairs),
        unregistered_contacts=sorted(extra),missing_table=sum(("object_geom","table") not in p for p in pairs)))
if mode=="fit":
    result=dict(training_sha256=sha(root/"seal.json"),speed_class=key,parts=mg.names,axes=AXES.tolist(),
        increased_components=int(np.count_nonzero(fitted>old)),components=int(old.size),
        unscaled_world_m=fitted.tolist())
else:
    result=dict(fit_sha256=sha(candidate),challenge_sha256=sha(root/"seal.json"),checks=checks,
        passed_world=sum(row["candidate_world_mm"]>=0 for row in checks),
        passed_hand=sum(row["hand_relative_mm"]>=0 for row in checks),formal=0,exposures=0)
print(json.dumps(result,indent=2))
