"""Static-only source and role checks, independent of simulator libraries."""
import ast
import hashlib
import json
from pathlib import Path

d=Path(__file__).resolve().parent
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
plan=json.loads((d/'plan.json').read_bytes())
training=json.loads((d/'train-inputs.json').read_bytes())
assert len(plan['input_sha256'])==11
for name,expected in (plan['input_sha256']|training).items(): assert sha(Path(name))==expected,name
for name in training:
    assert not any(s in name for s in ['/batch/','owner-evidence','qualification-stationary','other-fit.json'])
tree=next(Path(n).parent for n in training if n.endswith('/runtime-build.json'))
members=json.loads((tree/'runtime-build.json').read_bytes())['runtime_files_sha256']
assert len(members)==620 and all(sha(tree/n)==h for n,h in members.items())
for f in ['train.py','read_training.py','validate.py']:
    source=(d/f).read_text(); compile(source,f,'exec')
    if f!='validate.py':
        assert all(s not in source for s in ['owner-evidence','qualification-stationary','batch/b03-q','validate.py'])
teacher=next(Path(n) for n in training if n.endswith('/handoff-physics-native.py'))
functions={f.name:f for f in ast.parse(teacher.read_bytes()).body if isinstance(f,ast.FunctionDef)}
assert 'VisualServoSession' in ast.unparse(functions['execute'])
assert plan['future_ceiling']['total_steps']==1600+24+25*240
assert plan['fixture_center_m']==[.444,.004,.035] and plan['seed']==91261
print(json.dumps(dict(original_inputs=11,training_inputs=len(training),runtime_members=620,compiled_entries=3,reset=0,steps=0,exposures=0)))
