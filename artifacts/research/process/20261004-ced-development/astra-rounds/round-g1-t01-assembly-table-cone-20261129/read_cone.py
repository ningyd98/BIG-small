"""Given cube penetration and tilt, certify the table gap of each attached box."""
import hashlib
import json
import sys
from itertools import product
from pathlib import Path

import numpy as np

here=Path(__file__).resolve().parent
def read(path):
    return json.loads(path.read_bytes())
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
plan=read(here/'plan.json')
pins=plan['input_sha256']
for filename,digest in pins.items():
    assert sha(Path(filename))==digest, filename
def path(suffix):
    return next(Path(f) for f in pins if f.endswith(suffix))
sys.path.insert(0,str(Path(plan['runtime']).resolve()))
from scripts.graduation.g1_complete_cv_geometry import Model

asset=path('.xml')
assert sha(asset)==read(path('/allocation.json'))['asset_sha256']
model=Model(asset)
cube,*parts=model.object
assert cube.name=='object_geom'
signs=np.array(list(product((-1,1),repeat=3)))
vertices=np.array([part.c+signs*part.h for part in parts])
witness=vertices.copy()
witness[:,:,:2]=np.clip(witness[:,:,:2],cube.c[:2]-cube.h[:2],cube.c[:2]+cube.h[:2])
witness[:,:,2]=cube.c[2]-cube.h[2]
delta=vertices-witness
horizontal=np.linalg.norm(delta[:,:,:2],axis=2)
vertical=delta[:,:,2]
assert np.all(vertical>0)
def margin(theta):
    return vertical*np.cos(theta)-horizontal*np.sin(theta)
def limiting(values):
    j,k=np.unravel_index(np.argmin(values),values.shape)
    return dict(body=parts[j].name,corner=int(k),value=float(values[j,k]))
def angle(n):
    return np.arctan2(np.linalg.norm(n[...,:2],axis=-1),n[...,2])

limits={}
for penetration in [0,.001]:
    assert vertical.min()>penetration
    critical=np.arccos(penetration/np.hypot(vertical,horizontal))-np.arctan2(horizontal,vertical)
    c=limiting(critical); t=c['value']
    assert abs(margin(t).min()-penetration)<1e-12 and margin(t+1e-6).min()<penetration
    limits[str(penetration)]=dict(limiter=c,maximum_tilt_deg=float(np.degrees(t)))

local=path('/local-clearance.json')
assert sha(local)==read(path('/local-clearance-seal.json'))['local_clearance_sha256']
optics={}
for row in read(local)['rows']:
    tick=row.get('physics_step')
    if tick not in (1840,1848) or row['phase']!='FEEDBACK':
        continue
    pose=row['evidence']['payload_observation']['pose']
    assert pose['frame_id']==row['frame_id'] and pose['checksum_sha256']==row['checksum_sha256']
    tilt=angle(np.array(pose['rotation'])[2])
    upper=tilt+pose['rotation_error_rad']
    observation=row['evidence']['payload_observation']['evidence']
    assert observation['support_surface_visible']
    cube_low=float(observation['cube_bottom_interval_m'][0])
    optics[tick]=dict(reported_cube_bottom_interval_m=observation['cube_bottom_interval_m'],
        current_gap_above_observed_support_lower_m=float(cube_low+margin(upper).min()),frame=row['frame_id'],tilt_upper_deg=float(np.degrees(upper)),estimated_tilt_deg=float(np.degrees(tilt)),
        current_relative_lower_m=limiting(margin(upper)),status=row['status'])

floor=float(model.table.c[2]+model.table.h[2]);stops={}
for seal_file in [Path(f) for f in pins if f.endswith('/native/seal.json')]:
    seal=read(seal_file)
    for key,entry in seal['branches'].items():
        tick=int(key)
        arch=seal_file.parent/entry['state_file']
        assert sha(arch)==entry['state_sha256']
        with np.load(arch,allow_pickle=False) as d:
            n=seal['geom_names'].index(cube.name)
            pos=d['geom_positions_m'];rot=d['geom_rotations'].reshape(241,-1,3,3)
            assert np.allclose(d['time_s'],(tick+np.arange(241))/240,atol=1e-9,rtol=0)
            axis=rot[:,n,2,:]
            bottom=pos[:,n,2]-abs(axis)@cube.h
            tilt=angle(axis)
            indices=[seal['geom_names'].index(b.name) for b in parts]
            exact=pos[:,indices,2,None]+np.einsum('tbk,bvk->tbv',rot[:,indices,2,:],signs[None,:,:]*np.array([b.h for b in parts])[:,None,:])
            lower=bottom[:,None,None]+np.array([margin(t) for t in tilt])
            assert np.all(lower<=exact+1e-12)
            i,j,k=np.unravel_index(np.argmin(exact),exact.shape)
            penetration=max(0,float((floor-bottom).max()))
            result=dict(max_sampled_tilt_deg=float(np.degrees(tilt.max())),max_sampled_cube_penetration_m=penetration,
                actual_min_table_gap_m=float(exact[i,j,k]-floor),limiting_body=parts[j].name,limiting_corner=int(k),
                limiting_offset=int(i),conditional_window_lower_m=float(margin(tilt.max()).min()-penetration))
            if tick==1840:
                idx=next(j for j,g in enumerate(parts) if g.name=='g1_dual_id8_plate')
                loss=exact[0,idx]-exact[:,idx]; bad=np.argwhere(loss>.002614850)
                first=int(bad[:,0].min())
                result['ID8_first_displacement_breach_offset']=first
                result['ID8_first_displacement_breach_corner']=int(bad[0,1])
                result['ID8_table_gap_at_first_breach_m']=float(exact[first,idx].min()-floor)
            stops[tick]=result
assert set(optics)=={1840,1848} and len(stops)==8
print(json.dumps(dict(critical=limits,optical=optics,stop_windows=stops),indent=2,allow_nan=False))
