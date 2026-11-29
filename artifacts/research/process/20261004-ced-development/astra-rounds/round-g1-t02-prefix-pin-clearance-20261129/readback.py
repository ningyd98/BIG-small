"""Check the archived static needle against the complete no-needle object prefix."""
import hashlib
from itertools import groupby
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import mujoco
import numpy as np

here = Path(__file__).parent
inputs = json.loads((here/"plan.json").read_bytes())["inputs"]
for name, digest in inputs.items():
    assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest
def source(suffix):
    path, = [Path(n) for n in inputs if n.endswith(suffix)]
    return path

xml = source("/physically_added_tip.xml")
assert inputs[str(xml)] == json.loads(source("/original-camera-alias.public.json").read_bytes())["physical_tip_xml_sha256"]
scene = ET.parse(xml)
pin = scene.find("./worldbody/geom[@name='diagnostic_pin']")
cube = scene.find(".//geom[@name='object_geom']")
assert pin.get("type")==cube.get("type")=="box" and set(pin.attrib).isdisjoint({"quat","euler","axisangle","xyaxes","zaxis"})
p = np.fromstring(pin.get("pos"),sep=" ")
a = np.fromstring(cube.get("size"),sep=" ")
b = np.fromstring(pin.get("size"),sep=" ")
# Use native box distance on a geometry-only model. The original full assembly stays frozen.
model = mujoco.MjModel.from_xml_string(f'<mujoco><worldbody><geom type="box" pos="{pin.get("pos")}" size="{pin.get("size")}"/><body><freejoint/><geom type="box" size="{cube.get("size")}"/></body></worldbody></mujoco>')
data = mujoco.MjData(model)
axes = np.eye(3)
ambiguous_distance_count = 0
def gap(c, R):
    global ambiguous_distance_count
    cross = np.cross(R.T[:,None,:],axes[None,:,:]).reshape(9,3)
    candidates = np.vstack((R.T,axes,cross))
    norms = np.linalg.norm(candidates,axis=1)
    n = candidates[norms>1e-12]/norms[norms>1e-12,None]
    margin = np.max(np.abs(n@(p-c))-np.abs(n@R)@a-np.abs(n)@b)
    data.qpos[:3]=c
    mujoco.mju_mat2Quat(data.qpos[3:7],R.ravel())
    mujoco.mj_fwdPosition(model,data)
    native=mujoco.mj_geomDistance(model,data,0,1,2.,None)
    contacts = any(contact.dist < 0 for contact in data.contact)
    if native == 0 and margin > 0:
        ambiguous_distance_count += 1
    assert abs(margin)>1e-10 and contacts==(margin<0), (margin,native,contacts)
    if native != 0:
        assert (native<0)==contacts
    return float(margin*1000)

truth=json.loads(source("/offline-truth.json").read_bytes())
receipt=json.loads(source("/receipt.json").read_bytes())
assert truth["episode"]==receipt["physical_reset"]["episode_id"] and truth["allocation_sha256"]==receipt["allocation_sha256"]
samples=truth["samples"]
assert len(samples)==receipt["actual_physics_steps"]+1==2113
values=[]
z0=samples[0]["object_position_m"][2]
first_high=next(i for i,s in enumerate(samples) if s["object_position_m"][2]-z0>=.05)
for i,s in enumerate(samples):
    assert s["physics_step"]==i and s["episode_id"]==truth["episode"]
    np.testing.assert_array_equal(s["object_half_extent_m"],a)
    values.append(gap(np.array(s["object_geom_position_m"]),np.array(s["object_geom_rotation_row_major"]).reshape(3,3)))
with np.load(source("/observed-2112.npz"),allow_pickle=False) as br:
    control=[gap(c[10],R[10]) for c,R in zip(br["centers"],br["rotation"],strict=True)]
assert next(i for i,x in enumerate(control) if x<0)==176
def intervals(v):
    return [dict(overlap=bool(sign),first=g[0],last=g[-1],count=len(g))
            for sign,group in groupby(range(len(v)),key=lambda i:v[i]<0) if (g:=list(group))]
feedback=json.loads(source("/local-clearance.json").read_bytes())["rows"]
high_feedback=[s["physics_step"] for s in feedback if s["skill"]=="LIFT" and s["phase"]=="FEEDBACK" and s["physics_step"]>=first_high]
print(json.dumps(dict(samples=len(values),controls=len(control),separated_native_zero_count=ambiguous_distance_count,prefix_intervals=intervals(values),
    stop_intervals=intervals(control),reset_margin_mm=values[0],terminal_margin_mm=values[-1],
    first_high_step=first_high,first_high_margin_mm=values[first_high],first_high_feedback=min(high_feedback),
    high_feedback_count=len(high_feedback),high_feedback_with_strict_object_pin_prefix=sum(min(values[:s+1])>0 for s in high_feedback),
    minimum_prefix_margin_mm=min(values),minimum_step=values.index(min(values))),indent=2))
