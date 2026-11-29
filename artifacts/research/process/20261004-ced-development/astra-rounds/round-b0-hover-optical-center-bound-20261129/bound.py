"""Compute the optical feasible region before reading any reference body pose."""
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np

from cloud_edge_robot_arm.vision.observations import RGBDObservation
from cloud_edge_robot_arm.vision.tracking import OpenCVTargetTracker
from cloud_edge_robot_arm.vision.top_grasp import _TCP_ABOVE_ESTIMATED_CENTER_M

here=Path(__file__).resolve().parent
pins=json.loads((here/"plan.json").read_bytes())["inputs"]
def path(suffix):
    hits=[Path(p) for p in pins if p.endswith(suffix)]
    assert len(hits)==1
    return hits[0]
def read(p):
    return json.loads(p.read_bytes())
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
for name,h in pins.items():
    assert sha(Path(name))==h
bound=read(path("/bound-receipt.json"))
owner=read(path("/runtime-boundary.json"))["routes"][0]["source_record"]["input"]
obs=RGBDObservation.model_validate(owner["online"]["observation"])
assert [obs.observation_id,obs.checksum_sha256,obs.episode_id]==bound["identity"]
seeds=read(path("/rgb-seeds.json"))
eps=bound["bound_m"]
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
goal_dict=read(path("/endpoint.public.json"))["params"]["target_pose"]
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
# Independent original instance and measured transform verify the top (+Z) face.
cap=path("/capture/receipt.json").parent
folder=cap/"step-0120"
meta=read(folder/"observation.json")
receipt=read(cap/"receipt.json")
for key in ("observation.json","depth.f32","rgb.png","valid_mask.u8","instance_geom_ids.i32"):
    assert sha(folder/key)==receipt["files_sha256"]["step-0120/"+key]
assert all(obs.evidence()[k]==meta[k] for k in ("depth_sha256","rgb_sha256"))
assert obs.scene_id==meta["scene_id"] and obs.sim_time_s==meta["sim_time_s"] and obs.valid_mask_bytes()==(folder/"valid_mask.u8").read_bytes()
ref=json.loads(path("/capture/physical.jsonl").open().readline())
assert ref["step"]==120 and ref["sim_time_s"]==obs.sim_time_s
C=np.array(ref["object_center_m"])
R=np.array(ref["object_rotation_row_major"]).reshape(3,3)
ids=np.fromfile(folder/"instance_geom_ids.i32",dtype="<i4").reshape(mask.shape)
import mujoco
m=mujoco.MjModel.from_xml_path(str(path("/compiled.xml")))
eye=(cam[:3,3]-C)@R
dirs=ray@R
hw=np.array([hx,hy,hz])
t1=(-hw-eye)/dirs;t2=(hw-eye)/dirs
near=np.minimum(t1,t2)
first=near.max(axis=1)
ok=(np.all(ids[y,x]==m.geom("object_geom").id) & (dirs[:,2]<0) & (near.argmax(axis=1)==2) & (first<=np.maximum(t1,t2).min(axis=1)) & (abs(first-depth[y,x])<=eps))
true_target=C+_TCP_ABOVE_ESTIMATED_CENTER_M*R[:,2]
true_target[2]=max(.16,true_target[2]+.10)
actual=float(np.linalg.norm(true_target-goal))
print(json.dumps(dict(observation_id=obs.observation_id,checksum=obs.checksum_sha256,top_pixels=len(p),wrong_face_or_depth=int((~ok).sum()),
    triangle_uv=[[int(x[i]),int(y[i])] for i in [a,b,c]],polygon_vertices=len(poly),tilt_upper_deg=float(np.degrees(np.arctan(slope))),
    top_xy_radius_about_goal_m=err_top,unclamped_command_height_upper_m=upper_unclamped_height,conditional_target_error_upper_m=limit,
    actual_error_m=actual,verified=bool(ok.all() and actual<=limit and limit<=.01),unused_geometric_budget_m=.01-limit),indent=2))
