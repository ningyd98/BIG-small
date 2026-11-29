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


out=Path(p["output"])
assert read(out/"attempt.json")==dict(plan_sha256=sha(Path(__file__).with_name("plan.json")),driver_sha256=sha(Path(__file__).with_name("recover.py")))
assert read(out/"receipt.json")==dict(checked=73,steps=2072,commands=344,poses=sha(out/"poses.npz"))
for a,b in zip(read(out/"commands.json"),read(bound("native-commands.json")),strict=True):
    assert {k:v for k,v in a.items() if k!="episode_id"}=={k:v for k,v in b.items() if k!="episode_id"}
with np.load(out/"poses.npz") as prefix:
    pc,pr=prefix["centers"],prefix["rotations"]
assert pc.shape==(2073,93,3) and np.array_equal(pc[-1],centers[0]) and np.array_equal(pr[-1],rotations[0])
summary=[]
for record in read(Path(p["coverage"])):
    u,v=record["uv"]
    grid=np.array(list(product(u+np.linspace(-.45,.45,9),v+np.linspace(-.45,.45,9),float(z[v,u])+np.linspace(-.0036,.0036,9))))
    ids=np.array(record["hit_indices"]); a,b,d=grid[ids].T
    xyz=np.column_stack(((a-cx)*d/fx,(b-cy)*d/fy,d))@tf[:3,:3].T+tf[:3,3]
    later=np.array([margin(xyz,c[objid],r[objid],0,0) for c,r in zip(centers[1:],rotations[1:],strict=True)])
    penetration=later.max(axis=0); assert (penetration>1e-6).all()
    deepest=np.full(len(ids),-np.inf)
    closest_step=np.zeros(len(ids),int)
    closest_geom=np.zeros(len(ids),int)
    for t,(c,r) in enumerate(zip(pc,pr,strict=True)):
        inside=geo.interior(xyz,c,r,model.geom_size,model.geom_type)
        near=inside.max(axis=1)
        changed=near>deepest
        closest_step[changed]=t
        closest_geom[changed]=inside.argmax(axis=1)[changed]
        deepest=np.maximum(deepest,near)
    score=np.minimum(-deepest,penetration)
    j=int(score.argmax())
    summary.append(dict(uv=[u,v],hit=len(ids),separated=int((score>1e-6).sum()),
        separated_ids=ids[score>1e-6].tolist(),grid_index=int(ids[j]),xyz_m=xyz[j].tolist(),
        uvz=grid[ids[j]].tolist(),minimum_prefix_gap_m=float(-deepest[j]),closest_step=int(closest_step[j]),
        closest_geom=model.geom(int(closest_geom[j])).name,post_depth_m=float(penetration[j]),
        post_offset=int(later[:,j].argmax())+1,joint_margin_m=float(score[j])))
print(json.dumps(dict(receipt=read(out/"receipt.json"),commands_sha256=sha(out/"commands.json"),cases=summary),indent=2))
