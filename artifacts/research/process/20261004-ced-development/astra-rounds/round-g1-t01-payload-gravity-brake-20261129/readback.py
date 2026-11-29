"""Compare the two stops at both archived training-slot feedback boundaries."""
import hashlib
import json
import sys
from pathlib import Path

import mujoco
import numpy as np

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'round-g1-grid04-supported-pin-paired-20261126'))
from pin_geometry import COLLIDABLE, separating_axis


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


p=read(here/'plan.json')
for f,h in p['sha256'].items():
    assert sha(Path(f))==h
out=Path(p['output'])/'native'
seal=read(out/'seal.json')
assert seal['plan_sha256']==sha(here/'plan.json') and seal['source_sha256']==sha(here/'measure.py')
assert seal['original_commands_exact']==44 and seal['original_controls_exact']==216
pin=read(Path(p['pin']))
top=np.array(pin['top_center_m'])
pin_half=np.array([.00025,.00025,top[2]/2])
center=top-[0.,0.,pin_half[2]]
m=mujoco.MjModel.from_xml_path(seal['asset'])
obj=m.geom('object_geom').id
assert seal['geom_names']==[m.geom(i).name for i in range(m.ngeom)]
rows=[]
for tick in (1840,1848):
    paths=[]
    for mode in ('native','gravity'):
        record=seal['branches'][f'{mode}-{tick}']
        file=out/record['state_file']
        contacts=out/record['contact_file']
        assert sha(file)==record['state_sha256'] and sha(contacts)==record['contact_sha256']
        pairs=read(contacts)
        with np.load(file) as a:
            c,r=a['geom_positions_m'],a['geom_rotations'].reshape(241,m.ngeom,3,3)
            paths.append(a['q'][0])
            assert np.all(a['ctrl'][:,7:9]==0)
            if mode=='native':
                with np.load(Path(p['archive'])/f'stop-{tick}.npz') as old:
                    assert all(np.array_equal(a[k],old[k]) for k in ['q','qvel','ctrl','geom_positions_m','geom_rotations'])
        gaps=np.array([[separating_axis(cc[g.id],rr[g.id],g.size,center,pin_half)[0]
                        for cc,rr in zip(c,r,strict=True)] for g in (m.geom(name) for name in COLLIDABLE)])
        t=np.flatnonzero(gaps.min(axis=0)<-1e-9)
        touch=[i for i,contact in enumerate(pairs) if ['object_geom','table'] in contact]
        bilateral=sum(all(list(q) in contact for q in [('left_finger_geom','object_geom'),('object_geom','right_finger_geom')]) for contact in pairs)
        row=dict(tick=tick,mode=mode,min_pin_gap_mm=float(gaps.min()*1000),first_pin_overlap=int(t[0]) if len(t) else None,
                 pin_overlap_count=len(t),max_center_drop_mm=float((c[0,obj,2]-min(c[:,obj,2]))*1000),
                 first_table_contact=min(touch,default=None),bilateral_endpoints=bilateral)
        if mode=='native':
            assert row['first_pin_overlap']==pin['stops'][str(tick)]['first_intersection']
        rows.append(row)
    assert np.array_equal(*paths)
print(json.dumps(dict(plan=sha(here/'plan.json'),seal=sha(out/'seal.json'),mass_kg=seal['mass_kg'],results=rows),indent=2))
