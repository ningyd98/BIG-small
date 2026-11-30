"""Scalar check of all held-back native error decisions and the fixed candidate margins."""
import json,sys,math
from pathlib import Path
r=Path(__file__).resolve().parent
caps=json.loads((r/'design.json').read_bytes())['phase_max_abs_q_dq_P_norm_V']
d=json.loads((r/'read-1/result.json').read_bytes());h=json.loads((r/'read-1/fit-c-all-steps.json').read_bytes())
assert [x['step'] for x in h]==list(range(d['info']['fit-c']['start']+11,d['info']['fit-c']['end']+1))
for row in h:
    bad=[i for i,(v,b) in enumerate(zip(row['actual_errors'],caps[str(row['phase'])])) if v>b]
    assert bad==row['failed_columns'] and row['passed']==(not bad)
for j in d['candidate']:
    for row in j['rows']:
        u=caps[str(row['phase'])][-1]*1000;s=math.hypot(*row['command_velocity_m_s'])*1000
        assert math.isclose(row['upper_margin_mm_s'],20-s-u)
        assert u>s and row['cone_deg']==180 and row['down_margin_mm_s']<0
first=next(x for x in h if x['in_domain'] and not x['passed'])
print(json.dumps(dict(total=len(h),complete=sum(x['passed'] for x in h),first_in_domain_fail=first['step'],
    TCP_speed_vector_exceedances=sum(x['actual_errors'][-1]>caps[str(x['phase'])][-1] for x in h),
    candidate_rows=sum(len(j['rows']) for j in d['candidate'])),sort_keys=True))
