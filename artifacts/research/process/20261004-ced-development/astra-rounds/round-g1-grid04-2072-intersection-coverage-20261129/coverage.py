"""Test strict containment in the historic oriented physical and certified optical boxes."""
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from scripts.graduation.g1_complete_cv_calibrate import axial


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


p=read(Path(__file__).with_name("plan.json"))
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
assert len(rows)==len(checks)==len(labels)==73
obj=ET.parse(p["asset"]).find(".//body[@name='object']/geom[@name='object_geom']")
assert obj.get("type")=="box" and all(k not in obj.attrib for k in ["pos","quat","euler","axisangle","xyaxes","zaxis","fromto"])
half=np.fromstring(obj.get("size"),sep=" ")
assert np.array_equal(half,[.035]*3)
im=RGBDObservation.model_validate_json(gzip.decompress(bound(rows[-1]["file"]).read_bytes()))
assert im.frame_id==checks[-1]["frame_id"] and im.checksum_sha256==checks[-1]["checksum"]
tf=np.array(im.camera_to_world).reshape(4,4)
fx,fy,cx,cy=im.intrinsics
z=axial(im)
def margin(points,center,rot,translation,angle):
    delta=points-np.asarray(center)
    local=delta@np.asarray(rot)
    error=translation+2*np.sin(angle/2)*np.linalg.norm(delta,axis=1)
    return (half-np.abs(local)).min(axis=1)-error
np.testing.assert_allclose(margin(np.array([[0,0,0],[1,0,0]]),[0]*3,np.eye(3),0,0),[.035,-.965])
import mujoco
import importlib.util
spec=importlib.util.spec_from_file_location("geometry",p["geometry"])
geo=importlib.util.module_from_spec(spec)
spec.loader.exec_module(geo)
model=mujoco.MjModel.from_xml_path(p["asset"])
objid=model.geom("object_geom").id
with np.load(Path(p["stop_dir"])/"poses.npz") as poses:
    centers,rotations=poses["centers"],poses["rotations"]


def component_margin(points,pose):
    local=(points-pose["center_m"])@np.asarray(pose["rotation"])
    e=np.array(pose["anchor_error_object_m"])
    B=np.array(pose["basis_error_object"])
    relative=local-pose["anchor_object_m"]
    return np.min(half-abs(local)-e-(abs(relative)+e)@B,axis=1)


control=dict(center_m=[0]*3,rotation=np.eye(3),anchor_object_m=[.01]*3,
             anchor_error_object_m=[0]*3,basis_error_object=np.zeros((3,3)))
np.testing.assert_allclose(component_margin(np.array([[.034,0,0],[.036,0,0]]),control),[.001,-.001])
results=[]
for pixel in read(Path(p["witness"]))["pixels"]:
    u,v=pixel["uv"]; depth=float(z[v,u]); assert depth==pixel["z_m"]
    uvz=np.array(list(product(u+np.linspace(-.45,.45,9),v+np.linspace(-.45,.45,9),depth+np.linspace(-.0036,.0036,9))))
    a,b,d=uvz.T
    xyz=np.column_stack(((a-cx)*d/fx,(b-cy)*d/fy,d))@tf[:3,:3].T+tf[:3,3]
    initial=-geo.interior(xyz,centers[0],rotations[0],model.geom_size,model.geom_type).max(axis=1)
    assert (initial>1e-6).all()
    inside=np.array([margin(xyz,c[objid],r[objid],0,0) for c,r in zip(centers[1:],rotations[1:],strict=True)])
    hit=inside>1e-6
    ticks=np.flatnonzero(hit.any(axis=1))+1
    assert (ticks[0],len(ticks))==(pixel["earliest_sampled_hit_offset"],pixel["occupied_offsets"])
    w=pixel["witness"]; j,=np.flatnonzero((uvz==w["uvz"]).all(axis=1))
    assert abs(inside[w["offset"]-1,j]-w["penetration_m"])<1e-12
    ids=np.flatnonzero(hit.any(axis=0)); points=xyz[ids]
    histories={k:[] for k in ("physical","scalar","component","either")}
    for row,g,l in zip(rows[:-1],checks[:-1],labels[:-1],strict=True):
        e=row["robot"]; assert e["frame_id"]==g["frame_id"]==l["frame_id"] and e["checksum_sha256"]==g["checksum"]==l["checksum_sha256"]
        physical=margin(points,l["center_m"],l["rotation"],0,0)
        histories["physical"].append(physical)
        pose=g["verdict"].get("payload_observation",g["verdict"]).get("pose")
        if pose is None:
            for k in ("scalar","component","either"): histories[k].append(np.full(len(ids),-np.inf))
            continue
        assert pose["frame_id"]==e["frame_id"] and pose["checksum_sha256"]==e["checksum_sha256"]
        scalar=margin(points,pose["center_m"],pose["rotation"],pose["center_error_m"],pose["rotation_error_rad"])
        directional=component_margin(points,pose)
        combined=np.maximum(scalar,directional)
        assert np.all(physical[combined>1e-6]>0)
        for k,data in (("scalar",scalar),("component",directional),("either",combined)):
            histories[k].append(data)
    best={k:np.max(values,axis=0) for k,values in histories.items()}
    uncovered=np.flatnonzero(best["either"]<=1e-6)
    results.append(dict(uv=[u,v],hit_points=len(ids),
        counts={k:int((m>1e-6).sum()) for k,m in best.items()},
        min_best_mm={k:float(1000*m.min()) for k,m in best.items()},
        uncovered_grid_indices=ids[uncovered].tolist(),
        hit_indices=ids.tolist(),best_frame_indices={k:np.argmax(a,axis=0).tolist() for k,a in histories.items()}))
print(json.dumps(results,indent=2))
