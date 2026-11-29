"""Measure the vertical margin above the two fixed pin footprints in native stop poses."""
import hashlib
import json
from itertools import combinations
from pathlib import Path

import mujoco
import numpy as np


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def vertical_extent(center, rotation, half, xy):
    # Vertices of the closed object clipped to the infinite vertical pin footprint.
    faces = rotation.T
    axes = np.vstack([faces, -faces, np.eye(3)[:2], -np.eye(3)[:2]])
    limits = np.r_[faces @ center + half, -faces @ center + half, xy + .00025, -xy + .00025]
    matrices = axes[triples]
    good = abs(np.linalg.det(matrices)) > 1e-12
    vertices = np.linalg.solve(matrices[good], limits[triples[good], None]).squeeze(-1)
    inside = vertices[(vertices @ axes.T <= limits + 1e-12).all(axis=1)]
    return (inside[:, 2].min(), inside[:, 2].max()) if len(inside) else None


def overlaps(center, rotation, half, pin, pin_half):
    # Independent OBB test includes all edge-pair cross products.
    world = np.eye(3)
    cross = np.cross(rotation.T[:, None, :], world[None, :, :]).reshape(-1, 3)
    axes = np.vstack([world, rotation.T, cross])
    axes = axes[np.linalg.norm(axes, axis=1) > 1e-12]
    radius = abs(axes @ rotation) @ half + abs(axes) @ pin_half
    return bool(np.all(abs(axes @ (center - pin)) <= radius + 1e-14))


here = Path(__file__).resolve().parent
p = read(here / 'plan.json')
for name, digest in p['inputs'].items():
    assert sha(Path(name)) == digest, name
out = Path(p['output'])
assert read(out/'attempt.json') == dict(plan_sha256=sha(here/'plan.json'), driver_sha256=sha(here/'recover.py'))
raw = Path(p["raw"])
key = "g1-lift-grid-04/actual-gates.json"
assert sha(raw/key) == read(raw/"seal.json")[key]
checks = [g for g in read(raw/key)["checks"] if g["stage"]=="MOVE_TO_REGION" and g["phase"]=="FEEDBACK"]
assert [g["step"] for g in checks] == list(range(2200,2369,8))
model = mujoco.MjModel.from_xml_path(p["asset"])
obj = model.geom("object_geom").id
table = model.geom("table").id
half = model.geom_size[obj]
triples = np.array(list(combinations(range(10),3)))
with np.load(p["original_poses"]) as original:
    base_c = original["centers"][:,obj]
    base_r = original["rotations"][:,obj]
    floor = original["centers"][2368,table,2]+model.geom_size[table,2]
    assert np.array_equal(original["rotations"][2368,table],np.eye(3))
results=[]
gate=checks[0]
before_native=None
for reg in read(out/"receipt.json"):
    mode=reg["mode"]
    assert reg == read(out/f"receipt-{mode}.json")
    assert (reg["frame"],reg["step"],reg["prefix_commands"]) == (gate["frame_id"],2200,325)
    path=out/f"{mode}.npz"
    assert sha(path)==reg["poses"]
    with np.load(path) as data:
        cs,rs,b,s,g,finger=(data[k] for k in ("centers","rotations","before","samples","gains","finger"))
    assert np.array_equal(finger,[0.,0.]) and s.shape==(241,6,7)
    if mode=="native":
        before_native=b.copy()
        with np.load(p["entry"]) as original:
            assert np.array_equal(cs,original["centers"]) and np.array_equal(rs,original["rotations"])
    else:
        assert mode=="compensated" and np.array_equal(before_native,b)
    assert np.array_equal(s[0,0],b[0]) and np.all(s[:,2]==b[0])
    assert np.array_equal(cs[0],base_c[2200]) and np.array_equal(rs[0],base_r[2200])
    target_offset=b[2]-b[0]
    expected=b[0]+b[4]/g
    if mode=="compensated":
        expected+=target_offset
    assert np.allclose(s[0,3],expected,atol=1e-12,rtol=0)
    pins=[]
    for witness in read(Path(p["witness"]))["results"][:2]:
        x,y,z=witness["world_m"]
        top=z+.00025
        pin_half=np.array([.00025,.00025,(top-floor)/2])
        pin=np.array([x,y,floor+pin_half[2]])
        hits,gaps=[],[]
        for i,(c,r) in enumerate(zip(cs,rs,strict=True)):
            ext=vertical_extent(c,r,half,np.array([x,y]))
            hit=ext is not None and ext[1]>=floor and ext[0]<=top
            assert hit==overlaps(c,r,half,pin,pin_half)
            if ext is not None:
                gaps.append(float((ext[0]-top)*1000))
            if hit:
                hits.append(i)
        pins.append(dict(uv=witness["uv"],first_overlap=min(hits,default=None),count=len(hits),min_gap_mm=min(gaps,default=None)))
    results.append(dict(mode=mode,target_offset_rad=target_offset.tolist(),
                        peak_ctrl_step_rad=float(max(abs(s[0,3]-b[3]))),
                        first_force_change_nm=(s[1,5]-b[5]).tolist(),
                        center_delta_mm=((cs[-1]-cs[0])*1000).tolist(),
                        peak_center_travel_mm=float(max(np.linalg.norm(cs-cs[0],axis=1))*1000),pins=pins))
assert [r["mode"] for r in results]==["native","compensated"]
print(json.dumps(dict(plan=sha(here/"plan.json"),receipt=sha(out/"receipt.json"),branches=results),indent=2))
