from pathlib import Path
import json
import numpy as np
r=Path(__file__).resolve().parent
a,b=[json.loads((r/f).read_bytes()) for f in ('analytic.json','difference.json')]
out={}
for case,x in a.items():
    y=b[case];ep=x['rows'][-1]
    diff=max(np.abs(np.array(p['parts'])-q['parts']).max() for p,q in zip(x['rows'],y['rows'],strict=True))
    assert diff<1e-7 and x['rank']==y['rank'] and x['rank'][0]==2
    last=x['commands'][-1];prev=x['commands'][-2]
    assert last['dominant']==prev['dominant']==2 and abs(last['acc_rad_s2'][1]-.5/.3)<1e-11
    assert ep['angle_deg']>18 and abs(np.linalg.norm(ep['v'])-ep['speed'])<1e-10
    if case=='fit-b':assert ep['speed']<=2.5
    if case=='fit-c':assert 2.5<ep['speed']<=20 and ep['v'][2]<0
    out[case]=dict(max_jacobian_crosscheck_mm_s=diff,rank=x['rank'],max_analytic_sum_error_mm_s=max(p['sum_residual'] for p in x['rows']),
                   final_velocity=ep['v'],final_angle_deg=ep['angle_deg'],final_speed=ep['speed'])
print(json.dumps(out,indent=2))
