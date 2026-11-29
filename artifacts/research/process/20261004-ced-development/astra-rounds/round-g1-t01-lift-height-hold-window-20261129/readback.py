"""Measure height retention, original contacts and sampled speeds on frozen rows."""
import hashlib
import json
from pathlib import Path

import numpy as np

here=Path(__file__).resolve().parent
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=read(here/'plan.json')
dest=Path(p['output'])/'native'
s=read(dest/'seal.json')
assert s['source_sha256']==sha(here/'measure.py') and s['plan_sha256']==sha(here/'plan.json')
assert s['main_rows_sha256']==sha(dest/'main-rows.json')
assert sha(Path(p['mechanical_route']))==p['sha256'][p['mechanical_route']]
prior=read(Path(p['mechanical_route']))['rows']
ref=prior[0]['object_geom_position_m'][2]
rows=read(dest/'main-rows.json')
assert rows[0]==prior[-1] and [r['physics_step'] for r in rows]==list(range(2281,3073))
fingers={('left_finger_geom','object_geom'),('object_geom','right_finger_geom')}
def summarize(height,contacts,linear,angular):
    bilateral=np.array([{tuple(sorted(pair)) for pair in c}==fingers for c in contacts])
    qualifies=(height>=.05)&bilateral
    starts=np.flatnonzero(np.convolve(qualifies.astype(int),np.ones(121,dtype=int),'valid')==121)
    return dict(min_height_mm=float(height.min()*1000),end_height_mm=float(height[-1]*1000),
                bilateral_only_samples=int(bilateral.sum()),sample_count=len(height),
                first_half_second_start_index=int(starts[0]) if starts.size else None,
                max_sampled_linear_m_s=float(np.linalg.norm(linear,axis=1).max()),
                max_sampled_angular_rad_s=float(np.linalg.norm(angular,axis=1).max()))
def main_part(part):
    return summarize(np.array([r['object_geom_position_m'][2]-ref for r in part]),
        [r['contact_pairs'] for r in part], [r['object_linear_velocity_m_s'] for r in part],
        [r['object_angular_velocity_rad_s'] for r in part])
old_path=next(Path(f) for f in p['sha256'] if f.endswith('fixed-height-stop-profile-20261126/native/seal.json'))
assert sha(old_path)==p['sha256'][str(old_path)]
stops={}
for k in [2281,2408,3072]:
    base=old_path.parent if k==2281 else dest
    seal=read(base/'seal.json')
    item=seal['branches'][str(k)]
    raw=base/item['state_file']; pairs=base/item['contact_file']
    assert sha(raw)==item['state_sha256'] and sha(pairs)==item['contact_sha256']
    with np.load(raw,allow_pickle=False) as t:
        heights=t['geom_positions_m'][:,seal['geom_names'].index('object_geom'),2]-ref
        assert len(heights)==241 and np.allclose(np.diff(t['time_s']),1/240,atol=1e-12,rtol=0)
        assert np.isclose(heights[0],rows[k-2281]['object_geom_position_m'][2]-ref,atol=1e-12,rtol=0)
        stops[k]=summarize(heights,read(pairs),t['qvel'][:,-6:-3],t['qvel'][:,-3:])
print(json.dumps(dict(seal_sha256=sha(dest/'seal.json'),main=main_part(rows),
    last_half_second=main_part(rows[-121:]),stops=stops,formal_trials=0),indent=2))
