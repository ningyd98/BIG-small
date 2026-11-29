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
truth = pinned(raw/"offline-truth.json",seal["truth_sha256"])["samples"]
prior = read(next(Path(k) for k in plan["inputs"] if "2672-pose" in k and k.endswith("result.public.json")))
results = []
for row,baseline in zip(rows[-2:],prior,strict=True):
    step=row["physics_step"]
    assert step==baseline["step"]
    item=index[row["frame_id"]]
    frame=frame_from_row(raw,item,episode,scene,geo)
    t=truth[step]
    assert t["episode_id"]==episode and t["physics_step"]==step and abs(t["sim_time_s"]-frame.sim_time_s)<1e-8
    center=np.array(t["object_geom_position_m"])
    rotation=np.array(t["object_geom_rotation_row_major"]).reshape(3,3)
    truth_normal=rotation[:,2]
    centers={key:center+rotation@np.array(v["object_T_marker"]).reshape(4,4)[:3,3]
             for key,v in geo["development_dual"]["markers"].items()}
    eye=np.array(frame.camera_to_world).reshape(4,4)[:3,3]
    axes=np.array(frame.camera_to_world).reshape(4,4)[:3,:3]
    fx,fy,cx,cy=frame.intrinsics
    depth=axial(frame)
    marker=markers[frame.frame_id]["measurement"]
    sides={}
    biases={}
    def trace(fr,event,arg):
        if fr.f_code.co_name!="_opposite_edges": return None
        if event!="line" or linecache.getline(fr.f_code.co_filename,fr.f_lineno).strip()!="if usable.sum() < 4:": return trace
        v=fr.f_locals
        xx,yy,sign,normal,pivot,plane=(v[k] for k in ("xx","yy","sign","normal","pivot","plane"))
        rays=np.stack(((xx-cx)/fx,(yy-cy)/fy,np.ones_like(xx)),axis=-1)@axes.T
        exact=((centers["7"]-eye)@truth_normal)/(rays@truth_normal)
        color=(v["fg"]-v["bg"]>22)&(v["last"]-v["first"]>9)
        def inspect(pred):
            inside=(abs(depth[yy-sign,xx]-pred)<.004)&(abs(depth[yy-2*sign,xx]-pred)<.004)
            outside=(depth[yy,xx]>pred+.006)&(depth[yy+sign,xx]>pred+.006)
            return dict(depth_columns=int((inside&outside).any(axis=1).sum()),
                        unique_joint=int(((inside&outside&color).sum(axis=1)==1).sum()))
        side=str(v["side"])
        jump=np.minimum(depth[yy,xx],depth[yy+sign,xx])-np.maximum(depth[yy-sign,xx],depth[yy-2*sign,xx])
        sides[side]=dict(measured=inspect(plane),truth_plane=inspect(exact),color_columns=int(color.any(axis=1).sum()),
                         median_depth_jump_at_color_candidates_mm=float(1000*np.median(jump[color])))
        assert sides[side]["measured"]["unique_joint"]==baseline["edge_predicates"][side]["unique_joint"]
        for code,pos in centers.items():
            ray=(pos-eye)/((pos-eye)@axes[:,2])
            biases[code]=float(1000*(((pivot-eye)@normal)/(ray@normal)-(pos-eye)@axes[:,2]))
        biases["normal_error_deg"]=float(np.degrees(np.arccos(np.clip(normal@truth_normal,-1,1))))
        return trace
    sys.settrace(trace)
    try: actual=rigid_pose(frame,marker,geo,identity=identity,physics_step=step)
    finally: sys.settrace(None)
    assert set(sides)=={"-1","1"} and (actual and actual["method"])==baseline["pose_method"]
    results.append(dict(step=step,file_sha256=item["file_sha256"],center=center.tolist(),normal=truth_normal.tolist(),
                        predicted_minus_true_axis_depth_mm={k:biases[k] for k in centers},
                        local_plane_normal_error_deg=biases["normal_error_deg"],sides=sides))
motion_mm=1000*np.linalg.norm(np.subtract(results[1]["center"],results[0]["center"]))
tilt_deg=np.degrees(np.arccos(np.clip(np.dot(results[0]["normal"],results[1]["normal"]),-1,1)))
print(json.dumps(dict(frames=results,object_translation_mm=motion_mm,object_normal_change_deg=tilt_deg),indent=2))
