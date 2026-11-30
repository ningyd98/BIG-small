"""Causal sampling on three preregistered historical supervised training lanes."""
import hashlib
import json
from pathlib import Path
import numpy as np
from scripts.graduation.g1_complete_cv_geometry import Model
from scripts.graduation.g1_complete_cv_motion import MotionGeometry
from scripts.graduation.g1_complete_cv_support_domain import state_rows,locate,TOLERANCE

here=Path(__file__).resolve().parent
p=json.loads((here/'plan.json').read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
for name,h in p['inputs'].items(): assert sha(Path(name))==h
def angle(a,b):
    return float(np.degrees(np.arccos(np.clip(np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b)),-1,1))))
def moving(v):return .0025<np.linalg.norm(v)<=.020 and v[2]<0
def window(step,start,end,safe,states):
    if step+8>end: return 'incomplete_future'
    if not safe[step:step+9].all(): return 'future_open_or_contact'
    if not all(moving(v) and angle(states[step,-3:],v)<=18 for v in states[step:step+9,-3:]):return 'future_speed_or_direction'
    return 'accepted'
def run(lane):
    base=Path('experiments/results/g1-skill-handoff-20261125/physical-capture-01')/lane
    summary=json.loads((base/'summary.json').read_bytes())
    phase,=[v for v in json.loads((base/'actions.json').read_bytes()) if v['stage']=='APPROACH']
    s,e=phase['start_step'],phase['step']; assert summary['case']==lane and summary['role']=='train'
    assert phase['success'] and summary['forbidden_structural_contact_steps']==0
    assert (e-s)%8==0 and phase['servo_feedback_count']==(e-s)//8+1
    profile=json.loads(Path('scripts/graduation/g1_complete_cv_tracking_profile.json').read_bytes())
    for name in ['summary.json','normal.npz']:assert sha(base/name)==profile['sources'][lane][name]
    with np.load(base/'normal.npz') as z:
        assert np.array_equal(z['step'][:e+1],np.arange(e+1))
        assert np.all(z['stage'][s+1:e+1]=='APPROACH')
        q=z['q']; v=z['qvel']
        states=state_rows(model,q[:,:7],q[:,7:9],v[:,:7],v[:,7:9],z['centers'][:,10])
        safe=z['command_open'].astype(bool)&(q[:,7:9]>=.035).all(1)&(z['contacts'][:,[0,1,3]]==0).all(1)
    fast=False; counts=dict(after_fast=0,two_slow_down=0,persistent=0)
    for n in range(s+8,e+1,8):
        v0=states[n-8,-3:];v1=states[n,-3:]; fast|=np.linalg.norm(v0)>.020
        if not fast:continue
        counts['after_fast']+=1
        if not (moving(v0) and moving(v1)):continue
        counts['two_slow_down']+=1
        if angle(v0,v1)>18:continue
        counts['persistent']+=1
        if not safe[n-8:n+1].all():continue
        status=window(n,s,e,safe,states)
        diagnostics=[]
        for tick in range(n,min(n+8,e)+1):
            vel=states[tick,-3:]
            diagnostics.append(dict(step=tick,speed_mm_s=float(1000*np.linalg.norm(vel)),angle_deg=angle(v1,vel),down=bool(vel[2]<0),open_and_precontact=bool(safe[tick])))
        return dict(window=diagnostics,lane=lane,seed=summary['seed'],start=s,end=e,feedback=phase['servo_feedback_count'],step=n,speed_mm_s=float(np.linalg.norm(v1)*1000),prior_angle=angle(v0,v1),status=status,counts=counts),states[n] if status=='accepted' else None
    return dict(lane=lane,seed=summary['seed'],start=s,end=e,feedback=phase['servo_feedback_count'],step=None,status='no_trigger',counts=counts),None
asset=next(Path(n) for n in p['inputs'] if n.endswith('.xml'))
model=MotionGeometry(Model(asset))
results=[run(lane) for lane in [*p['design'],p['held_out_training']]]
refs=[(r['lane'],v) for r,v in results[:2] if v is not None]
probe=results[-1][1]; match=None; metrics=[]
if probe is not None and refs:
    index=locate(probe,np.stack([v for _,v in refs]))
    match=None if index is None else refs[index][0]
    metrics=[dict(lane=name,angle_deg=angle(probe[-3:],v[-3:]),component_max_ratio=float((abs(probe-v)/TOLERANCE).max())) for name,v in refs]
sample=np.zeros(24);sample[-3:]=[0,0,-.01]
def query(v): return locate(v,sample[None])
bad=sample.copy();bad[0]=.11
controls=dict(moving_self=query(sample)==0,stationary=query(sample*0) is None,reversed=query(-sample) is None,component=query(bad) is None)
v=sample.copy();v[-3:]=.01*np.array([np.sin(np.radians(18.01)),0,-np.cos(np.radians(18.01))])
controls['angle']=query(v) is None
states=np.tile(sample,(17,1));safe=np.ones(17,bool)
controls['complete']=window(8,0,16,safe,states)=='accepted'
controls['truncated']=window(8,0,15,safe,states)=='incomplete_future'
safe[15]=False;controls['contact']=window(8,0,16,safe,states)=='future_open_or_contact'
assert all(controls.values())
print(json.dumps(dict(plan_sha256=sha(here/'plan.json'),lanes=[r for r,_ in results],held_out_matched_reference=match,comparisons=metrics,controls=controls,feasible=match is not None),indent=2))
