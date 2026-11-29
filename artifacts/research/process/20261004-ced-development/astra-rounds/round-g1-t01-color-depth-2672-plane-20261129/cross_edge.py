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
from scripts.graduation.g1_complete_cv_handoff_optics import _fit_plane, _pixels, _rays
candidate_plan = read(Path(__file__).with_name("candidate-plan.json"))
for name,digest in candidate_plan["inputs"].items():
    assert sha(Path(name))==digest
results = []
for row in rows[-2:]:
    step=row["physics_step"]
    item=index[row["frame_id"]]
    frame=frame_from_row(raw,item,episode,scene,geo)
    marker=markers[frame.frame_id]["measurement"]
    tf=np.array(frame.camera_to_world).reshape(4,4)
    eye,axes=tf[:3,3],tf[:3,:3]
    depth=axial(frame)
    def cloud(uv):
        x,y=uv.T
        return eye+(_rays(uv,*frame.intrinsics)*depth[y,x,None])@axes.T
    local_points=cloud(_pixels(marker["by_id"]["8"]["ordered_corners_px"],frame.width,frame.height))
    strips={}
    def trace(fr,event,arg):
        if fr.f_code.co_name!="_opposite_edges": return None
        if event=="line" and linecache.getline(fr.f_code.co_filename,fr.f_lineno).strip()=="if usable.sum() < 4:":
            v=fr.f_locals
            xx,yy,sign=(v[k] for k in ("xx","yy","sign"))
            color=(v["fg"]-v["bg"]>22)&(v["last"]-v["first"]>9)
            inner1,inner2=depth[yy-sign,xx],depth[yy-2*sign,xx]
            outer1,outer2=depth[yy,xx],depth[yy+sign,xx]
            rising=(np.minimum(outer1,outer2)-np.maximum(inner1,inner2)>.006)
            hit=color & rising & (abs(inner1-inner2)<.004)
            ii,jj=np.nonzero(hit & (hit.sum(axis=1)==1)[:,None])
            uv=np.column_stack((xx[ii,jj],yy[ii,jj]-2*sign))
            strips[v["side"]]=(cloud(uv),xx,yy,color,inner1,inner2,outer1,outer2)
        return trace
    sys.settrace(trace)
    try: rigid_pose(frame,marker,geo,identity=identity,physics_step=step)
    finally: sys.settrace(None)
    tests=[]
    for side in (-1,1):
        train=strips[-side][0]
        _,xx,yy,color,i1,i2,o1,o2=strips[side]
        fit=_fit_plane(np.vstack((local_points,train))) if len(train)>=5 else None
        hits=0
        if fit:
            n,pivot,_=fit
            uv=np.column_stack((xx.ravel(),yy.ravel()))
            plane=(((pivot-eye)@n)/((_rays(uv,*frame.intrinsics)@axes.T)@n)).reshape(xx.shape)
            hit=color & (abs(i1-plane)<.004) & (abs(i2-plane)<.004) & (o1>plane+.006) & (o2>plane+.006)
            hits=int((hit.sum(axis=1)==1).sum())
        tests.append(dict(predicted_side=side,opposite_training_columns=len(train),held_out_columns=hits))
    results.append(dict(step=step,tests=tests,both_supported=all(r["held_out_columns"]>=5 for r in tests)))
print(json.dumps(results,indent=2))
