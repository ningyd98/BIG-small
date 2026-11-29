"""Replay archived owner streams, changing only the pre-fitted source support array."""
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

here = Path(__file__).resolve().parent
plan = json.loads((here/"plan.json").read_bytes())

import cProfile, pstats
profiler=cProfile.Profile()
root=Path("experiments/results/g1-complete-cv-repair-20261125")
generation=json.loads((root/"batches"/plan["label"]/"cvfix-t01/allocation.json").read_bytes())["runtime_build_sha256"]
rt=(root/"builds"/generation/"runtime-source").resolve()
sys.path[:0] = [str(rt),str(rt/"src")]
from scripts.graduation.dynamic_vision_score import frame_from_row
from scripts.graduation.g1_complete_cv_clearance import LocalClearance, _DOWNWARD
from scripts.graduation.g1_complete_cv_optical_identity import bind_allocation
from scripts.graduation.g1_complete_worker import native_reset_ids
from scripts.graduation.g1_visibility_trials import device
from scripts.graduation.perception_io import ROOT, read, pinned, sha

mode=sys.argv[1]
assert mode in ("profile","optimized")
label=Path(plan["case"]).parent.name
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
    generation_sha256=alloc["runtime_build_sha256"],calibration_sha256=sha(cal/"manifest.json"),
    asset_sha256=sha(asset),reset_scene_id=scene,reset_episode_id=episode)
passive = {x["frame_id"]:x for x in local["passive_payload_samples"]}
selected = []
from scripts.graduation.g1_complete_cv_calibrate import frame_depth_scope
from contextlib import nullcontext
from unittest.mock import patch
from scripts.graduation.g1_t01_cross_edge import recovered
from scripts.graduation.g1_complete_cv_payload import tcp_directions
window=read(rt/"scripts/graduation/g1_t01_stop_window.json")
edge=read(rt/"scripts/graduation/g1_t01_cross_edge_packet.json")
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
            replace_pose=(row["skill"],row["phase"],row["physics_step"])==("LIFT","FEEDBACK",2672)
            if replace_pose:
                assert row["target_xyz"] == edge["target"] and all(row["robot"][k] == v for k,v in edge["robot"].items())
            lift = row["skill"]=="LIFT" and row["phase"]=="FEEDBACK"
            if lift: profiler.enable()
            try:
                with frame_depth_scope(frame), patch("scripts.graduation.g1_complete_cv_clearance.rigid_pose",recovered) if replace_pose else nullcontext():
                    result=gate.check(frame,marker,row["robot"],row["skill"],row["target_xyz"],_DOWNWARD,phase="PRE" if row["phase"]=="STATIC_SELECTION" else row["phase"])
            finally:
                if lift: profiler.disable()
            archived=row["evidence"]
            if witnessed: bank["references"],bank["vectors"]=saved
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
stats=pstats.Stats(profiler)
def rank(column):
    ranked=sorted(stats.stats.items(),key=lambda item:item[1][column],reverse=True)[:40]
    return [dict(file=Path(k[0]).name,line=k[1],name=k[2],calls=v[1],self_s=v[2],total_s=v[3]) for k,v in ranked]
print(json.dumps(dict(label=label,rows=i,feedback=sum(r["skill"]=="LIFT" and r["phase"]=="FEEDBACK" for r in local["rows"]),
    by_self=rank(2),by_cumulative=rank(3)),indent=2))
