"""Replay archived owner streams, changing only the pre-fitted source support array."""
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

here = Path(__file__).resolve().parent
plan = json.loads((here/"plan.json").read_bytes())

assert len(sys.argv) == 2 and sys.argv[1] in ("original","candidate")
rt = Path(plan["runtime"]).resolve()
sys.path[:0] = [str(rt),str(rt/"src")]
from scripts.graduation.dynamic_vision_score import frame_from_row
from scripts.graduation.g1_complete_cv_clearance import LocalClearance, _DOWNWARD
from scripts.graduation.g1_complete_cv_optical_identity import bind_allocation
from scripts.graduation.g1_complete_worker import native_reset_ids
from scripts.graduation.g1_visibility_trials import device
from scripts.graduation.perception_io import ROOT, read, pinned, sha

mode = sys.argv[1]
label = "train-t01-color-depth-window-01"
for file,digest in plan["inputs"].items():
    assert sha(Path(file)) == digest
assert ROOT == rt
case = Path(plan["case"])
raw = case/"instance"
receipt = read(raw/"receipt.json")
alloc = pinned(case/"allocation.json",receipt["allocation_sha256"])
cal = Path(alloc["calibration_directory"])
asset = ROOT / alloc["geometry"]["asset_path"]
seal = pinned(raw/"acquisition-seal.json",receipt["capture_sha256"])
loc = read(raw/"local-clearance-seal.json")
vis = read(raw/"online-vision-seal.json")
assert loc["acquisition_seal_sha256"] == vis["acquisition_sha256"] == receipt["capture_sha256"]
local = pinned(raw/"local-clearance.json",loc["local_clearance_sha256"])
markers = pinned(raw/"online-vision.json",vis["online_vision_sha256"])["frames"]
index = {f["frame_id"]:f for f in pinned(raw/"pixel-index.json",seal["index_sha256"])["frames"]}
scene,episode = native_reset_ids(pinned(raw/"reset-observed.json",receipt["reset_sha256"]),alloc["case"]["scene_id"],receipt["physical_reset"]["episode_id"])
identity = bind_allocation((case/"allocation.json").read_bytes(),allocation_sha256=receipt["allocation_sha256"],
    generation_sha256=sha(ROOT/"runtime-build.json"),calibration_sha256=sha(cal/"manifest.json"),
    asset_sha256=sha(asset),reset_scene_id=scene,reset_episode_id=episode)
passive = {x["frame_id"]:x for x in local["passive_payload_samples"]}
selected = []
import ast
import linecache
from contextlib import nullcontext
from unittest.mock import patch
from scripts.graduation.g1_complete_cv_calibrate import axial
from scripts.graduation.g1_complete_cv_handoff_optics import _fit_plane,_pixels,_rays,_opposite_edges,CALIBRATION,rigid_pose
from scripts.graduation.g1_complete_cv_payload import tcp_directions
geo=alloc["geometry"]
source=Path(plan["previous"]).read_text()
node,=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=="candidate"]
exec(compile(ast.Module([node],type_ignores=[]),plan["previous"],"exec"))
def recovered(frame,marker,geometry,*,identity,physics_step):
    assert rigid_pose(frame,marker,geometry,identity=identity,physics_step=physics_step) is None
    pose=candidate(frame,marker,physics_step)
    if pose is None: return None
    a,r,c,l=pose
    prof=CALIBRATION["id8_opposite_edges"]
    anchor,basis=np.array(prof["anchor"]),np.array(prof["basis"])
    return dict(ids=[8],method="id8_cross_validated_edges",frame_id=frame.frame_id,checksum_sha256=frame.checksum_sha256,
        center_world_m=c.tolist(),rotation_object_to_world=r.tolist(),anchor_world_m=a.tolist(),anchor_object_m=l.tolist(),
        center_m=c.tolist(),rotation=r.tolist(),anchor_error_object_m=anchor.tolist(),basis_error_object=basis.tolist(),
        center_error_m=float(np.linalg.norm(anchor+basis@abs(l))),rotation_error_rad=float(2*np.arcsin(np.linalg.norm(basis)/(2*np.sqrt(2)))))
window=read(rt/"scripts/graduation/g1_t01_stop_window.json")
with device(Path("experiments/results/g1-visibility-pose-repair-20261124")):
    gate = LocalClearance(alloc["geometry"],asset,cal,calibration_sha256=alloc["calibration_sha256"],isolated_scene=True,depth_source=read(cal/"manifest.json")["depth_source"],optical_identity=identity)
    try:
        for i,row in enumerate(local["rows"],1):
            fid = row["frame_id"]
            frame = frame_from_row(raw,index[fid],episode,scene,alloc["geometry"])
            marker = markers[fid]["measurement"]
            assert marker["checksum"] == frame.checksum_sha256 == row["checksum_sha256"]
            if fid in passive:
                p = passive.pop(fid)
                skill,phase = p["label"].split("/")
                assert gate.observe_payload_frame(frame,marker,p["robot"],skill,phase)==p["evidence"]
            witnessed = row["physics_step"]==1640 and (row["skill"],row["phase"])==("LIFT","FEEDBACK")
            if witnessed:
                bank = gate.payload_gate.data["LIFT"]
                robot=row["robot"]
                assert row["target_xyz"]==window["target"] and all(robot[k]==v for k,v in window["robot"].items()) and all(robot["handoff"][k]==v for k,v in window["drive"].items())
                saved=bank["references"],bank["vectors"]
                bank["references"] = np.vstack((bank["references"],window["state"]))
                bank["vectors"] = tcp_directions(gate.motion,bank["references"])
            replace_pose=mode=="candidate" and (row["skill"],row["phase"],row["physics_step"])==("LIFT","FEEDBACK",2672)
            with patch("scripts.graduation.g1_complete_cv_clearance.rigid_pose",recovered) if replace_pose else nullcontext():
                result = gate.check(frame,marker,row["robot"],row["skill"],row["target_xyz"],_DOWNWARD,
                                phase="PRE" if row["phase"]=="STATIC_SELECTION" else row["phase"])
            archived = row["evidence"]
            if witnessed: bank["references"],bank["vectors"]=saved
            if not replace_pose:
                for field in ("depth","payload_observation","source_table_support","status","reason","known_volume_views","short_motion"):
                    assert result.get(field)==archived.get(field),(i,field)
            motion = result.get("short_motion") or {}
            if row["physics_step"] in (1640,2664,2672) or result["status"]!="CLEAR":
                selected.append(dict(step=row["physics_step"],phase=row["phase"],frame_id=fid,status=result["status"],
                    relation=(result.get("payload_observation") or {}).get("relation"),depth=result.get("depth"),reason=result["reason"],source_class=motion.get("registered_source_speed_class"),
                    limiting_pair=motion.get("limiting_pair"),gap_m=motion.get("minimum_gap_m"),reference=motion.get("reference")))
            if result["status"]!="CLEAR":
                break
    finally:
        gate.close()
assert not passive and i==len(local["rows"])
print(json.dumps(dict(label=label,mode=mode,processed=i,archived=len(local["rows"]),selected=selected)))
