"""Verify the claimed business frame before using detached native geometry for readback."""
import base64
import hashlib
import json
from datetime import datetime
from pathlib import Path
from xml.etree import ElementTree as ET

import cv2
import mujoco
import numpy as np
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from cloud_edge_robot_arm.vision.tracking import OpenCVTargetTracker
from cloud_edge_robot_arm.vision.top_grasp import _TCP_ABOVE_ESTIMATED_CENTER_M

here = Path(__file__).resolve().parent
pins = json.loads((here / "plan.json").read_bytes())["inputs"]
def path(suffix):
    found, = [Path(p) for p in pins if p.endswith(suffix)]
    return found
def read(suffix):
    return json.loads(path(suffix).read_bytes())
for name, digest in pins.items():
    assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == digest, name

clock = read("/clock.json")
records = read("/raw-records.json")
source = read("/source-frame.json")
recapture = read("/reobserve.json")
r1,r2 = [r["source_record"] for r in clock["routes"]]
assert r2["route"] == "REOBSERVE" and r2["reasons"] == ["identity_or_sensor_unknown"]
assert read("/raw-consistency.json")["status"] == "COMPLETE"
rows = {r["acquisition_id"]: r for r in records["frames"]}
row = rows["acquisition-8"]
assert row["input_role"] == "ONLINE" and row["observation_payload"] == source["observation"] == r2["input"]["online"]["observation"]
obs = RGBDObservation.model_validate(source["observation"])
assert obs.observation_id == recapture["observation_id"] and obs.episode_id == r2["input"]["original"]["identity"]["episode_id"]
assert obs.captured_at > datetime.fromisoformat(recapture["registered_at"])
assert obs.observation_id not in {rows[i]["observation_payload"]["observation_id"] for i in ("acquisition-3","acquisition-6")}
assert row["camera_state_payload"] == source["camera_state"] and row["pass_state_hashes"] == source["pass_state_hashes"]
assert len(source["pass_state_hashes"]) == 3 and len(set(source["pass_state_hashes"])) == 1
assert base64.b64decode(obs.rgb_png_base64) == path("/rgb.png").read_bytes()
assert base64.b64decode(obs.depth_float32_base64) == path("/depth.f32").read_bytes()
assert obs.valid_mask_bytes() == path("/mask.u8").read_bytes()
bound=read("/bound-receipt.json")
seeds=read("/rgb-seeds.json")
eps=bound["bound_m"]
assert eps == .0001
ground=dict(original_pixel_target=seeds["target"]["pixel"],original_pixel_destination=seeds["destination"]["pixel"],
            top_grasp_support_height_m=bound["support_z_m"],depth_error_bound_m=eps)
tracker=OpenCVTargetTracker._inspect_frozen_geometry(obs,ground,{})
mask=tracker.initial["mask"]
y,x=np.nonzero(mask)
depth=np.array(obs.depth_values()).reshape(mask.shape)
points=tracker._points(obs,x,y,depth[y,x])
use,_,reason=tracker._top_support(points,mask,y,x)
assert reason is None
p=points[use]
x,y=x[use],y[use]
goal_dict=read("/endpoint.public.json")["params"]["target_pose"]
goal=np.array([goal_dict[k] for k in "xyz"])
assert np.array_equal(goal[:2],tracker.initial["center"][:2])
cam=np.array(obs.camera_to_world).reshape(4,4)
assert np.array_equal(cam[:3,:3],np.diag([1,-1,-1]))
ray=(p-cam[:3,3])/depth[y,x,None]
exy=eps*np.linalg.norm(ray[:,:2],axis=1)
geom=ET.parse(path("/compiled.xml")).find(".//geom[@name='object_geom']")
assert geom.attrib["type"]=="box" and "pos" not in geom.attrib and "quat" not in geom.attrib
hx,hy,hz=np.fromstring(geom.attrib["size"],sep=" ")
radius=np.hypot(hx,hy)
# Two well-separated baselines constrain the graph z = a*x + b*y + c.
xy=p[:,:2]
a,b=np.unravel_index(np.argmax(np.linalg.norm(xy[:,None]-xy[None,:],axis=2)),(len(xy),len(xy)))
base=xy[b]-xy[a]
c=np.argmax(abs(base[0]*(xy[:,1]-xy[a,1])-base[1]*(xy[:,0]-xy[a,0])))
ab=np.array([b,c])
sigma=np.linalg.svd(xy[ab]-xy[a],compute_uv=False)[-1]-np.linalg.norm(exy[ab]+exy[a])
assert sigma>0
slope=np.linalg.norm(abs(p[ab,2]-p[a,2])+2*eps)/sigma
sin_tilt=slope/np.hypot(1,slope)
cos_tilt=1/np.hypot(1,slope)
# The top center projects into every disk of radius half the top diagonal.
# Outer tangent halfplanes never exclude a center satisfying those disks.
poly=xy[0]+np.array([[-1,-1],[1,-1],[1,1],[-1,1]])*(radius+exy[0]+1e-8)
for alpha in np.arange(128)*2*np.pi/128:
    n=np.array([np.cos(alpha),np.sin(alpha)])
    h=np.min(xy@n+exy+radius)+1e-10
    new=[]
    for A,B in zip(poly,np.roll(poly,-1,axis=0)):
        da,db=A@n-h,B@n-h
        if da<=0: new.append(A)
        if (da>0)!=(db>0): new.append(A+(da/(da-db))*(B-A))
    poly=np.array(new)
    assert len(poly)>=3
