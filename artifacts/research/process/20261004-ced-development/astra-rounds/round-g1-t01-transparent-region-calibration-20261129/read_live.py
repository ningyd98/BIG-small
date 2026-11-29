"""Check seals, every camera frame, the entry guard and stop before integration."""
import json
from pathlib import Path
from hashlib import sha256
from cloud_edge_robot_arm.vision.observations import RGBDObservation

here=Path(__file__).resolve().parent
def read(path,expected=None):
    blob=path.read_bytes()
    if expected:
        assert sha256(blob).hexdigest()==expected
    return json.loads(blob)
plan=read(here/'live-plan.json')
for path,digest in plan['inputs'].items():
    assert sha256(Path(path).read_bytes()).hexdigest()==digest
root=Path('experiments/results/g1-complete-cv-repair-20261125')
case=root/'batches'/plan['label']/'cvfix-t01'
raw=case/'instance'
receipt=read(raw/'receipt.json')
a=read(case/'allocation.json',receipt['allocation_sha256'])
assert read(case/'attempt.json',receipt['claim_sha256'])['attempt']==1
tree=root/'builds'/a['runtime_build_sha256']/'runtime-source'
lock=read(tree/'runtime-build.json',a['runtime_build_sha256'])
file='scripts/graduation/g1_t01_fixed_solver_entry.json'
old=read(tree/file,lock['runtime_files_sha256'][file])
seal=read(raw/'acquisition-seal.json',receipt['capture_sha256'])
run=read(raw/'run.json',seal['run_sha256'])
idx=read(raw/'pixel-index.json',seal['index_sha256'])
for item in idx['frames']:
    f=RGBDObservation.model_validate(read(raw/item['file'],item['file_sha256']))
    assert f.frame_id==item['frame_id'] and f.checksum_sha256==item['checksum_sha256']
local=read(raw/'local-clearance-seal.json')
assert local['acquisition_seal_sha256']==receipt['capture_sha256']
rows=read(raw/'local-clearance.json',local['local_clearance_sha256'])['rows']
repaired,=[r for r in rows if r['physics_step']==184 and r['phase']=='FEEDBACK']
trace=read(case/'lift-qualification-trace.json')
assert trace['entry_observable_source_sha256']==old['source_sha256']
frames=trace['frames']
assert len(frames)==1 and frames[0]['phase']=='PRE' and not trace['before_integrations']
assert run['safe_stop']['success'] and run['safe_stop']['details']['physics_steps']==0
print(json.dumps(dict(receipt_sha256=sha256((raw/'receipt.json').read_bytes()).hexdigest(),
    generation=a['runtime_build_sha256'],calibration_sha256=a['calibration_sha256'],acquisition_sha256=receipt['capture_sha256'],
    trace_sha256=sha256((case/'lift-qualification-trace.json').read_bytes()).hexdigest(),
    steps=receipt['actual_physics_steps'],camera=read(case/'qualification-native-camera.json'),stored=len(idx['frames']),
    actions=[(r['skill'],r['status']) for r in run['actions']],original_refusal_recheck=repaired['status'],
    prior_entry_step=old['step'],new_entry_step=frames[0]['state']['physics_step'],entry_optical_status=frames[0]['status'],
    integrations_after_entry=len(trace['before_integrations']),stop=receipt['stop'],safe_stop=run['safe_stop']['details'],
    formal=0,hardware=0,remote=0),indent=2))
