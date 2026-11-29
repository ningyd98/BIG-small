"""Replay archived owner streams, changing only the pre-fitted source support array."""
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

here = Path(__file__).resolve().parent
plan = json.loads((here/"plan.json").read_bytes())
if len(sys.argv) == 1:
    results = []
    for label,source in {plan["label"]:plan}.items():
        rt = Path(source["runtime"]).resolve()
        env = dict(os.environ, PYTHONPATH=os.pathsep.join(map(str,(rt,rt/"src"))),
                   MUJOCO_GL="egl",PYOPENGL_PLATFORM="egl",OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1")
        for mode in ("original","candidate"):
            output = subprocess.check_output([sys.executable,"-B",__file__,label,mode],env=env)
            results.append(json.loads(output))
    print(json.dumps(results,indent=2))
    sys.exit()

from scripts.graduation.dynamic_vision_score import frame_from_row
from scripts.graduation.g1_complete_cv_clearance import LocalClearance, _DOWNWARD
from scripts.graduation.g1_complete_cv_optical_identity import bind_allocation
from scripts.graduation.g1_complete_worker import native_reset_ids
from scripts.graduation.g1_visibility_trials import device
from scripts.graduation.perception_io import ROOT, read, pinned, sha

label,mode = sys.argv[1:]
for file,digest in plan["inputs"].items():
    assert sha(Path(file)) == digest
src = plan
assert ROOT == Path(src["runtime"]).resolve()
case = Path(src["case"])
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
packet = read(ROOT/"scripts/graduation/g1_t01_stop_window.json")
fitted = packet["fit"]
with device(Path("experiments/results/g1-visibility-pose-repair-20261124")):
    gate = LocalClearance(alloc["geometry"],asset,cal,calibration_sha256=alloc["calibration_sha256"],isolated_scene=True,optical_identity=identity)
    try:
        if mode in ("original","candidate"):
            key = fitted["speed_class"]
            original,count = gate.payload_gate.source_classes[key]
            new = np.asarray(fitted["unscaled_world_m"])*1.25+.0005
            assert fitted["parts"] == gate.motion.names and np.all(new>=original) and np.any(new>original)
            gate.payload_gate.source_classes[key] = (new,count)
        for i,row in enumerate(local["rows"],1):
            fid = row["frame_id"]
            frame = frame_from_row(raw,index[fid],episode,scene,alloc["geometry"])
            marker = markers[fid]["measurement"]
            assert marker["checksum"] == frame.checksum_sha256 == row["checksum_sha256"]
            if fid in passive:
                p = passive.pop(fid)
                skill,phase = p["label"].split("/")
                assert gate.observe_payload_frame(frame,marker,p["robot"],skill,phase)==p["evidence"]
            bank = gate.payload_gate.data["LIFT"]
            saved = bank["references"],bank["vectors"]
            if row["phase"]=="FEEDBACK" and row["skill"]=="LIFT" and (row["physics_step"]==1720 or (mode=="candidate" and row["physics_step"]==1736)):
                from scripts.graduation.g1_complete_cv_payload import tcp_directions
                bank["references"]=np.vstack((saved[0],packet["point"]["state"]))
                bank["vectors"]=tcp_directions(gate.motion,bank["references"])
            result = gate.check(frame,marker,row["robot"],row["skill"],row["target_xyz"],_DOWNWARD,
                                phase="PRE" if row["phase"]=="STATIC_SELECTION" else row["phase"])
            bank["references"],bank["vectors"]=saved
            archived = row["evidence"]
            for field in ("depth","payload_observation","source_table_support"):
                assert result.get(field)==archived.get(field)
            if mode=="original":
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
