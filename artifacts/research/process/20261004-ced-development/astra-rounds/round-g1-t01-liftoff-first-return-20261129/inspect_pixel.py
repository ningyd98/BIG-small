"""Compare the original optical owner tests and first visible geometry on two shutter states."""
import importlib.util
import itertools
import json
import sys
from pathlib import Path

import mujoco
import numpy as np

here=Path(__file__).resolve().parent
plan=json.loads((here/"plan.json").read_bytes())
rt=Path(plan["runtime"]).resolve()
sys.path[:0]=[str(rt),str(rt/"src")]
from scripts.graduation.dynamic_vision_score import frame_from_row
from scripts.graduation.g1_complete_cv_calibrate import BAND,axial
from scripts.graduation.g1_complete_cv_clearance import RobotDepthReference,depth_changes,robot_raster_matches
from scripts.graduation.g1_visibility_trials import device
from scripts.graduation.perception_io import pinned,read,sha,write

for name,digest in plan["inputs"].items():
    assert sha(Path(name))==digest
case=Path(plan["case"]); raw=case/"instance"; out=Path(plan["out"])
receipt=read(raw/"receipt.json")
a=pinned(case/"allocation.json",receipt["allocation_sha256"])
seal=pinned(raw/"acquisition-seal.json",receipt["capture_sha256"])
ls=read(raw/"local-clearance-seal.json")
assert ls["acquisition_seal_sha256"]==receipt["capture_sha256"]
rows=pinned(raw/"local-clearance.json",ls["local_clearance_sha256"])["rows"]
truth=pinned(raw/"offline-truth.json",seal["truth_sha256"])["samples"]
idx=pinned(raw/"pixel-index.json",seal["index_sha256"])
asset=rt/a["case"]["asset_path"]
assert sha(asset)==a["asset_sha256"]
cal=Path(a["calibration_directory"])
m=pinned(cal/"manifest.json",a["calibration_sha256"])["maps"]["table"]
assert sha(cal/m["depth_file"])==m["depth_sha256"]
empty=np.load(cal/m["depth_file"],allow_pickle=False)
geometry=a["geometry"]
camera=geometry["camera"]
sources={}
for k in (1776,1784):
    item,=[f for f in idx["frames"] if f["physics_step"]==k and f["label"]=="LIFT/feedback"]
    row,=[r for r in rows if r["frame_id"]==item["frame_id"] and r["phase"]=="FEEDBACK"]
    frame=frame_from_row(raw,item,idx["episode"],idx["scene"],geometry)
    robot=row["robot"]
    assert robot["checksum_sha256"]==row["checksum_sha256"]==frame.checksum_sha256
    assert robot["camera_encoder_sim_time_s"]==frame.sim_time_s==truth[k]["sim_time_s"]
    assert truth[k]["episode_id"]==frame.episode_id
    sources[k]=(row,frame,item)
if sys.argv[1]=="project":
    with device(Path("experiments/results/g1-visibility-pose-repair-20261124")):
        out.mkdir()
        reference=RobotDepthReference(asset,320,240)
        entries={}
        try:
            for k,(row,frame,item) in sources.items():
                robot=row["robot"]
                arr=reference.project(robot["camera_joint_positions_rad"],robot["camera_finger_positions_m"])
                path=out/f"{k}.npy"
                np.save(path,arr,allow_pickle=False)
                entries[str(k)]=dict(sha256=sha(path),frame=item["file_sha256"])
        finally:
            reference.close()
        write(out/"seal.json",entries)
    sys.exit()
assert sys.argv[1]=="read"
spec=importlib.util.spec_from_file_location("frozen_rays",plan["ray_helper"])
rays=importlib.util.module_from_spec(spec)
spec.loader.exec_module(rays)
model=mujoco.MjModel.from_xml_path(str(asset))
records=[]
for k,(row,frame,item) in sources.items():
    ref=out/f"{k}.npy"
    assert read(out/"seal.json")[str(k)]==dict(sha256=sha(ref),frame=item["file_sha256"])
    pred=np.load(ref,allow_pickle=False)
    depth=axial(frame)
    mask=np.frombuffer(frame.valid_mask_bytes(),np.uint8).reshape(depth.shape)>0
    near,lost=depth_changes(depth,empty,BAND)
    explained=robot_raster_matches(depth,pred,empty,BAND)
    evidence=row["evidence"]["depth"]
    assert near.sum()==evidence["nearer_returns"] and lost.sum()==evidence["lost_or_farther_static"]
    assert evidence["unmatched_pixels_uv"]==([[187,120]] if k==1784 else [])
    data,opt=rays.restore(model,dict(robot=row["robot"],physical=truth[k],time_s=frame.sim_time_s),camera)
    quat=np.empty(4);mujoco.mju_mat2Quat(quat,data.site("tcp").xmat)
    assert np.allclose(quat,row["robot"]["tcp_quaternion_wxyz"],rtol=0,atol=1e-9)
    assert np.linalg.norm(data.site("tcp").xpos-row["robot"]["tcp_position_m"])<1e-9
    pixels=[]
    for u,v in ((187,120),(186,120),(188,120),(187,119),(187,121)):
        hits=[]
        for du,dv in [(0,0),*itertools.product((-.375,-.125,.125,.375),repeat=2)]:
            ray=rays.original_ray((u+du,v+dv),opt,camera)
            hits.append(rays.first_return(model,data,opt[:3,3].copy(),ray,mujoco.MjvOption().geomgroup))
        pixels.append(dict(uv=[u,v],valid=bool(mask[v,u]),near=bool(near[v,u]),depth_m=float(depth[v,u]),
            empty_m=float(empty[v,u]),robot_m=float(pred[v,u]),robot_match=bool(explained[v,u]),center=hits[0],
            grid={g:[h["axial_m"] for h in hits[1:] if h["geom"]==g] for g in sorted(set(h["geom"] for h in hits[1:]))}))
    records.append(dict(step=k,frame=item["frame_id"],file_sha256=item["file_sha256"],status=row["status"],
        unknown=evidence["unmatched_pixels_uv"],near_count=int(near.sum()),pixels=pixels))
print(json.dumps(records,indent=2))
