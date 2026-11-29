"""Verify the training receipts and the calibration decision at the first refusal."""
import hashlib
import json
from pathlib import Path

import numpy as np
from scripts.graduation.g1_complete_cv_calibrate import axial, plane_map
from scripts.graduation.g1_complete_cv_geometry import Model
from cloud_edge_robot_arm.vision.observations import RGBDObservation

here=Path(__file__).resolve().parent
root=Path('experiments/results/g1-complete-cv-repair-20261125')
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path,expected=None):
    if expected:
        assert sha(path)==expected
    return json.loads(path.read_bytes())
plan=read(here/'plan.json')
fix=read(here/'startup-amendment.json')
for path,value in plan['inputs'].items():
    assert sha(Path(path))==value
case=root/'batches'/fix['label']/'cvfix-t01'
raw=case/'instance'
r=read(raw/'receipt.json')
claim=read(case/'attempt.json',r['claim_sha256'])
allocation=read(case/'allocation.json',r['allocation_sha256'])
assert claim['attempt']==1 and read(raw/'solver-reset.json')['noslip_iterations']==5
read(raw/'backend-commands.json',r['full_commands_sha256'])
acq=read(raw/'acquisition-seal.json',r['capture_sha256'])
run=read(raw/'run.json',acq['run_sha256'])
idx=read(raw/'pixel-index.json',acq['index_sha256'])
lc=read(raw/'local-clearance-seal.json')
assert lc['acquisition_seal_sha256']==r['capture_sha256']
rows=read(raw/'local-clearance.json',lc['local_clearance_sha256'])['rows']
assert all(q['status']=='CLEAR' for q in rows[:-1]) and rows[-1]['status']=='BLOCKED'
uv,=rows[-1]['evidence']['depth']['unmatched_pixels_uv']
x,y=uv
cal=Path(allocation['calibration_directory'])
manifest=read(cal/'manifest.json',allocation['calibration_sha256'])
zmap=manifest['maps']['table']
assert sha(cal/zmap['depth_file'])==zmap['depth_sha256']
control=[]
for row in manifest['frames']:
    if row['role']=='table':
        f=RGBDObservation.model_validate(read(cal/row['file'],row['sha256']))
        control.append(float(axial(f)[y,x]))
expected=float(plane_map(f,Model(Path(allocation['geometry']['asset_path'])),False)[y,x])
live=[]
for fi in idx['frames']:
    f=RGBDObservation.model_validate(read(raw/fi['file'],fi['file_sha256']))
    assert f.checksum_sha256==fi['checksum_sha256'] and f.calibration_version==allocation['geometry']['camera']['calibration_version']
    live.append(dict(step=fi['physics_step'],label=fi['label'],depth_m=float(axial(f)[y,x])))
safe=run['safe_stop']
assert safe['success'] and safe['details']['physics_steps']==0
print(json.dumps(dict(receipt_sha256=sha(raw/'receipt.json'),generation=allocation['runtime_build_sha256'],
    batch_sha256=r['batch_sha256'],acquisition_sha256=r['capture_sha256'],calibration_sha256=allocation['calibration_sha256'],
    attempt_sha256=r['claim_sha256'],command_sha256=r['full_commands_sha256'],camera=read(case/'qualification-native-camera.json'),
    actual_steps=r['actual_physics_steps'],captured_frames=len(live),first_refusal=r['stop'],last_clear=rows[-2]['physics_step'],
    safe_stop=safe['details'],estop=safe['state_after']['estop_engaged'],collision=safe['state_after']['collision_detected'],
    uv=uv,depth_evidence=rows[-1]['evidence']['depth'],expected_plane_m=expected,
    table_series_m=control,median_m=float(np.median(control)),registered_m=float(np.load(cal/zmap['depth_file'])[y,x]),
    observed=live,formal=0,independent_score=0),indent=2))
