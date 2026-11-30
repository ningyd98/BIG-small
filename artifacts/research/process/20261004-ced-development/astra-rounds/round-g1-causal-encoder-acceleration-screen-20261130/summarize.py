import json
from collections import Counter
from pathlib import Path
r=Path(__file__).resolve().parent
assert (r/'primary.json').read_bytes()==(r/'cold.json').read_bytes()
j=json.loads((r/'primary.json').read_bytes());out={}
for row in j['first']:
    d=out.setdefault(row['method'],{}).setdefault(row['pose'],dict(status={},first_registered_hit=None))
    d['status'][row['status']]=d['status'].get(row['status'],0)+1
    if row['status']!='NO_HIT' and d['first_registered_hit'] is None:d['first_registered_hit']=row
for method in out:assert len(out[method])==9
for key,d in j['matrices'].items():
    for c in d.values():assert sum(c[k] for k in ('TN','FP','FN','TP','missing_past','missing_future'))==c['scheduled']
for row in j['first']:
    if row['method']=='acceleration' and row['status']=='OBSERVED':
        print(row['course'],row['pose'],row['step'],row['actual_safe'],row['actual_templates'],file=__import__('sys').stderr)
print(json.dumps(out,indent=2))
