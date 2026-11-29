"""Test the fixed supported finger-sweep witness at both archived shutters."""
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

import mujoco
import numpy as np

here = Path(__file__).resolve().parent
plan = json.loads((here / "plan.json").read_bytes())
inputs = list(map(Path, plan["inputs"]))
def path(name):
    return next(p for p in inputs if p.name==name)
sys.path.insert(0,str(path("first_stop_readback.py").resolve().parent))
sys.path.insert(0,str(path("pin_geometry.py").resolve().parent))
import first_stop_readback as src
from pin_geometry import COLLIDABLE, separating_axis

for p in inputs:
    assert src.sha(p)==plan["inputs"][str(p)]
witness = src.read(path("stop-frustum.public.json"))["regions"]["in_front_of_measured_band"]["new_native_point_witnesses"]["right_finger_geom"]
top = np.array(witness["point_world_m"])
layout = src.read(path("sample-layout.public.json"))
a,seal,_,samples = src.bound_sources()
truth = src.pinned(src.RAW/"offline-truth.json",seal["truth_sha256"])["samples"]
asset = Path(a["geometry"]["asset_path"])
assert src.sha(asset)==layout["asset_sha256"]==a["asset_sha256"]
bare = mujoco.MjModel.from_xml_path(str(asset))
floor = bare.geom("table")
floor_z = (floor.pos + floor.size)[2]
assert floor_z == 0 and np.all(abs(top[:2]-floor.pos[:2])+.00025 < floor.size[:2])
half = np.array([.00025,.00025,(top[2]-floor_z)/2])
center = top.copy()
center[2] -= half[2]
xml = ET.fromstring(asset.read_bytes())
ET.SubElement(xml.find("worldbody"),"geom", name="supported_witness",type="box",
              pos=" ".join(map(str,center)),size=" ".join(map(str,half)),contype="1",conaffinity="3")
pin=mujoco.MjModel.from_xml_string(ET.tostring(xml,encoding="unicode"))
assert pin.ngeom==bare.ngeom+1
assert set(COLLIDABLE)|{"table"}=={bare.geom(i).name for i in range(bare.ngeom) if bare.geom_contype[i]&3 or bare.geom_conaffinity[i]&1}
cam=a["geometry"]["camera"]
helper=src.original_rays()
native_seal=src.read(path("seal.json"))
records={}
for tick,(row,frame,_) in samples.items():
    pose=dict(robot=row["robot"],physical=truth[tick],time_s=frame.sim_time_s)
    data,opt=helper.restore(bare,pose,cam)
    added,opt2=helper.restore(pin,pose,cam)
    assert np.array_equal(opt,opt2)
    archive=path(f"stop-{tick}.npz")
    assert src.sha(archive)==native_seal["branches"][str(tick)]["state_sha256"]
    with np.load(archive) as f:
        positions=f["geom_positions_m"]
        rotations=f["geom_rotations"].reshape(241,bare.ngeom,3,3)
        assert np.max(abs(positions[0]-data.geom_xpos))<1e-12
        assert native_seal["geom_names"]==[bare.geom(i).name for i in range(bare.ngeom)]
        gaps=[]
        for name in COLLIDABLE:
            g=bare.geom(name)
            assert g.type[0]==mujoco.mjtGeom.mjGEOM_BOX
            gaps.append([separating_axis(c,R,g.size,center,half)[0] for c,R in zip(positions[:,g.id],rotations[:,g.id],strict=True)])
    gaps=np.array(gaps)
    overlaps=np.flatnonzero(gaps.min(axis=0)<-1e-9)
    if tick==1848:
        assert gaps[COLLIDABLE.index("right_finger_geom"),witness["offset"]]<-1e-9
    fx,fy,cx,cy=cam["intrinsics"]
    v,u=np.indices((240,320))
    rays=np.stack([np.stack(((u+dx-.5-cx)/fx,(v+.5-dy-cy)/fy,np.ones_like(u)),axis=-1)@opt[:3,:3].T for dx,dy in layout["positions_bottom_left"]])
    eye=opt[:3,3]
    def intervals(h):
        with np.errstate(divide="ignore"):
            t0,t1=(center-h-eye)/rays,(center+h-eye)/rays
        return np.minimum(t0,t1).max(-1),np.maximum(t0,t1).min(-1)
    lo,hi=intervals(half)
    hits=np.argwhere((lo<=hi)&(hi>0))
    # Search a width threshold only; the physical specimen above remains fixed.
    lower,upper=0.,.01
    assert np.any(intervals([upper,upper,half[2]])[0]<=intervals([upper,upper,half[2]])[1])
    for _ in range(35):
        mid=(lower+upper)/2
        near,far=intervals([mid,mid,half[2]])
        if np.any(near<=far): upper=mid
        else: lower=mid
    # Independently cast the native bare and augmented scenes in the projected pin bounding box plus one pixel.
    offsets=np.array([[x,y,z] for x in (-1,1) for y in (-1,1) for z in (-1,1)])
    uv=helper.project(center+half*offsets,opt,cam)[:,:2]
    u0,v0=np.floor(uv.min(0)-1).astype(int)
    u1,v1=np.ceil(uv.max(0)+1).astype(int)
    assert all(u0<=x<=u1 and v0<=y<=v1 for _,y,x in hits)
    groups=mujoco.MjvOption().geomgroup.copy()
    responses=[]
    for y in range(v0,v1+1):
        for x in range(u0,u1+1):
            for k in range(4):
                ray=rays[k,y,x]
                bg=helper.first_return(bare,data,eye.copy(),ray,groups)
                fg=helper.first_return(pin,added,eye.copy(),ray,groups)
                t=lo[k,y,x]
                geometric=t<=hi[k,y,x]
                predicted=geometric and t<bg["axial_m"]
                assert predicted == (fg["geom"]=="supported_witness")
                if geometric:
                    responses.append(dict(uv=[int(x),int(y)],sample=k,visible=bool(predicted),bare=bg["geom"],
                                          reduction_m=bg["axial_m"]-fg["axial_m"]))
                if not predicted:
                    assert fg==bg
    records[tick]=dict(initial_gap_m=float(gaps[:,0].min()),initial_limiter=COLLIDABLE[gaps[:,0].argmin()],
                       first_intersection=int(overlaps[0]) if len(overlaps) else None,overlap_endpoints=len(overlaps),
                       minimum_width_to_hit_sample_no_occlusion_mm=2000*upper,geometric_sample_hits=len(hits),
                       sample_returns=responses)
print(json.dumps(dict(top_center_m=top.tolist(),full_width_mm=.5,stops=records),indent=2))
