"""Check every observed endpoint against the passive reference and both enclosures."""
import hashlib
import json
import math
from pathlib import Path

here=Path(__file__).resolve().parent
def read(p):
    return json.loads(p.read_bytes())
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def lines(p):
    return [json.loads(line) for line in p.read_bytes().splitlines()]
plan=read(here/'plan.json')
amend=read(here/'comparison-amendment.json')
out=Path(amend['private_output'])
r=read(out/'receipt.json')
assert r['driver_sha256']==sha(here/'measure.py') and r['trace_sha256']==sha(out/'physical.jsonl') and r['skill_sha256']==sha(out/'skill.json')
assert all(sha(Path(f))==digest for f,digest in plan['input_sha256'].items())
rows=lines(out/'physical.jsonl')
assert [row['step'] for row in rows]==list(range(120,1321))
passive=next(Path(f) for f in plan['input_sha256'] if f.endswith('/capture/physical.jsonl'))
control={row['step']:row for row in lines(passive)}
prior=next(Path(f) for f in plan['input_sha256'] if f.endswith('dynamics-01/physical.jsonl'))
for row,old in zip(rows,lines(prior)):
    assert all(row[k]==v for k,v in old.items() if k!='monotonic_ns')
zero=[]
for row in rows:
    c=control[row['step']]
    for k in ('object_center_m','object_rotation_row_major','object_velocity','contacts','sim_time_s'):
        assert row[k]==c[k],(row['step'],k)
    assert min(row['primitive_gap_m'])>0 and min(row['box_gap_m'])>0
    for i,v in enumerate(row['native_gap_m']):
        if v<=0:
            zero.append(dict(step=row['step'],geom=row['geom_names'][i],native=v,
                             box=row['box_gap_m'][i],primitive=row['primitive_gap_m'][i]))
assert zero[0]['step']==737 and zero[0]['geom']=='hand' and r['exposures']==[0,120,1320]
skill=read(out/'skill.json')
assert skill['success'] and skill['details']['physics_steps']==r['return_step']-120
initial=rows[0]['object_center_m']
report=dict(trace_sha256=r['trace_sha256'],receipt_sha256=sha(out/'receipt.json'),skill_sha256=r['skill_sha256'],
    first_registration_failure=amend['first_failure'],actual_exposures=r['exposures'],samples=len(rows),
    all_object_states_match_passive=True,first_nonpositive_native=zero[0],nonpositive_native_count=len(zero),
    min_compiler_box_gap_m=min(min(v['box_gap_m']) for v in rows),
    min_primitive_gap_m=min(min(v['primitive_gap_m']) for v in rows),
    max_object_center_displacement_m=max(math.dist(initial,v['object_center_m']) for v in rows),
    max_sampled_object_linear_speed_m_s=max(math.hypot(*v['object_velocity'][:3]) for v in rows),
    final_step=r['final_step'],return_step=r['return_step'],skill=skill['details'],observed_s=rows[-1]['sim_time_s']-rows[0]['sim_time_s'],
    software_formal_acceptance=False,formal_trials=0)
print(json.dumps(report,indent=2,allow_nan=False))
