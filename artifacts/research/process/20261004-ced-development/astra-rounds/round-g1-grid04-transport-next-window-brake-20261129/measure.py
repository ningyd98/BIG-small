"""Search only the registered interior sample grid of the three exposure frusta."""
import gzip
from hashlib import sha256
from itertools import product
import importlib.util
import json
from pathlib import Path

import mujoco
import numpy as np
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from scripts.graduation.g1_complete_cv_calibrate import axial


def read(f):
    return json.loads(f.read_bytes())


def sha(f):
    return sha256(f.read_bytes()).hexdigest()


here=Path(__file__).resolve().parent
p=read(here/"plan.json")
for f,h in p["inputs"].items():
    assert sha(Path(f))==h,f
root,out=Path(p["raw"]),Path(p["output"])
seal=read(root/"seal.json")
def bound(name):
    f=root/"g1-lift-grid-04"/name
    assert sha(f)==seal[str(f.relative_to(root))]
    return f
gate=read(bound("actual-gates.json"))["checks"][-1]
points=gate["verdict"]["depth"]["unmatched_pixels_uv"]
assert gate["step"]==2368 and points==[[169,120],[169,121],[169,122]]
row,=[r for r in read(bound("rgbd-index.json"))["rows"] if r["robot"]["frame_id"]==gate["frame_id"]]
f=bound(row["file"])
assert sha(f)==row["file_sha256"]
im=RGBDObservation.model_validate_json(gzip.decompress(f.read_bytes()))
assert im.frame_id==gate["frame_id"] and im.checksum_sha256==gate["checksum"] and im.sim_time_s==row["robot"]["camera_encoder_sim_time_s"]
depth=axial(im)
tf=np.reshape(im.camera_to_world,(4,4))
fx,fy,cx,cy=im.intrinsics
spec=importlib.util.spec_from_file_location("old_geometry",p["geometry"])
geo=importlib.util.module_from_spec(spec)
spec.loader.exec_module(geo)
model=mujoco.MjModel.from_xml_path(p["asset"])
assert set(model.geom_type)<={geo.BOX,geo.CYLINDER,geo.CAPSULE}
from itertools import combinations
from types import SimpleNamespace

triples=SimpleNamespace(TRIPLES=np.array(list(combinations(range(12),3))))
obj=model.geom("object_geom").id
half=model.geom_size.copy()
for i,kind in enumerate(model.geom_type):
    if kind in (geo.CYLINDER,geo.CAPSULE):
        r,h=half[i,:2]
        half[i]=[r,r,h+(r if kind==geo.CAPSULE else 0)]
radii=np.linalg.norm(half,axis=1)
old=read(Path(p["original_result"]))["results"]
reports=[]
pose=gate["verdict"]["payload_observation"]["pose"]
assert pose["frame_id"]==im.frame_id and pose["checksum_sha256"]==im.checksum_sha256
translation=float(np.linalg.norm(np.array(pose["anchor_error_object_m"])+np.array(pose["basis_error_object"])@abs(np.array(pose["anchor_object_m"]))))
angle=float(2*np.arcsin(np.linalg.norm(pose["basis_error_object"])/(2*np.sqrt(2))))
assert abs(translation-pose["center_error_m"])<1e-12 and abs(angle-pose["rotation_error_rad"])<1e-12
measurements=[row for row in read(Path(p["metrology"])) if row["tick"]==2368 and row["samples"]==4]
physical,=[row for row in measurements if row["pose"]=="physical"]
assert read(out/"attempt.json")==dict(plan_sha256=sha(here/"plan.json"),driver_sha256=sha(here/"recover.py"))
receipts=read(out/"receipt.json")
assert [v["step"] for v in receipts]==list(range(2368,2377))
commands=read(bound("native-commands.json"))
full=receipts[-1]["generated"]
assert [x["step"] for x in full]==list(range(2200,2376,5))
assert [x["target"] for x in full[:34]]==[x["target_positions_rad"] for x in commands[325:359]]
with np.load(p["candidate"]) as ar:
    original_pose=ar["centers"]
    original_rotation=ar["rotations"]
