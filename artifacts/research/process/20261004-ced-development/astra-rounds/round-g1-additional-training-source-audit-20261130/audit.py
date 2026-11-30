"""Source eligibility and conservative aggregate upper bound for the new independent prefix."""
import hashlib
import json
from pathlib import Path
import numpy as np
from scripts.graduation.g1_complete_cv_geometry import Model
from scripts.graduation.g1_complete_cv_motion import MotionGeometry
from scripts.graduation.g1_complete_cv_support_domain import state_rows

here=Path(__file__).resolve().parent
rounds=here.parent
def read(path):return json.loads(path.read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
for n,h in read(here/'plan.json')['inputs'].items():assert sha(Path(n))==h
old=rounds/'round-g1-independent-approach-fit-preflight-20261130'
private=Path('experiments/results/g1-independent-approach-fit-20261130/train-91261')
fit=rounds/'round-g1-skill-handoff-20261125'
source=rounds/'round-g1-source-stop-envelope-refit-20261126'
payload=rounds/'round-g1-payload-clearance-20261125'
files=[private/n for n in ['seal.json','claim.json','normal.npz','anchor.json','commands.json']]+[old/n for n in ['train.py','plan.json','train-inputs.json']]+[fit/n for n in ['handoff-physics-native.py','handoff-physics-preregistration.json']]+[source/n for n in ['stop-acquisition-registration.json','collect_refit_stops.py']]+list(payload.glob('payload-motion-preregistration*.json'))+[rounds/'round-g1-t01-fixed-solver-source-fit-20261129/step-report.md']
seal=read(private/'seal.json');claim=read(private/'claim.json');cfg=read(old/'plan.json');anchor=read(private/'anchor.json')
assert seal['entry']==claim['entry']==sha(old/'train.py') and seal['plan']==claim['plan']==sha(old/'plan.json')
assert seal['role']==claim['role']=='train' and seal['seed']==cfg['seed']==91261
for n,h in seal['metadata'].items(): assert sha(private/n)==h
assert sha(private/'normal.npz')==seal['members']['normal.npz']
profile=read(Path('scripts/graduation/g1_complete_cv_tracking_profile.json'))
commits=set(v['normal.npz'] for v in profile['sources'].values())
assert seal['members']['normal.npz'] not in commits
poses=read(fit/'handoff-physics-preregistration.json')['fresh_poses']
assert all(v['seed']!=cfg['seed'] and v['object_center_m']!=cfg['fixture_center_m'] for v in poses.values())
asset=Path('assets/robots/franka_panda/scene_g1_development_dual_id7_minusx130_id8_plusx130_end_wings_v1.xml')
assert sha(asset)==profile['asset_sha256']
generation=next((Path(n),h) for n,h in read(old/'train-inputs.json').items() if n.endswith('/runtime-build.json'))
genpath,genhash=generation
assert sha(genpath)==genhash and genhash==genpath.parent.parent.name
for key in ['g1_complete_cv_support_domain','g1_complete_cv_motion','g1_complete_cv_geometry']:
    rel=Path('scripts/graduation')/(key+'.py')
    import importlib,os
    module=importlib.import_module("scripts.graduation."+key)
    expected=rel if os.environ.get("AUDIT_CURRENT")=="1" else genpath.parent/rel
    assert Path(module.__file__).resolve()==expected.resolve()
    files.extend([rel,genpath.parent/rel])
assert sha(genpath.parent/asset)==sha(asset)
files.extend([genpath,asset])
normal=private/'normal.npz'
with np.load(normal) as z:
    s=anchor['start'];e=int(z['step'][-1]);assert e==seal['anchor']+8 and (e-s)%8==0
    assert np.array_equal(z['step'],np.arange(e+1)) and np.all(z['stage'][s+1:e+1]=='APPROACH')
    q=z['q'];v=z['dq']; center=z['center']
    aim=np.array(cfg['fixture_center_m'])+np.array([0,0,cfg['bench_z_above_center_mm']/1000])
    assert cfg['bench_xy_offset_mm']==[0,0]
    dist=np.linalg.norm(z['tcp']-aim,axis=1)
    states=state_rows(MotionGeometry(Model(asset)),q[:,:7],q[:,7:9],v[:,:7],v[:,7:9],center)
    counts=np.zeros(7,int)
    for i in range(s,e+1,8):
        vel=states[i:i+9,-3:];u=np.linalg.norm(vel,axis=1)
        conditions=[True,dist[i]<=.015,i+8<=e,np.all((u>.0025)&(u<=.020)),np.all(vel[:,2]<0),np.all(vel@vel[0]>=np.cos(np.radians(18))*u*u[0]),np.all(q[i:i+9,7:9]>=.035)]
        counts+=np.logical_and.accumulate(conditions)
    fields=z.files
reg=read(source/'stop-acquisition-registration.json')
grid=Path('experiments/results/g1-source-stop-envelope-refit-20261126/fit/grid04')
gseal=read(grid/'seal.json');assert gseal['role']==reg['roles']['grid04']=='fit' and sha(grid/'normal.npz')==gseal['normal_sha256']
files.extend([grid/'seal.json',grid/'normal.npz',grid/'contacts.json']);assert sha(grid/'contacts.json')==gseal['normal_contacts_sha256']
with np.load(grid/'normal.npz') as z:gridfields=z.files
print(json.dumps(dict(source_hashes={str(f):sha(f) for f in files},registered_original_poses={k:v['object_center_m'] for k,v in poses.items()},normal_input_unique=True,independent_prefix=dict(seed=cfg['seed'],center=cfg['fixture_center_m'],generation=genhash,start=s,last=e,fields=fields,counts=dict(zip(['feedback','near','complete','band','down','angle','opening_position'],counts.tolist())),raw_contact_channels=False,raw_command_open_channel=False),grid04=dict(role=gseal['role'],fields=gridfields),existing_fit_sha256=sorted(commits)),indent=2))
