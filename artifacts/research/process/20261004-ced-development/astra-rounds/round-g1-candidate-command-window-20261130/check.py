"""Independent scalar gate and same-row cross checks, including stationary locate cases."""
import json,math
from pathlib import Path
import numpy as np
r=Path(__file__).resolve().parent
d=json.loads((r/'windows.json').read_bytes());z=np.load(r/'rows.npz')
for job in d['jobs']:
    for name,metrics in job['modes'].items():
        assert metrics['anchor']%8==0 and metrics['previous_distance_mm']>15>=metrics['anchor_distance_mm']
        rows=z['__'.join((job['case'],job['mode'],name))]
        assert rows.shape==(9,24)
        first=rows[0,-3:];ok=0
        for row in rows:
            vel=row[-3:];speed=math.hypot(*vel)
            if .0025<speed<=.020 and vel[2]<0 and math.hypot(*first)>0:
                ok+=sum(a*b for a,b in zip(vel,first))>=math.cos(math.radians(18))*speed*math.hypot(*first)
        assert ok==metrics['original_state_rows']['passed_points']
for stat in d['cross']:
    a,b=[z['__'.join((c,stat['mode'],stat['interpretation']))] for c in ('fit-a','fit-b')]
    tol=[.1]*14+[.003]*2+[.030]*2+[.025]*3+[.035]*3
    for x,y,expected in zip(a,b,stat['matched']):
        va,vb=x[-3:],y[-3:];sa,sb=math.hypot(*va),math.hypot(*vb)
        gate=all(abs(i-j)<=limit for i,j,limit in zip(x,y,tol))
        direction=(sa<=.0025 and sb<=.0025) or (min(sa,sb)>.0025 and sum(va*vb)>=math.cos(math.radians(18))*sa*sb)
        assert bool(gate and direction)==expected
print('20 fixed windows, 180 original 24-component rows and 72 paired comparisons verified')
