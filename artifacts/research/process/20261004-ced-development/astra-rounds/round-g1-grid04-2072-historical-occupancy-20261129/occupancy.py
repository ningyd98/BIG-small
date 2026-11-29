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
results=[]
for pix in read(Path(p["witness"]))["pixels"]:
    u,v=pix["uv"]
    depth=float(z[v,u])
    assert depth==pix["z_m"]
    sample=np.array(list(product([u-.5,u+.5],[v-.5,v+.5],[depth-.004,depth+.004])))
    a,b,d=sample.T
    corners=np.column_stack(((a-cx)*d/fx,(b-cy)*d/fy,d))@tf[:3,:3].T+tf[:3,3]
    points=np.vstack([pix["witness"]["world_m"],corners])
    frames=[]
    for row,g,l in zip(rows[:-1],checks[:-1],labels[:-1],strict=True):
        e=row["robot"]
        assert e["frame_id"]==g["frame_id"]==l["frame_id"] and e["checksum_sha256"]==g["checksum"]==l["checksum_sha256"]
        item=dict(step=g["step"],frame=g["frame_id"])
        obs=g["verdict"].get("payload_observation",g["verdict"])
        pose=obs.get("pose")
        def summary(m):
            return dict(center_m=float(m[0]),cube2mm_m=float(m[0]-.001*np.sqrt(3)),frustum_m=float(m[1:].min()))
        item["physical"]=summary(margin(points,l["center_m"],l["rotation"],0,0))
        if pose:
            assert pose["frame_id"]==g["frame_id"] and pose["checksum_sha256"]==g["checksum"]
            assert 0<=pose["rotation_error_rad"]<=np.pi and pose["center_error_m"]>=0
            item["optical"]=summary(margin(points,pose["center_m"],pose["rotation"],pose["center_error_m"],pose["rotation_error_rad"]))
        frames.append(item)
    results.append(dict(uv=[u,v],history=frames))
print(json.dumps(results,indent=2))
