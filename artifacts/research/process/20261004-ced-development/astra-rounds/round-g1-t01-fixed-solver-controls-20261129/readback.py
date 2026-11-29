"""Compare identical requests in two fixed-contact-model trajectory pairs."""
import json
import hashlib
from pathlib import Path
import numpy as np

def read(p):
    return json.loads(p.read_bytes())
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
here=Path(__file__).resolve().parent
p=read(here/'plan.json')
for f,h in p['sha256'].items():
    assert sha(Path(f))==h
out=Path(p['output'])
seal=read(out/'seal.json')
assert seal['plan']==sha(here/'plan.json') and seal['driver']==sha(here/'measure.py')
results={}
def pairs(row):
    return {tuple(sorted(x)) for x in row['contact_pairs']}
finger={('left_finger_geom','object_geom'),('object_geom','right_finger_geom')}
table=('object_geom','table')
for kind in ('carry','slide'):
    old=None
    for iterations in (0,5):
        label=f'{kind}-{iterations}'
        r=seal['runs'][label]
        directory=out/label
        for key,name in [('trajectory','trajectory.json'),('commands','commands.json')]:
            assert sha(directory/name)==r[key]
        rows=read(directory/'trajectory.json')
        cmds=read(directory/'commands.json')
        tape=[(x['physics_step'],x['type'],x.get('target_open'),x.get('target_positions_rad') if x['type']=='joint_target' else None) for x in cmds]
        if old is not None:
            assert old==tape
        old=tape
        assert [x['physics_step'] for x in rows]==list(range(r['steps']+1))
        c=np.array([x['object_geom_position_m'] for x in rows])
        if kind=='carry':
            assert r['steps']==2641 and tape[-1][:3]==(2401,'gripper',True)
            rise=(c[:,2]-c[1632,2])*1000
            held=rows[2281:2402]
            released=rows[2402:]
            no_fingers=[i+1 for i,x in enumerate(released) if not (pairs(x)&finger)]
            support=[i+1 for i,x in enumerate(released) if table in pairs(x)]
            results[label]=dict(lift_at_2281_mm=rise[2281],min_hold_rise_mm=float(min(rise[2281:2402])),
                bilateral_hold=sum(finger<=pairs(x) for x in held),gap_free_after_open_count=len(no_fingers),
                first_no_finger_offset=min(no_fingers,default=None),first_table_offset=min(support,default=None),
                final_table=table in pairs(rows[-1]),final_no_fingers=not bool(pairs(rows[-1])&finger),
                final_finger_m=rows[-1]['finger_positions_m'])
        else:
            assert not cmds and r['steps']==240
            dx=(c[120:,0]-c[120,0])*1000
            vx=[x['object_linear_velocity_m_s'][0] for x in rows[121:]]
            assert all(not (pairs(x)&finger) for x in rows)
            results[label]=dict(first_step_dx_mm=dx[1],max_dx_mm=float(max(dx)),final_dx_mm=dx[-1],
                                first_step_vx_m_s=vx[0],peak_abs_vx_m_s=max(map(abs,vx)),final_vx_m_s=vx[-1],
                                table_endpoints=sum(table in pairs(x) for x in rows[120:]))
print(json.dumps(dict(seal=sha(out/'seal.json'),results=results),indent=2))
