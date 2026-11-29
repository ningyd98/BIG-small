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
receipt=read(out/"receipt.json")
assert receipt==dict(checked=113,steps=2608,commands=362,poses=sha(out/"poses.npz"))
assert read(out/"attempt.json")==dict(plan_sha256=sha(here/"plan.json"),driver_sha256=sha(here/"recover.py"))
for a,b in zip(read(out/"commands.json"),read(bound("native-commands.json")),strict=True):
    assert {k:v for k,v in a.items() if k!="episode_id"}=={k:v for k,v in b.items() if k!="episode_id"}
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
with np.load(out/"poses.npz") as ar:
    centers,rotations=ar["centers"],ar["rotations"]
from itertools import combinations
from types import SimpleNamespace
assert centers.shape==(2609,93,3) and rotations.shape==(2609,93,3,3)
triples=SimpleNamespace(TRIPLES=np.array(list(combinations(range(12),3))))
obj=model.geom("object_geom").id
results=[]
for u,v in points:
    z=float(depth[v,u])
    grid=np.array(list(product(u+np.linspace(-.45,.45,9),v+np.linspace(-.45,.45,9),z+np.linspace(-.0036,.0036,9))))
    x,y,d=grid.T
    xyz=np.column_stack(((x-cx)*d/fx,(y-cy)*d/fy,d))@tf[:3,:3].T+tf[:3,3]
    mid=xyz.mean(axis=0)
    radius=np.linalg.norm(xyz-mid,axis=1).max()
    prefix_gap=np.full(len(grid),.01)
    post_inside=np.full(len(grid),-.01)
    initial=None
    earliest=None
    # Plane inequalities in camera coordinates for the whole pixel and depth band.
    planes=(np.array([[fx,0,cx-u-.5],[-fx,0,u-.5-cx],[0,fy,cy-v-.5],[0,-fy,v-.5-cy],[0,0,1],[0,0,-1]]),np.array([0,0,0,0,z+.004,-z+.004]))
    full_hits=[]
    for t,(c,r) in enumerate(zip(centers,rotations,strict=True)):
        # Each primitive margin is 1-Lipschitz. Omitted shapes are at least 10 mm away.
        near=np.flatnonzero(geo.interior(mid[None],c,r,model.geom_size,model.geom_type)[0]>=-radius-.01)
        inside=geo.interior(xyz,c[near],r[near],model.geom_size[near],model.geom_type[near]).max(axis=1) if len(near) else np.full(len(grid),-.01)
        if t<=2368:
            prefix_gap=np.minimum(prefix_gap,-inside)
            if t==2368: initial=-inside
        else:
            if earliest is None and np.any((initial>1e-6)&(inside>1e-6)):earliest=t-2368
            post_inside=np.maximum(post_inside,inside)
        if t>=2368 and len(geo.polytope(triples,c[obj],r[obj],model.geom_size[obj],tf,planes)):
            full_hits.append(t-2368)
    hits=(initial>1e-6)&(post_inside>1e-6)
    score=np.minimum(prefix_gap,post_inside)
    j=int(score.argmax())
    results.append(dict(uv=[u,v],depth_mm=z*1000,initial_free=int((initial>1e-6).sum()),grid_hits=int(hits.sum()),first_grid_offset=earliest,
        object_frustum_overlap_offsets=full_hits,history_free_later_occupied=int((score>1e-6).sum()),
        best_grid_index=j,world_m=xyz[j].tolist(),prefix_gap_mm=float(1000*prefix_gap[j]),later_inside_mm=float(1000*post_inside[j]),best_margin_mm=float(1000*score[j])))
print(json.dumps(dict(receipt=receipt,results=results),indent=2))
