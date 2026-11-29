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
with np.load(p["original_poses"]) as ar:
    history_c=ar["centers"][:2369]
    history_r=ar["rotations"][:2369]
assert history_c.shape==(2369,93,3)
receipts=read(out/"receipt.json")
assert [reg["step"] for reg in receipts]==list(range(2368,2377))
for delay,reg in enumerate(receipts):
    path=out/f"stop-{reg['step']}.npz"
    assert sha(path)==reg["poses"] and reg["frame"]==im.frame_id
    with np.load(path) as ar:
        cs,rs=ar["centers"][:,obj],ar["rotations"][:,obj]
    assert len(cs)==len(rs)==241+delay
    assert np.array_equal(cs[0],history_c[-1,obj]) and np.array_equal(rs[0],history_r[-1,obj])
    for (u,v),px in zip(points,physical["pixels"],strict=True):
        z=float(depth[v,u])
        assert px["uv"]==[u,v] and px["center_ray"][0]=="object_geom"
        a=np.array([[fx,0,cx-u-.5],[-fx,0,u-.5-cx],[0,fy,cy-v-.5],[0,-fy,v-.5-cy],[0,0,1],[0,0,-1]])
        for band,low in [("measured",z-.004),("including_center_ray",min(z,px["center_ray"][1]/1000)-.004)]:
            limits=np.array([0,0,0,0,z+.004,-low])
            intersect,new=[],[]
            best=None
            for off,(center,rotation) in enumerate(zip(cs,rs,strict=True)):
                verts=geo.polytope(triples,center,rotation,half[obj],tf,(a,limits))
                if not len(verts):
                    continue
                intersect.append(off)
                world=verts@tf[:3,:3].T+tf[:3,3]
                exceed=(abs((world-cs[0])@rs[0])-half[obj]).max(axis=1)
                j=int(exceed.argmax())
                if exceed[j]>1e-9:
                    assert off>0
                    new.append(off)
                    if best is None or exceed[j]>best[0]:
                        best=(float(exceed[j]),off,verts.mean(axis=0),verts[j])
            witness=None
            if best:
                maximum,off,mid,tip=best
                cam=mid+np.linspace(0,1,101)[:,None]*(tip-mid)
                xyz=cam@tf[:3,:3].T+tf[:3,3]
                band_margin=((limits-cam@a.T)/np.linalg.norm(a,axis=1)).min(axis=1)
                future=(half[obj]-abs((xyz-cs[off])@rs[off])).min(axis=1)
                gaps=np.full(len(xyz),.01)
                middle=xyz.mean(axis=0)
                radius=np.linalg.norm(xyz-middle,axis=1).max()
                for c,r in zip(history_c,history_r,strict=True):
                    near=geo.interior(middle[None],c,r,model.geom_size,model.geom_type)[0]>=-radius-.01
                    if np.any(near):
                        margins=geo.interior(xyz,c[near],r[near],model.geom_size[near],model.geom_type[near])
                        gaps=np.minimum(gaps,-margins.max(axis=1))
                score=np.minimum(np.minimum(band_margin,future),gaps)
                j=int(score.argmax())
                if score[j]>1e-9:
                    witness=dict(world_m=xyz[j].tolist(),offset=off,prefix_gap_mm=1000*gaps[j],
                                 future_interior_mm=1000*future[j],band_interior_mm=1000*band_margin[j],
                                 sphere_radius_lower_mm=1000*score[j])
            reports.append(dict(delay=delay,uv=[u,v],band=band,overlap_count=len(intersect),
                                new_count=len(new),first_new=min(new,default=None),
                                furthest_face_exceedance_mm=0 if best is None else 1000*best[0],
                                witness=witness))
print(json.dumps(dict(plan=sha(here/"plan.json"),frame=im.frame_id,results=reports),indent=2))
