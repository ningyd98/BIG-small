"""Attribute vertical motion of a grasped box to translation, rotation and relative motion."""
import hashlib
import json
from pathlib import Path

import mujoco
import numpy as np


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def components(origin, rotation, center):
    # Keep the initial lever fixed in hand coordinates, then compare with the observed center.
    lever=rotation[0].T@(center[0]-origin[0])
    rigid_lever=rotation@lever
    relative=center-origin-rigid_lever
    terms=np.stack((origin-origin[0],rigid_lever-rigid_lever[0],relative-relative[0]),axis=1)
    assert np.allclose(terms.sum(axis=1),center-center[0],rtol=0,atol=2e-15)
    return -1000*terms[:,:,2]


here=Path(__file__).resolve().parent
p=read(here/'plan.json')
for f,h in p['inputs'].items():
    assert sha(Path(f))==h
seal_path=Path(p['seal'])
seal=read(seal_path)
model=mujoco.MjModel.from_xml_path(p['asset'])
hand,left,right,box,table=[model.geom(name).id for name in ('hand','left_finger_geom','right_finger_geom','object_geom','table')]
tcp=model.site('tcp').id
assert model.site_bodyid[tcp]==model.geom_bodyid[hand]
local_rot=np.empty(9)
mujoco.mju_quat2Mat(local_rot,model.geom_quat[hand])
lever=local_rot.reshape(3,3).T@(model.site_pos[tcp]-model.geom_pos[hand])
rows=[]
for key,slot in seal['branches'].items():
    f=seal_path.parent/slot['state_file']
    cfile=seal_path.parent/slot['contact_file']
    assert sha(f)==slot['state_sha256'] and sha(cfile)==slot['contact_sha256']
    contacts=read(cfile)
    with np.load(f) as ar:
        pos=ar['geom_positions_m']
        rot=ar['geom_rotations'].reshape(241,model.ngeom,3,3)
    grip=rot[:,hand]
    center=pos[:,box]
    tip=pos[:,hand]+grip@lever
    mid=(pos[:,left]+pos[:,right])/2
    width=np.linalg.norm(pos[:,left]-pos[:,right],axis=1)
    terms=components(tip,grip,center)
    fingers=components(mid,grip,center)
    bottom=center[:,2]-np.abs(rot[:,box,2,:])@model.geom_size[box]
    floor=pos[:,table,2]+model.geom_size[table,2]
    assert np.all(rot[:,table]==np.eye(3))
    touch=next(i for i,c in enumerate(contacts) if ['object_geom','table'] in c)
    assert all(['left_finger_geom','object_geom'] in c and ['object_geom','right_finger_geom'] in c for c in contacts)
    relative_rot=grip.transpose(0,2,1)@rot[:,box]
    angles=np.rad2deg(np.arccos(np.clip(((relative_rot*relative_rot[0]).sum(axis=(1,2))-1)/2,-1,1)))
    stages={}
    for label,i in [('pre_contact',touch-1),('first_contact',touch),('max_drop',int(np.argmin(center[:,2]))),('end',240)]:
        stages[label]=dict(offset=i,center_drop_mm=float(1000*(center[0,2]-center[i,2])),tcp_translation_drop_mm=float(terms[i,0]),lever_rotation_drop_mm=float(terms[i,1]),relative_to_hand_drop_mm=float(terms[i,2]),relative_to_finger_mid_drop_mm=float(fingers[i,2]),jaw_spacing_change_mm=float(1000*(width[i]-width[0])),relative_rotation_deg=float(angles[i]),bottom_table_gap_mm=float(1000*(bottom[i]-floor[i])))
    rows.append(dict(branch=key,stages=stages))
print(json.dumps(dict(plan_sha256=sha(here/'plan.json'),branches=rows),indent=2))
