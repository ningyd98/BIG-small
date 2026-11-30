from collections import Counter
from pathlib import Path
import json,hashlib
r=Path(__file__).resolve().parent
plan=json.loads((r/'plan.json').read_text())
for p,h in plan['inputs'].items():
    assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
p=next(Path(p) for p in plan['inputs'] if p.endswith('/paired-results.public.json'))
j=json.loads(p.read_bytes())
rows=j['cases']
assert len({x['episode'] for x in rows})==len(rows)==j['allocated_slots']
assert all(x['acquired'] and x['joint_success']==(x['online_success'] and x['physical_success']) for x in rows)
out={}
for arm in sorted({x['arm'] for x in rows}):
    a=[x for x in rows if x['arm']==arm]
    out[arm]=dict(allocated=len(a),joint=sum(x['joint_success'] for x in a),physical=sum(x['physical_success'] for x in a),online=sum(x['online_success'] for x in a),first_stop=dict(Counter(x['stop']['actual_stop']['skill'] for x in a)),feedback=dict(Counter(x['first_unaccepted_feedback']['reason'] for x in a)))
assert len({x['group'] for x in rows})==4
print(json.dumps(out,sort_keys=True,indent=2))
