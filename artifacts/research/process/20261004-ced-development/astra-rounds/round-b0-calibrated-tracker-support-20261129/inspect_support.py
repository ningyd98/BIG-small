"""Compare archived tracker predicates, then audit their raster support."""
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np

from cloud_edge_robot_arm.research.freeze_evidence import _registered_observation
from cloud_edge_robot_arm.vision.tracking import OpenCVTargetTracker

here = Path(__file__).resolve().parent
plan = json.loads((here / 'plan.json').read_bytes())
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

for fname, expected in plan['input_sha256'].items():
    assert sha(Path(fname)) == expected, fname
cap = next(Path(f).parent for f in plan['input_sha256'] if f.endswith('/capture/receipt.json'))
receipt = json.loads((cap/'receipt.json').read_bytes())
seeds = json.loads((cap.parent/'rgb-seeds.json').read_bytes())
recipe = {'original_pixel_target':seeds['target']['pixel'], 'original_pixel_destination':seeds['destination']['pixel'], 'top_grasp_support_height_m':0.0}
rows = []
masks = []
for meta in receipt['frames']:
    folder = cap/meta['folder']
    for name in ['observation.json','rgb.png','depth.f32','valid_mask.u8']:
        assert sha(folder/name) == receipt['files_sha256'][str((folder/name).relative_to(cap))]
    obs = _registered_observation(folder)
    assert (obs.frame_id,obs.checksum_sha256,obs.sim_time_s)==(meta['frame_id'],meta['checksum_sha256'],meta['sim_time_s'])
    assert obs.calibration_version=='cd829a8ce0d7de5d'
    assert obs.valid_mask_bytes()==(folder/'valid_mask.u8').read_bytes()
    row = {'step':meta['step'],'frame_id':obs.frame_id}
    for mode,bound in [('control',None),('bounded',.0001)]:
        diag = {}
        try:
            tracker = OpenCVTargetTracker._inspect_frozen_geometry(obs, recipe | {'depth_error_bound_m':bound},diag)
        except ValueError as exc:
            row[mode+'_error'] = str(exc)
        else:
            if mode=='control':
                target=tracker.initial['mask'].copy()
                ring=(cv2.dilate(target.astype('u1'),np.ones((3,3),'u1'))>0)&~target
                masks.append({'target':target,'target_ring':ring,'destination':tracker.destination['mask'].copy()})
        row[mode] = {k:{key:v[key] for key in ['status','reason']} for k,v in diag.items()}
    rows.append(row)
assert len(masks)==len(rows)==11
for meta,row,groups in zip(receipt['frames'],rows,masks,strict=True):
    folder = cap/meta['folder']
    source=folder/'instance_geom_ids.i32'
    assert sha(source)==receipt['files_sha256'][str(source.relative_to(cap))]
    ids=np.fromfile(source,'<i4').reshape(240,320)
    labels=json.loads((folder/'observation.json').read_bytes())['instance_labels']
    depth=np.fromfile(folder/'depth.f32','<f4').reshape(ids.shape)
    audit={}
    for name,mask in groups.items():
        support={}
        for idx in np.unique(ids[mask]):
            sel=mask & (ids==idx)
            inner=cv2.erode((ids==idx).astype('u1'),np.ones((5,5),'u1')).astype(bool)
            vals,n=np.unique(depth[sel],return_counts=True)
            support[labels[str(idx)]]={'pixels':int(sel.sum()),'same_face_5x5':int((sel&inner).sum()),'depth_m_counts':dict(zip(map(str,vals.tolist()),n.tolist(),strict=True))}
        audit[name]=support
    row['offline_support']=audit
print(json.dumps(rows,indent=2,allow_nan=False))
