"""Observe the actual pose qualification returns on two archived native frames."""
import base64
import hashlib
import json
import linecache
import sys
from pathlib import Path

import cv2
import numpy as np

plan = json.loads(Path(__file__).with_name("plan.json").read_bytes())
rt = Path(plan["runtime"]).resolve()
for path, expected in plan["inputs"].items():
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == expected
sys.path[:0] = [str(rt),str(rt/"src")]
from scripts.graduation.dynamic_vision_score import frame_from_row
from scripts.graduation.g1_clearance_score import verify_generation
from scripts.graduation.g1_complete_cv_optical_identity import bind_allocation
from scripts.graduation.g1_complete_cv_payload_observation import axial, frozen_red_geometry, red_face_pose, _certify
from scripts.graduation.g1_complete_cv_handoff_optics import rigid_pose
from scripts.graduation.g1_complete_worker import native_reset_ids
from scripts.graduation.g1_formal_runtime import bind_scene
from scripts.graduation.g1_dual_observer import measure_frame
from scripts.graduation.perception_io import pinned, read, sha

case = Path(plan["case"])
raw = case/"instance"
receipt = read(raw/"receipt.json")
alloc = pinned(case/"allocation.json",receipt["allocation_sha256"])
verify_generation(rt,alloc["runtime_build_sha256"])
geo = alloc["geometry"]
asset = rt/geo["asset_path"]
seal = pinned(raw/"acquisition-seal.json",receipt["capture_sha256"])
local = read(raw/"local-clearance-seal.json")
vis = read(raw/"online-vision-seal.json")
assert local["acquisition_seal_sha256"] == vis["acquisition_sha256"] == receipt["capture_sha256"]
rows = pinned(raw/"local-clearance.json",local["local_clearance_sha256"])["rows"]
markers = pinned(raw/"online-vision.json",vis["online_vision_sha256"])["frames"]
index = {f["frame_id"]:f for f in pinned(raw/"pixel-index.json",seal["index_sha256"])["frames"]}
scene,episode = native_reset_ids(pinned(raw/"reset-observed.json",receipt["reset_sha256"]),alloc["case"]["scene_id"],receipt["physical_reset"]["episode_id"])
identity = bind_allocation((case/"allocation.json").read_bytes(),allocation_sha256=receipt["allocation_sha256"],
    generation_sha256=sha(rt/"runtime-build.json"),calibration_sha256=alloc["calibration_sha256"],
    asset_sha256=sha(asset),reset_scene_id=scene,reset_episode_id=episode)
fitter = frozen_red_geometry(rt,asset)
result = []
for row in rows[-2:]:
    step = row["physics_step"]
    item = index[row["frame_id"]]
    frame = frame_from_row(raw,item,episode,scene,geo)
    with bind_scene(scene):
        marker = measure_frame(frame,geo)
    assert json.loads(json.dumps(marker,allow_nan=False)) == markers[frame.frame_id]["measurement"]
    assert identity.matches(frame,marker,geo,step)
    depth = axial(frame)
    rgb = cv2.imdecode(np.frombuffer(base64.b64decode(frame.rgb_png_base64),np.uint8),cv2.IMREAD_COLOR)[:,:,::-1]
    events = []
    def observe(fr,event,value):
        if event!="return" or fr.f_code.co_name not in {"_opposite_edges","_fit_plane","measured_pose","rigid_pose","red_face_pose","refine","_certify"}:
            return
        fn = Path(fr.f_code.co_filename)
        if not fn.is_relative_to(rt):
            return
        vals = fr.f_locals
        info = dict(function=fr.f_code.co_name,line=fr.f_lineno,source=fn.name,
                    statement=linecache.getline(str(fn),fr.f_lineno).strip(),method=value.get("method") if isinstance(value,dict) else None)
        for k in ("span","footprint","best"):
            if k in vals: info[k]=np.asarray(vals[k]).tolist()
        for k in ("top","visible","printed","accepted"):
            if k in vals: info[k+"_count"]=int(np.asarray(vals[k]).sum())
        if "near" in vals and np.ndim(vals["near"])==2 and len(vals["near"]):
            n=vals["near"]; info.update(near_count=len(n),yaw_range_deg=np.rad2deg([n[:,0].min(),n[:,0].max()]).tolist(),xy_abs_max_mm=(1000*abs(n[:,1:]).max(axis=0)).tolist())
        if "top_res" in vals:
            v=abs(vals["top_res"]);info.update(top_res_p90_mm=1000*np.quantile(v,.9),top_res_max_mm=1000*v.max())
        if fr.f_code.co_name == "_opposite_edges" and "edge_counts" in vals:
            info["edge_columns_by_side"] = vals["edge_counts"]
            ink = [float(m[0]) for m in vals["metric"] if m[3]]
            info.update(ink_columns=len(ink),ink_span_mm=1000*float(np.ptp(ink)) if ink else None)
        events.append(info)
    side_rows = {}
    def trace_side(fr,event,arg):
        if fr.f_code.co_name != "_opposite_edges":
            return None
        if event == "line" and linecache.getline(fr.f_code.co_filename,fr.f_lineno).strip() == "if usable.sum() < 4:":
            v = fr.f_locals
            yy,xx,sign,plane = (v[k] for k in ("yy","xx","sign","plane"))
            inside = (abs(depth[yy-sign,xx]-plane)<.004) & (abs(depth[yy-2*sign,xx]-plane)<.004)
            outside = (depth[yy,xx]>plane+.006) & (depth[yy+sign,xx]>plane+.006)
            color = (v["fg"]-v["bg"]>22) & (v["last"]-v["first"]>9)
            assert np.array_equal(inside & outside & color,v["match"])
            side_rows[int(v["side"])]=dict(inside_and_outside=int((inside & outside).any(axis=1).sum()),
                contrast=int(color.any(axis=1).sum()),unique_joint=int(v["usable"].sum()),columns=xx.shape[0])
        return trace_side
    sys.settrace(trace_side)
    sys.setprofile(observe)
    try:
        pose = rigid_pose(frame,marker,geo,identity=identity,physics_step=step)
        raw_pose,face = red_face_pose(frame,marker,geo,rgb,depth,pose)
        if pose is None and raw_pose is not None:
            fit = fitter.refine(frame,raw_pose,rgb,depth)
            if fit is not None: pose = _certify(dict(raw_pose,**fit,method=fit["fit_evidence"]["method"]))
    finally:
        sys.setprofile(None)
        sys.settrace(None)
    assert pose == row["evidence"]["payload_observation"]["pose"]
    result.append(dict(step=step,file_sha256=item["file_sha256"],usable_ids=marker["usable_ids"],relation=row["evidence"]["payload_observation"]["relation"],pose_method=pose and pose["method"],edge_predicates=side_rows,events=events))
assert [r["step"] for r in result] == [2664,2672]
print(json.dumps(result,indent=2))
