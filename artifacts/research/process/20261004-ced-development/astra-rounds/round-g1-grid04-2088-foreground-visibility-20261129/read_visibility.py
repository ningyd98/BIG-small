"""Compare original sampling of registered foreground optical controls at a sealed pose."""
import base64
import gzip
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import cv2
import mujoco
import numpy as np
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from scripts.graduation.g1_complete_cv_calibrate import axial
from scripts.graduation.g1_complete_cv_carried_surface import CarriedSurface
from scripts.graduation.g1_visibility_trials import device


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


p=read(Path(__file__).with_name("plan.json"))
for name,h in p["inputs"].items():
    assert sha(Path(name))==h,name
root=Path(p["raw"])
seal=read(root/"seal.json")
def bound(name):
    key="g1-lift-grid-04/"+name
    assert sha(root/key)==seal[key]
    return root/key

g=read(bound("actual-gates.json"))["checks"][-1]
points=g["verdict"]["depth"]["unmatched_pixels_uv"]
assert g["step"]==2088 and g["phase"]=="DWELL" and points==[[171,122],[171,123],[171,124]]
row,=[r for r in read(bound("rgbd-index.json"))["rows"] if r["robot"]["frame_id"]==g["frame_id"]]
lab,=[r for r in read(bound("offline-physics.json"))["frame_labels"] if r["frame_id"]==g["frame_id"]]
f=bound(row["file"])
assert sha(f)==row["file_sha256"]
im=RGBDObservation.model_validate_json(gzip.decompress(f.read_bytes()))
enc=row["robot"]
assert im.frame_id==g["frame_id"] and im.checksum_sha256==g["checksum"]==lab["checksum_sha256"]==enc["checksum_sha256"]
assert enc["physics_step"]==lab["physics_step"]==g["step"] and im.sim_time_s==enc["camera_encoder_sim_time_s"]
actual=cv2.imdecode(np.frombuffer(base64.b64decode(im.rgb_png_base64),dtype=np.uint8),1)[:,:,::-1]
z=axial(im)
tf=np.asarray(im.camera_to_world).reshape(4,4)
fx,fy,cx,cy=im.intrinsics
def ray(u,v):
    return tf[:3,:3]@np.array([(u-cx)/fx,(v-cy)/fy,1.])
def numbers(x):
    return " ".join(format(t,".17g") for t in x)
quat=np.empty(4)
mujoco.mju_mat2Quat(quat,tf[:3,:3].flatten())
color=ET.parse(p["asset"]).find(".//geom[@name='object_geom']").get("rgba")
out=[]
with device(Path("experiments/results/g1-visibility-pose-repair-20261124")):
    for control in p["controls"]:
        fixture=None
        u,v=control.get("uv",[171,123])
        if "width_mm" in control:
            pos=tf[:3,3]+1.2*ray(u,v)
            half=control["width_mm"]/2000
            fixture=ET.tostring(ET.Element("geom",name="foreground_control",type="box",
                                size=numbers([half,half,.0005]),pos=numbers(pos),quat=numbers(quat),
                                rgba=color,contype="0",conaffinity="0"),encoding="unicode")
        scene=CarriedSurface(Path(p["asset"]),additional_physical_fixture=fixture)
        try:
            rgb,depth=scene.project(lab["center_m"],lab["rotation"],enc["camera_joint_positions_rad"],enc["camera_finger_positions_m"])
            assert scene.renderer._mjr_context.offSamples==4
            clip=(scene.model.stat.extent,scene.model.vis.map.znear,scene.model.vis.map.zfar)
            if fixture is None:
                rgb0,depth0,clip0=rgb,depth,clip
                assert np.array_equal(rgb0,actual)
                assert all(abs(float(depth[y,x]-z[y,x]))<.004 for x,y in points)
            assert clip==clip0
            direction=ray(u,v)
            geom=np.array([-1],np.int32)
            t=mujoco.mj_ray(scene.model,scene.data,tf[:3,3].copy(),direction/np.linalg.norm(direction),
                            mujoco.MjvOption().geomgroup,1,-1,geom)
            assert t>0
            hit=scene.model.geom(int(geom[0])).name
            changed=np.any(rgb!=rgb0,axis=2)
            delta=1000*(depth.astype(float)-depth0)
            patch=np.s_[122:125,170:173]
            out.append(dict(name=control["name"],hit=hit,ray_mm=1000*t/np.linalg.norm(direction),
                            full_rgb_changed=int(changed.sum()),full_depth_changed=int(np.count_nonzero(delta)),
                            full_above_4mm=int((abs(delta)>.4e1).sum()),full_above_8mm=int((abs(delta)>8).sum()),
                            patch_rgb_changed=int(changed[patch].sum()),patch_depth_delta_mm=delta[patch].tolist(),
                            pixels=[dict(uv=[x,y],observed_mm=float(z[y,x])*1000,reference_mm=float(depth[y,x])*1000,
                                         depth_delta_mm=float(delta[y,x]),rgb=rgb[y,x].tolist()) for x,y in points]))
        finally:
            scene.close()
print(json.dumps(out,indent=2))
