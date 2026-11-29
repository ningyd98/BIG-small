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
original=Path(p["original_branches"])
original_receipts=read(original/"receipt.json")
with np.load(p["entry_control"]) as entry:
    delta=entry["before"][2]-entry["before"][0]
    entry_cs,entry_rs=entry["centers"],entry["rotations"]
index_key="g1-lift-grid-04/rgbd-index.json"
assert sha(raw/index_key)==read(raw/"seal.json")[index_key]
rows=read(raw/index_key)["rows"]
start=next(row["robot"]["tcp_position_m"] for row in rows if row["skill"]=="MOVE_TO_REGION")
direction=np.array([.2,.25])-start[:2]
direction/=np.linalg.norm(direction)

def travel(cs):
    displacement=(cs-cs[0])*1000
    return dict(max_forward_mm=float(max(displacement[:,:2]@direction)),
                max_horizontal_mm=float(max(np.linalg.norm(displacement[:,:2],axis=1))),
                max_down_mm=float(-min(displacement[:,2])))
results=[]
for reg,gate in zip(read(out/"receipt.json"),checks,strict=True):
    step = reg["step"]
    assert reg == read(out/f"receipt-{step}.json")
    assert (reg["frame"],step,reg["prefix_commands"]) == (gate["frame_id"],gate["step"],gate["command_seq"])
    path = out/f"stop-{step}.npz"
    assert sha(path) == reg["poses"]
    with np.load(path) as data:
        cs,rs=data["centers"][:,obj],data["rotations"][:,obj]
        assert np.array_equal(data["delta"],delta) and np.array_equal(data["finger"],[0.,0.])
        samples=data["samples"]
        assert samples.shape==(241,6,7) and np.all(samples[:,2]==data["before"][0])
        assert np.allclose(samples[0,3],samples[0,0]+samples[0,4]/data["gains"]+delta,rtol=0,atol=1e-12)
    assert cs.shape==(241,3) and rs.shape==(241,3,3)
    assert np.array_equal(cs[0],base_c[step]) and np.array_equal(rs[0],base_r[step])
    if step==2200:
        assert np.array_equal(cs,entry_cs) and np.array_equal(rs,entry_rs)
    old=original/f"stop-{step}.npz"
    old_reg,=[r for r in original_receipts if r["step"]==step]
    assert sha(old)==old_reg["poses"] and old_reg["frame"]==reg["frame"]
    with np.load(old) as data:
        orig=travel(data["centers"])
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
    results.append(dict(step=step,original_gate=gate["verdict"]["status"],prefix_commands=reg["prefix_commands"],native_travel=orig,compensated_travel=travel(cs),pins=pins))
print(json.dumps(dict(plan=sha(here/"plan.json"),receipt=sha(out/"receipt.json"),branches=results),indent=2))
