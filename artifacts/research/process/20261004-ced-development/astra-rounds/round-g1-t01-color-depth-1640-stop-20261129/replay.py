"""Replay archived owner streams, changing only the pre-fitted source support array."""
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

here = Path(__file__).resolve().parent
plan = json.loads((here/"plan.json").read_bytes())
optical = json.loads((here/"optical-plan.json").read_bytes())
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
label = "train-t01-color-depth-entry-01"
for file,digest in (plan["inputs"] | optical["inputs"]).items():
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
mechanical = read(here/"result.public.json")
for branch in mechanical["branches"]:
    assert min(branch["min_source_world_margin_mm"],branch["min_hand_relative_margin_mm"]) >= 0
    assert not branch["extra_pairs"] and all(branch["missing_contacts"][f]==0 for f in ("left_finger_geom","right_finger_geom"))
out = Path(plan["output"])
row = pinned(out/"1640/trajectory.json",mechanical["source"]["1640/trajectory.json"])["rows"][0]
assert row["step"] == 1640
from scripts.graduation.g1_complete_cv_payload import state_features, tcp_directions
with device(Path("experiments/results/g1-visibility-pose-repair-20261124")):
    gate = LocalClearance(alloc["geometry"],asset,cal,calibration_sha256=alloc["calibration_sha256"],isolated_scene=True,depth_source=read(cal/"manifest.json")["depth_source"],optical_identity=identity)
    try:
        q,dq,ctrl,c,rot = (np.asarray(row[k]) for k in ("q","dq","applied_ctrl","center","rotation"))
        point = state_features(gate.motion,q[None],dq[None],ctrl[None],c[None],rot.reshape(1,3,3))[0].round(7)
        for i,row in enumerate(local["rows"],1):
            fid = row["frame_id"]
            frame = frame_from_row(raw,index[fid],episode,scene,alloc["geometry"])
            marker = markers[fid]["measurement"]
            assert marker["checksum"] == frame.checksum_sha256 == row["checksum_sha256"]
            if fid in passive:
                p = passive.pop(fid)
                skill,phase = p["label"].split("/")
                assert gate.observe_payload_frame(frame,marker,p["robot"],skill,phase)==p["evidence"]
            witnessed = mode=="candidate" and row["physics_step"]==1640 and (row["skill"],row["phase"])==("LIFT","FEEDBACK")
            if witnessed:
                bank = gate.payload_gate.data["LIFT"]
                bank["references"] = np.vstack((bank["references"],point))
                bank["vectors"] = tcp_directions(gate.motion,bank["references"])
            result = gate.check(frame,marker,row["robot"],row["skill"],row["target_xyz"],_DOWNWARD,
                                phase="PRE" if row["phase"]=="STATIC_SELECTION" else row["phase"])
            archived = row["evidence"]
            for field in ("depth","payload_observation","source_table_support"):
                assert result.get(field)==archived.get(field)
            if not witnessed:
                for field in ("status","reason","known_volume_views","short_motion"):
                    assert result.get(field)==archived.get(field),(i,field)
            motion = result.get("short_motion") or {}
            if row["skill"]=="LIFT" or result["status"]!="CLEAR":
                selected.append(dict(step=row["physics_step"],phase=row["phase"],frame_id=fid,status=result["status"],
                    reason=result["reason"],source_class=motion.get("registered_source_speed_class"),
                    limiting_pair=motion.get("limiting_pair"),gap_m=motion.get("minimum_gap_m"),reference=motion.get("reference")))
            if result["status"]!="CLEAR":
                break
    finally:
        gate.close()
if mode=="original":
    assert not passive and i==len(local["rows"])
print(json.dumps(dict(label=label,mode=mode,processed=i,archived=len(local["rows"]),selected=selected)))