err_top=float(np.linalg.norm(poly-goal[:2],axis=1).max())
offset=_TCP_ABOVE_ESTIMATED_CENTER_M-hz
assert offset<0 and goal[2]==.16
upper_unclamped_height=p[:,2].min()+eps+radius*sin_tilt+offset*cos_tilt+.10
assert upper_unclamped_height<goal[2]
limit=err_top+abs(offset)*sin_tilt+1e-9
model = mujoco.MjModel.from_xml_path(str(path("/compiled.xml")))
data = mujoco.MjData(model)
camera = source["camera_state"]
data.qpos[:] = camera["qpos"]
data.time = camera["sim_time_s"]
mujoco.mj_fwdPosition(model, data)
assert data.time == obs.sim_time_s and np.array_equal(data.qpos,camera["qpos"])
assert np.array_equal(data.camera("rgbd").xpos,cam[:3,3])
assert np.array_equal(data.camera("rgbd").xmat.reshape(3,3) @ np.diag([1,-1,-1]),cam[:3,:3])
ids=np.fromfile(path("/instances.i32"), "<i4").reshape(mask.shape)
support=cv2.dilate((mask | tracker.destination["mask"]).astype("uint8"), np.ones((3,3),np.uint8)).astype(bool)
assert np.all(np.frombuffer(obs.valid_mask_bytes(),"u1").reshape(mask.shape)[support])
fx,fy,cx,cy=obs.intrinsics
hit=np.empty(1,np.int32)
def native_ray(u,v):
    d=cam[:3,:3] @ [(u-cx)/fx,(v-cy)/fy,1.]
    length=np.linalg.norm(d)
    distance=mujoco.mj_ray(model,data,cam[:3,3].copy(),d/length,None,True,-1,hit)
    return int(hit[0]),distance,distance/length

errors=[]
range_bad = flipped_bad = geom_bad = 0
for v,u in zip(*np.nonzero(support),strict=True):
    geom,distance,axial=native_ray(u,v)
    flipped,_,wrong=native_ray(u,2*cy-v)
    measured=depth[v,u]
    errors.append(abs(measured-axial))
    geom_bad+=int(geom<0 or geom!=ids[v,u])
    range_bad+=int(abs(distance-measured)>eps)
    flipped_bad+=int(flipped!=ids[v,u] or abs(wrong-measured)>eps)
assert max(errors)<=eps and geom_bad==0 and range_bad and flipped_bad

state=records["physics"][-1]["post_state_payload"]
assert state["physics_step"]==recapture["end_step"] and state["sim_time_s"]==data.time
C=np.array(state["object_geom_position_m"])
R=np.array(state["object_geom_rotation_row_major"]).reshape(3,3)
geom=data.geom("object_geom")
assert np.allclose(geom.xpos,C,rtol=0,atol=1e-12) and np.allclose(geom.xmat.reshape(3,3),R,rtol=0,atol=1e-12)
eye=(cam[:3,3]-C)@R
dirs=ray@R
hw=np.array([hx,hy,hz])
t1=(-hw-eye)/dirs
t2=(hw-eye)/dirs
near=np.minimum(t1,t2)
first=near.max(axis=1)
ok=(ids[y,x]==model.geom("object_geom").id) & (dirs[:,2]<0) & (near.argmax(axis=1)==2) & (first<=np.maximum(t1,t2).min(axis=1)) & (abs(first-depth[y,x])<=eps)
target=C+_TCP_ABOVE_ESTIMATED_CENTER_M*R[:,2]
target[2]=max(.16,target[2]+.10)
actual=float(np.linalg.norm(target-goal))
assert ok.all() and actual<=limit<=.01
print(json.dumps(dict(episode=obs.episode_id,frame=obs.observation_id,checksum=obs.checksum_sha256,
    calibration=obs.calibration_version,step=recapture["end_step"],pass_state=source["pass_state_hashes"][0],
    pixel_support=int(support.sum()),axial_limit_m=eps,max_axial_error_m=max(errors),wrong_instances=geom_bad,
    reversed_y_failures=flipped_bad,range_failures=range_bad,top_pixels=len(p),wrong_top_face=int((~ok).sum()),
    target_pose=goal.tolist(),target_error_m=actual,conditional_target_bound_m=limit,
    original_gate_reasons=r2["reasons"],production_publications=0,formal=0),indent=2))