for delay,reg in enumerate(receipts):
    assert reg==read(out/f"receipt-{delay}.json") and reg["frame"]==im.frame_id and reg["anchors"]==113
    assert reg["generated"]==[x for x in full if x["step"]<reg["step"]]
    path=out/f"stop-{reg['step']}.npz"
    assert sha(path)==reg["poses"]
    for branch in ["measured","including_center_ray"]:
        with np.load(path) as ar:
            c,r=ar["centers"],ar["rotations"]
        assert c.shape==(241+delay,93,3) and r.shape==(241+delay,93,3,3)
        assert np.array_equal(c[0],original_pose[0]) and np.array_equal(r[0],original_rotation[0])
        if delay==0:
            assert np.array_equal(c,original_pose) and np.array_equal(r,original_rotation)
        original_c=c[:,obj].copy()
        initial_rotation=r[0,obj].copy()
        transform=np.array(pose["rotation"])@initial_rotation.T
        center_difference=float(np.linalg.norm(original_c[0]-pose["center_m"]))
        angle_difference=float(np.arccos(np.clip((np.trace(transform)-1)/2,-1,1)))
        assert center_difference<=translation and angle_difference<=angle
        lever=np.linalg.norm(original_c-original_c[0],axis=1)+radii[obj]
        error=translation+2*np.sin(angle/2)*lever
        c[:,obj]=(original_c-original_c[0])@transform.T+pose["center_m"]
        r[:,obj]=transform@r[:,obj]
        # Upper bound on each point's travel under the declared interpolation.
        cos_angle=np.clip(((r[:-1]*r[1:]).sum(axis=(-1,-2))-1)/2,-1,1)
        motion=np.linalg.norm(np.diff(c,axis=0),axis=-1)+np.arccos(cos_angle)*radii
        for (u,v),prior in zip(points,old,strict=True):
            z=float(depth[v,u])
            pixel,=[px for px in physical["pixels"] if px["uv"]==[u,v]]
            assert pixel["center_ray"][0]=="object_geom" and abs(pixel["measured_mm"]-z*1000)<1e-7
            lower=(min(z,pixel["center_ray"][1]/1000) if branch=="including_center_ray" else z)-.004
            corners=[]
            for du,dv,dz in product([-.5,.5],[-.5,.5],[lower-z,.004]):
                d=z+dz
                corners.append(tf[:3,3]+tf[:3,:3]@np.array([(u+du-cx)*d/fx,(v+dv-cy)*d/fy,d]))
            corners=np.array(corners)
            a=np.array([[fx,0,cx-u-.5],[-fx,0,u-.5-cx],[0,fy,cy-v-.5],[0,-fy,v-.5-cy],[0,0,1],[0,0,-1]])
            planes=(a,np.array([0,0,0,0,z+.004,-lower]))
            edges=np.array([corners[i]-corners[i^mask] for i in range(8) for mask in (1,2,4) if i<(i^mask)])
            local=np.einsum("tgpi,tgij->tgpj",corners[None,None,:,:]-c[:,:,None,:],r)
            gaps=np.maximum(local.min(axis=2)-half,-local.max(axis=2)-half).max(axis=-1)
            for t,g in zip(*np.where(gaps<=1e-10)):
                rot=r[t,g]
                axes=np.vstack([rot.T,a@tf[:3,:3].T,np.cross(rot.T[:,None,:],edges).reshape(-1,3)])
                norms=np.linalg.norm(axes,axis=1)
                axes=axes[norms>1e-13]/norms[norms>1e-13,None]
                dots=(corners-c[t,g])@axes.T
                gaps[t,g]=np.max(np.maximum(dots.min(axis=0),-dots.max(axis=0))-abs(axes@rot)@half[g])
            hits=np.flatnonzero(gaps[:,obj]<=1e-10).tolist()
            independent=[t for t in range(len(c)) if len(geo.polytope(triples,c[t,obj],r[t,obj],half[obj],tf,planes))]
            assert hits==independent
            swept=np.minimum(gaps[:-1],gaps[1:])-motion/2
            nominal=gaps[:,obj].min()
            gaps[:,obj]-=error
            swept[:,obj]-=np.maximum(error[:-1],error[1:])
            def minimum(values):
                t,g=map(int,np.unravel_index(np.argmin(values),values.shape))
                return dict(mm=float(1000*values[t,g]),offset=t,geom_id=g,name=model.geom(g).name)
            reports.append(dict(delay=delay,branch=branch,uv=[u,v],lower_depth_m=lower,pose_error_point_max_mm=float(error.max()*1000),nominal_object_bound_mm=float(nominal*1000),endpoint_bound=minimum(gaps),interpolation_bound=minimum(swept),
                                object_first_overlap=min(hits,default=None),object_overlap_count=len(hits),
                                unresolved_other_pairs=int((np.delete(gaps,obj,axis=1)<=1e-10).sum())))
print(json.dumps(dict(plan=sha(here/"plan.json"),frame=im.frame_id,center_difference_mm=center_difference*1000,angle_difference_rad=angle_difference,center_bound_mm=translation*1000,angle_bound_rad=angle,results=reports),indent=2))
