"""Read contact forces and check the solver-only contrast against the frozen trajectory."""
import hashlib
import json
from pathlib import Path
import numpy as np

here=Path(__file__).resolve().parent
def read(path):
    return json.loads(path.read_bytes())
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

p=read(here/'plan.json')
for name,digest in p['sha256'].items():
    assert sha(Path(name))==digest
out=Path(p['output'])/'native'
s=read(out/'seal.json')
assert s['source_sha256']==sha(here/'measure.py') and s['plan_sha256']==sha(here/'plan.json')
results=[]
for key,v in s['branches'].items():
    mode,tick=key.split('-')
    for field in ['forces','state','contact']:
        assert sha(out/v[field+'_file'])==v[field+'_sha256']
    a=read(out/v['forces_file'])
    pairs=read(out/v['contact_file'])
    hit=next((i for i,row in enumerate(pairs) if ['object_geom','table'] in row),None)
    with np.load(out/v['state_file']) as d:
        if mode=='gravity':
            with np.load(Path(p['original'])/v['state_file']) as old:
                assert all(np.array_equal(d[k],old[k]) for k in old.files)
        names=s['geom_names']
        x=d['geom_positions_m']
        obj=x[:,names.index('object_geom')]
        mid=(x[:,names.index('right_finger_geom')]+x[:,names.index('left_finger_geom')])/2
        slip=(mid-obj)[:,2]-(mid-obj)[0,2]
        assert len(x)==len(a)==len(pairs)==241 and np.all(d['ctrl'][:,7:9]==0)
    normal=[]; upward=[]; util=[]; speed=[]
    for row in a[16:121]:
        assert {r['finger'] for r in row}=={'left_finger_geom','right_finger_geom'}
        normal.append(sum(r['contact_force'][0] for r in row))
        upward.append(sum(r['on_object_world_n'][2] for r in row))
        for c in row:
            assert c['dim']==3
            force=np.array(c['contact_force'])
            if force[0]>1e-7:
                util.append(float(np.sum(abs(force[1:])/c['mu'])/force[0]))
                speed.append(-c['relative_world_m_s'][2]*1000)
    assert hit is None or hit>120
    results.append(dict(branch=key,first_table=hit,weight_n=s['mass_kg']*9.81,
                        mean_total_normal_n=float(np.mean(normal)),mean_upward_n=float(np.mean(upward)),
                        peak_pyramid_utilization=max(util),median_down_speed_mm_s=float(np.median(speed)),
                        relative_drop_at120_mm=float(slip[120]*1000),max_relative_drop_mm=float(slip.max()*1000),
                        max_center_drop_mm=float((obj[0,2]-obj[:,2].min())*1000)))
print(json.dumps(dict(plan=sha(here/'plan.json'),seal=sha(out/'seal.json'),branches=results),indent=2))
