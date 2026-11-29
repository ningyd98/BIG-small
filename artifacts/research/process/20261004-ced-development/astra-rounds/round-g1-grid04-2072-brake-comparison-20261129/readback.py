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
assert receipt==dict(checked=73,steps=2312,commands=344,poses=sha(out/"poses.npz"))
assert read(out/"attempt.json")==dict(plan_sha256=sha(here/"plan.json"),driver_sha256=sha(here/"recover.py"))
for a,b in zip(read(out/"commands.json"),read(bound("native-commands.json")),strict=True):
    assert {k:v for k,v in a.items() if k!="episode_id"}=={k:v for k,v in b.items() if k!="episode_id"}
gate=read(bound("actual-gates.json"))["checks"][-1]
points=gate["verdict"]["depth"]["unmatched_pixels_uv"]
assert gate["step"]==2072 and points==[[171,122],[171,124]]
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
assert centers.shape==(241,93,3) and rotations.shape==(241,93,3,3)
summary=[]
for u,v in points:
    z=float(depth[v,u])
    uvz=np.array(list(product(u+np.linspace(-.45,.45,9),v+np.linspace(-.45,.45,9),z+np.linspace(-.0036,.0036,9))))
    x,y,d=uvz.T
    xyz=np.column_stack(((x-cx)/fx*d,(y-cy)/fy*d,d))@tf[:3,:3].T+tf[:3,3]
    free=-geo.interior(xyz,centers[0],rotations[0],model.geom_size,model.geom_type).max(axis=1)
    usable=free>1e-6
    # A centre-to-point distance greater than the geometry's bounding sphere
    # excludes a hit. Expand by the whole grid radius before discarding an entity.
    mid=xyz.mean(axis=0)
    radius=np.linalg.norm(xyz-mid,axis=1).max()
    selected=np.flatnonzero(np.any(np.linalg.norm(centers-mid,axis=2)<=model.geom_rbound+radius,axis=0))
    first=None
    best=None
    occupied=set()
    for t in range(1,241):
        inside=geo.interior(xyz,centers[t,selected],rotations[t,selected],model.geom_size[selected],model.geom_type[selected])
        margins=np.minimum(inside,free[:,None])
        i,j=np.unravel_index(np.argmax(margins),margins.shape)
        m=float(margins[i,j])
        if m<=1e-6:
            continue
        occupied.add(t)
        if first is None:
            first=t
        if best is None or m>best["margin_m"]:
            best=dict(offset=t,uvz=uvz[i].tolist(),world_m=xyz[i].tolist(),geom=model.geom(int(selected[j])).name,
                      initial_gap_m=float(free[i]),penetration_m=float(inside[i,j]),margin_m=m)
    summary.append(dict(uv=[u,v],z_m=z,total_samples=len(xyz),initially_free_samples=int(usable.sum()),
                        earliest_sampled_hit_offset=first,occupied_offsets=len(occupied),witness=best))

def history(root):
    seal=read(root/"seal.json")
    folder=root/"g1-lift-grid-04"
    def checked(key):
        path=folder/key
        assert sha(path)==seal[str(path.relative_to(root))]
        return path
    records=[]
    for row,gate in zip(read(checked("rgbd-index.json"))["rows"],read(checked("actual-gates.json"))["checks"],strict=True):
        if gate["step"]<2040:
            continue
        path=checked(row["file"])
        assert sha(path)==row["file_sha256"]
        im=RGBDObservation.model_validate_json(gzip.decompress(path.read_bytes()))
        enc=row["robot"]
        assert im.frame_id==gate["frame_id"]==enc["frame_id"] and im.checksum_sha256==gate["checksum"]==enc["checksum_sha256"]
        assert im.sim_time_s==enc["camera_encoder_sim_time_s"]
        z=axial(im)
        records.append(dict(step=gate["step"],seq=gate["command_seq"],status=gate["verdict"]["status"],
            unmatched=gate["verdict"]["depth"]["unmatched_pixels_uv"],depth_mm=[1000*float(z[v,171]) for v in (122,123,124)]))
    return records
print(json.dumps(dict(receipt=receipt,command_log_sha256=sha(out/"commands.json"),pixels=summary,
                      candidate=history(root),original=history(Path(p["old_raw"]))),indent=2))
