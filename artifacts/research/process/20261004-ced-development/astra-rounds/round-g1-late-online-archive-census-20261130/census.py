import hashlib,json,sys
from pathlib import Path
from collections import Counter
r=Path(__file__).resolve().parent
plan=json.loads((r/'plan.json').read_bytes())
def guard(event,args):
    if event=='open' and any(s in str(args[0]).lower() for s in ['offline-truth','/heldout','/holdout','/b03','/g1-formal','/validation','/blind']):raise RuntimeError('forbidden source')
sys.addaudithook(guard)
def load(p,h=None):
    raw=p.read_bytes()
    if h: assert hashlib.sha256(raw).hexdigest()==h,p
    return json.loads(raw)
LATE={'MOVE_TO_REGION','PLACE','RELEASE','RETREAT'}
episodes=set(); rows=[]
for name,h in plan['manifests'].items():
    p=Path(name);b=load(p,h)
    if p.parent.name.startswith('train-'):
        assert b.get('scope','training') in ('training','development','TRAINING')
    for c in b['cases']:
        assert 'b03' not in c['id'].lower()
        a=p.parent/c['allocation_file'];alloc=load(a,c['allocation_sha256']);inst=a.parent/'instance'
        row=dict(manifest=name,case=c['id'],arm=c.get('family',b.get('geometry',{}).get('marker_family','single-marker')),seed=c['seed'],placement=c['reset_fixture_center_m'],yaw=c.get('yaw_rad'),allocation_sha256=c['allocation_sha256'],status='NO_SEALED_RUN')
        rows.append(row)
        if not (inst/'acquisition-seal.json').is_file():continue
        receipt=load(inst/'receipt.json') if (inst/'receipt.json').is_file() else {}
        seal=load(inst/'acquisition-seal.json',receipt.get('capture_sha256'))
        ix=load(inst/'pixel-index.json',seal['index_sha256']);run=load(inst/'run.json',seal['run_sha256'])
        assert ix['allocation_sha256']==c['allocation_sha256']
        assert ix['episode'] not in episodes;episodes.add(ix['episode'])
        ids={f['frame_id'] for f in ix['frames']};assert len(ids)==len(ix['frames'])
        roles=run.get('frame_roles',[]);assert all(x['frame_id'] in ids for x in roles)
        acquired=Counter(f['label'].split('/')[0] for f in ix['frames'])
        used={s:len({x['frame_id'] for x in roles if x['label'].split('/')[0]==s}) for s in sorted(LATE)}
        row.update(status='SEALED_RUN',episode=ix['episode'],scene=ix['scene'],frames=len(ids),seal_sha256=hashlib.sha256((inst/'acquisition-seal.json').read_bytes()).hexdigest(),acquired=acquired,late_roles=used,actions=[(x['skill'],x['status']) for x in run['actions']],online=(inst/'online-vision.json').is_file(),truth_present=(inst/'offline-truth.json').is_file())
print(json.dumps(rows,indent=2,sort_keys=True))
