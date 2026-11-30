import hashlib
import json
from pathlib import Path
import numpy as np
from scripts.graduation.g1_complete_cv_geometry import Model
from scripts.graduation.g1_complete_cv_motion import MotionGeometry
from scripts.graduation.g1_complete_cv_support_domain import state_rows,locate,TOLERANCE

HERE=Path(__file__).resolve().parent
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,r):
    with p.open('x') as f:json.dump(r,f,allow_nan=False,indent=2)
def angle(a,b):
    n=np.linalg.norm(a)*np.linalg.norm(b)
    return float(np.degrees(np.arccos(np.clip(a@b/n,-1,1)))) if n else None
def load(lane):
    paths=read(HERE/'plan.json')['inputs']
    for n,h in paths.items():
        if '/physical-capture-01/' not in n or f'/physical-capture-01/{lane}/' in n:assert sha(Path(n))==h
    base=Path('experiments/results/g1-skill-handoff-20261125/physical-capture-01')/lane
    summary=read(base/'summary.json')
    assert summary['role']=='train' and summary['case']==lane and summary['forbidden_structural_contact_steps']==0
    ph,=[x for x in read(base/'actions.json') if x['stage']=='APPROACH']
    s,e=ph['start_step'],ph['step']
    assert ph['success'] and e-s==8*(ph['servo_feedback_count']-1)
    aim=np.array([ph['details']['target_pose'][k] for k in 'xyz'])
    assert np.allclose(aim,summary['aim_m'],rtol=0,atol=1e-12)
    g=MotionGeometry(Model(next(Path(n) for n in paths if n.endswith('.xml'))))
    with np.load(base/'normal.npz') as z:
        assert np.array_equal(z['step'][:e+1],np.arange(e+1)) and np.all(z['stage'][s+1:e+1]=='APPROACH')
        q=z['q'][:e+1];v=z['qvel'][:e+1];c=z['centers'][:e+1,10];tcp=z['tcp'][:e+1];contacts=z['contacts'][:e+1];op=z['command_open'][:e+1]
        states=state_rows(g,q[:,:7],q[:,7:9],v[:,:7],v[:,7:9],c)
    return dict(s=s,e=e,states=states,q=q,v=v,c=c,tcp=tcp,d=np.linalg.norm(tcp-aim,axis=1),contacts=contacts,op=op,safe=op.astype(bool)&(q[:,7:9]>=.035).all(1)&(contacts[:,[0,1,3]]==0).all(1))
def tick(a,i):
    vec=a['states'][i,-3:];speed=float(np.linalg.norm(vec)); unit=vec/speed if speed else np.zeros(3)
    return dict(step=i,speed_mm_s=1000*speed,vz_mm_s=1000*float(vec[2]),unit=unit.tolist(),band='stationary' if speed<=.0025 else 'low' if speed<=.020 else 'high',down=bool(vec[2]<0),target_distance_mm=float(1000*a['d'][i]),q=a['q'][i,:9].tolist(),dq=a['v'][i,:9].tolist(),tcp=a['tcp'][i].tolist(),object_center=a['c'][i].tolist(),command_open=bool(a['op'][i]),contacts=a['contacts'][i].tolist(),safe=bool(a['safe'][i]))
def diagnose(lane):
    a=load(lane);s,e=a['s'],a['e'];feedback=list(range(s,e+1,8)); events=[]
    for i in feedback[2:]:
        idx=[i-16,i-8,i];vs=a['states'][idx,-3:];dist=a['d'][idx]
        if not ((np.linalg.norm(a['states'][s:i:8,-3:],axis=1)>.020).any() and dist[-1]<=.015 and (np.diff(dist)<0).all() and (np.diff(np.linalg.norm(vs,axis=1))<0).all()):continue
        events.append(dict(step=i,previous=tick(a,i-8),current=tick(a,i),angle_deg=angle(vs[1],vs[2]),steps=list(range(i-16,min(i+8,e)+1)),future_complete=i+8<=e))
    return dict(lane=lane,start=s,end=e,feedback=[tick(a,i) for i in feedback],events=events,ticks=[tick(a,i) for i in sorted({i for ev in events for i in ev['steps']})])
if __name__=='__main__':
    for lane in ['fit-a','fit-b']: write(HERE/(lane+'-design.json'),diagnose(lane))
