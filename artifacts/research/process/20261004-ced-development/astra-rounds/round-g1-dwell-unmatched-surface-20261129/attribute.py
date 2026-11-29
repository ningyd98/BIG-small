"""Freeze optical predictions, then compare the same rejected rays with physical labels."""
import argparse
import base64
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import cv2
import mujoco
import numpy as np
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from scripts.graduation.g1_complete_cv_calibrate import axial,BAND
from scripts.graduation.g1_complete_cv_carried_surface import CarriedSurface
from scripts.graduation.g1_complete_cv_handoff_optics import rigid_pose
from scripts.graduation.g1_visibility_trials import device

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"round-g1-same-episode-held-dwell-20261129"))
from run import dense,identity_for,read,sha

OUT=Path("cache/research/raw/20261129-g1-dwell-unmatched-surface-01")


def write(path,data):
    with path.open("x") as f:
        json.dump(data,f,sort_keys=True,allow_nan=False)


def cast(renderer,frame,u,v):
    tf=np.reshape(frame.camera_to_world,(4,4))
    fx,fy,cx,cy=frame.intrinsics
    ray=tf[:3,:3]@np.array([(u-cx)/fx,(v-cy)/fy,1.])
    norm=np.linalg.norm(ray)
    geom=np.array([-1],dtype=np.int32)
    distance=mujoco.mj_ray(renderer.model,renderer.data,tf[:3,3].copy(),ray/norm,
                           mujoco.MjvOption().geomgroup,1,-1,geom)
    if distance<0:
        return None,None
    return renderer.model.geom(int(geom[0])).name,float(distance/norm)


def run(role,prior_digest=None):
    plan=read(HERE/"plan.json")
    assert subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()==plan["baseline"]
    for name,digest in plan["inputs"].items():
        assert sha(Path(name))==digest,name
    raw=Path(plan["raw"])
    seal=read(raw/"seal.json")
    items=read(Path(plan["catalog"]))["rejected_pixels"]
    assert len(items)==36 and sum(len(i["uv"]) for i in items)==68
    if role=="optical":
        OUT.mkdir(exist_ok=False)
    else:
        assert sha(OUT/"optical.json")==prior_digest
    measure,_=dense.native_marker(dense.SOURCE)
    rows=[]
    with device(Path("experiments/results/g1-visibility-pose-repair-20261124")):
        asset=next(Path(n) for n in plan["inputs"] if n.endswith("end_wings_v1.xml"))
        renderer=CarriedSurface(asset,defer_projection=True)
        try:
            for item in items:
                slot,t=item["slot"],item["step"]
                folder=raw/("g1-lift-grid-"+slot)
                def pinned(path):
                    assert sha(path)==seal[str(path.relative_to(raw))]
                    return path
                index=read(pinned(folder/"rgbd-index.json"))
                row,=[r for r in index["rows"] if r["robot"]["physics_step"]==t and r["phase"]==item["stage"]]
                m=row["robot"]
                path=pinned(folder/row["file"])
                assert sha(path)==row["file_sha256"]
                frame=RGBDObservation.model_validate_json(gzip.decompress(path.read_bytes()))
                assert (m["frame_id"],m["checksum_sha256"],m["camera_encoder_sim_time_s"])==(
                    frame.frame_id,frame.checksum_sha256,frame.sim_time_s)
                depth=axial(frame)
                actual=cv2.imdecode(np.frombuffer(base64.b64decode(frame.rgb_png_base64),np.uint8),1)[:,:,::-1]
                if role=="optical":
                    reset=read(pinned(folder/"native-resets.json"))[-1]
                    identity,g=identity_for(reset["parameters"]["requested"]["scenario_id"],reset["episode_id"])
                    marker=measure(frame,g)
                    pose=rigid_pose(frame,marker,g,identity=identity,physics_step=t)
                    assert pose and not rigid_pose(frame,marker,g,identity=identity,physics_step=t+8)
                    c,r=pose["center_m"],pose["rotation"]
                else:
                    labels=read(pinned(folder/"offline-physics.json"))["frame_labels"]
                    label,=[l for l in labels if l["frame_id"]==frame.frame_id]
                    assert label["checksum_sha256"]==frame.checksum_sha256 and label["physics_step"]==t
                    c,r=label["center_m"],label["rotation"]
                rgb,z=renderer.project(c,r,m["camera_joint_positions_rad"],m["camera_finger_positions_m"])
                diffs=int(np.any(rgb!=actual,axis=2).sum())
                for u,v in item["uv"]:
                    names=[]
                    for y in range(v-1,v+2):
                        for x in range(u-1,u+2):
                            name,dist=cast(renderer,frame,x,y)
                            names.append(name)
                            if x==u and y==v:
                                center_dist=dist
                    record=dict(slot=slot,step=t,phase=item["stage"],uv=[u,v],image=frame.frame_id,
                       measured_m=float(depth[v,u]),rendered_m=float(z[v,u]),ray_m=center_dist,geom=names[4],
                       patch_geom=names,full_rgb_pixel_differences=diffs,
                       patch_depth_span_mm=1000*float(np.ptp(z[v-1:v+2,u-1:u+2])))
                    if role=="optical":
                        eligible,_=renderer._face_geometry((u,v),frame,pose)
                        record["eligible_patch_rays"]=int(eligible.sum())
                    rows.append(record)
        finally:
            renderer.close()
    write(OUT/(role+".json"),rows)


if __name__=="__main__":
    args=argparse.ArgumentParser()
    args.add_argument("role",choices=["optical","truth"])
    args.add_argument("sha256",nargs="?")
    arg=args.parse_args()
    run(arg.role,arg.sha256)
