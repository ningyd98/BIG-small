"""Diagnose three archived transport returns in the current camera coordinates."""
import base64
import gzip
import json
from pathlib import Path
import sys

import cv2
import mujoco
import numpy as np
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from scripts.graduation.g1_complete_cv_calibrate import BAND, axial
from scripts.graduation.g1_complete_cv_carried_surface import CarriedSurface
from scripts.graduation.g1_complete_cv_clearance import LocalClearance, depth_changes
from scripts.graduation.g1_complete_cv_geometry import visible_box
from scripts.graduation.g1_visibility_trials import device

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/"round-g1-same-episode-held-dwell-20261129"))
from run import dense,identity_for,read,sha
p=read(here/"plan.json")
for name,digest in p["inputs"].items():
    assert sha(Path(name))==digest,name
root=Path(p["raw"])
seal=read(root/"seal.json")
def bound(name):
    key="g1-lift-grid-04/"+name
    assert sha(root/key)==seal[key]
    return root/key
rows=read(bound("rgbd-index.json"))["rows"]
checks=read(bound("actual-gates.json"))["checks"]
labels=read(bound("offline-physics.json"))["frame_labels"]
reset=read(bound("native-resets.json"))[-1]
identity,g=identity_for(reset["parameters"]["requested"]["scenario_id"],reset["episode_id"])
measure,_=dense.native_marker(dense.SOURCE)
asset=Path(p["asset"])
results=[]
with device(Path("experiments/results/g1-visibility-pose-repair-20261124")):
    cert=LocalClearance(g,asset,dense.ROOT/dense.PRIVATE/"calibration-gpu-01",
        calibration_sha256=identity.calibration_sha256,isolated_scene=True,optical_identity=identity)
    scene=CarriedSurface(asset)
    try:
        for samples in [4,0]:
            if not samples:
                scene.renderer.close()
                scene.model.vis.quality.offsamples=0
                scene.renderer=mujoco.Renderer(scene.model,height=240,width=320)
            assert scene.renderer._mjr_context.offSamples==samples
            for tick in p["ticks"]:
                row,lab,gate=next((r,l,c) for r,l,c in zip(rows,labels,checks,strict=True) if c["step"]==tick)
                enc=row["robot"]
                f=bound(row["file"]);assert sha(f)==row["file_sha256"]
                im=RGBDObservation.model_validate_json(gzip.decompress(f.read_bytes()))
                assert im.frame_id==lab["frame_id"]==enc["frame_id"]==gate["frame_id"]
                assert im.episode_id==reset["episode_id"] and im.checksum_sha256==gate["checksum"]==lab["checksum_sha256"]==enc["checksum_sha256"]
                assert tick==enc["physics_step"]==lab["physics_step"] and im.sim_time_s==enc["camera_encoder_sim_time_s"]
                obs=gate["verdict"]["payload_observation"];pose=obs["pose"]
                assert obs["relation"]=="held" and pose["checksum_sha256"]==im.checksum_sha256
                assert gate["verdict"]["depth"]["unmatched_pixels_uv"]==([] if tick==2360 else p["uv"])
                marker=measure(im,g)
                z=axial(im); near,_=depth_changes(z,cert.reference,BAND)
                tol=2*BAND+cert.pixel_extent*float(z[near].max())
                measured_rgb=cv2.imdecode(np.frombuffer(base64.b64decode(im.rgb_png_base64),np.uint8),1)[:,:,::-1]
                for kind,c,r in [('marker',marker['object_center_world_m'],np.reshape(marker['rotation_object_to_world'],(3,3))),
                                  ('certified',pose['center_m'],pose['rotation']),('physical',lab['center_m'],lab['rotation'])]:
                    rgb,depth=scene.project(c,r,enc['camera_joint_positions_rad'],enc['camera_finger_positions_m'])
                    if kind=='physical' and samples==4: assert np.array_equal(rgb,measured_rgb)
                    pixels=[]
                    for u,v in p['uv']:
                        value=float(z[v,u]);point=cert.eye+cert.rays[v,u]*value
                        scores=[]
                        for box in cert.model.object:
                            b=box.placed(np.array(c),np.array(r));local=(point-b.c)@b.r;eye=(cert.eye-b.c)@b.r
                            faces=np.flatnonzero(abs(eye)>b.h)
                            if not len(faces):continue
                            distance=abs(local*np.sign(eye)-b.h)
                            axis=int(faces[np.argmin(distance[faces])])
                            score=tol-max(max(abs(local)-b.h),distance[axis])
                            assert bool(visible_box(point[None],cert.eye,b,tol)[0])==(score>=0)
                            scores.append((float(score)*1000,b.name,axis))
                        rays=[]
                        for y in range(v-1,v+2):
                            for x in range(u-1,u+2):
                                direction=cert.rays[y,x]; norm=np.linalg.norm(direction)
                                geom=np.array([-1],np.int32)
                                dist=mujoco.mj_ray(scene.model,scene.data,cert.eye.copy(),direction/norm,mujoco.MjvOption().geomgroup,1,-1,geom)
                                assert dist>0
                                rays.append((scene.model.geom(int(geom[0])).name,float(1000*dist/norm)))
                        pixels.append(dict(uv=[u,v],near=bool(near[v,u]),measured_mm=value*1000,reference_mm=float(depth[v,u])*1000,
                           visible_box=max(scores),center_ray=rays[4],ray_neighbors=[x[0] for x in rays],
                           rgb=measured_rgb[v,u].tolist(),rgb_reference=rgb[v,u].tolist()))
                    results.append(dict(tick=tick,samples=samples,pose=kind,tolerance_mm=tol*1000,pixels=pixels))
    finally:
        scene.close();cert.close()
print(json.dumps(results,indent=2))
