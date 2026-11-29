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
assert read(out/'receipt.json') == dict(checked=113, commands=362, steps=2608, poses=sha(out/'poses.npz'))
raw = Path(p['raw'])
key = 'g1-lift-grid-04/native-commands.json'
assert read(raw/'seal.json')[key] == sha(raw/key)
for a,b in zip(read(raw/key),read(out/'commands.json'),strict=True):
    assert {k:v for k,v in a.items() if k!='episode_id'} == {k:v for k,v in b.items() if k!='episode_id'}
model = mujoco.MjModel.from_xml_path(p['asset'])
obj = model.geom('object_geom').id
table = model.geom('table').id
assert model.geom_type[obj] == model.geom_type[table] == mujoco.mjtGeom.mjGEOM_BOX
half = model.geom_size[obj]
triples = np.array(list(combinations(range(10),3)))
results = []
for label,path in [('straight',Path(p['original_poses'])),('delayed',out/'poses.npz')]:
    with np.load(path) as data:
        centers,rotations = data['centers'][2368:],data['rotations'][2368:]
    assert len(centers) == len(rotations) == 241
    assert np.all(rotations[:,table] == np.eye(3))
    floor = centers[0,table,2] + model.geom_size[table,2]
    assert np.all(centers[:,table] == centers[0,table])
    for witness in read(Path(p['witness']))['results'][:2]:
        x,y,z = witness['world_m']
        top = z + .00025
        pin_half = np.array([.00025,.00025,(top-floor)/2])
        pin = np.array([x,y,floor+pin_half[2]])
        contact, gaps = [], []
        for i,(c,r) in enumerate(zip(centers[:,obj],rotations[:,obj],strict=True)):
            extent = vertical_extent(c,r,half,np.array([x,y]))
            hit = extent is not None and extent[1]>=floor and extent[0]<=top
            assert hit == overlaps(c,r,half,pin,pin_half)
            if hit:
                contact.append(i)
            if extent is not None:
                gaps.append((float(extent[0]-top),i))
        worst,offset = min(gaps)
        lift = max(0.,-worst)
        for c,r in zip(centers[:,obj],rotations[:,obj],strict=True):
            assert not overlaps(c+[0,0,lift+1e-6],r,half,pin,pin_half)
        if lift>1e-6:
            assert overlaps(centers[offset,obj]+[0,0,lift-1e-6],rotations[offset,obj],half,pin,pin_half)
        results.append(dict(track=label,uv=witness['uv'],first_overlap=min(contact,default=None),
                            overlap_count=len(contact),footprint_overlap_count=len(gaps),worst_offset=offset,
                            minimum_vertical_gap_mm=worst*1000,vertical_translation_infimum_mm=lift*1000))
print(json.dumps(dict(inputs=sha(here/'plan.json'),native=read(out/'receipt.json'),results=results),indent=2))
