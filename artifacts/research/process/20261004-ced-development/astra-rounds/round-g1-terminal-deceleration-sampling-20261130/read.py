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
def eligible(distance,velocity,history_safe,previous_fast):
    speed=np.linalg.norm(velocity,axis=1)
    return (previous_fast and history_safe and distance[-1]<=.015 and
            np.all(np.diff(distance)<0) and np.all(np.diff(speed)<0) and
            moving(velocity[-2]) and moving(velocity[-1]) and
            angle(velocity[-2],velocity[-1])<=18)
def trigger(s,dist,states,safe):
    for n in range(s+16,len(dist),8):
        epochs=np.array([n-16,n-8,n])
        previous_fast=bool((np.linalg.norm(states[s:n:8,-3:],axis=1)>.020).any())
        if eligible(dist[epochs],states[epochs,-3:],safe[n-16:n+1].all(),previous_fast):return n
    return None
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
        target=np.array([phase['details']['target_pose'][k] for k in 'xyz'])
        assert np.allclose(target,summary['aim_m'],rtol=0,atol=1e-12)
        distances=np.linalg.norm(z['tcp']-target,axis=1)
    anchor=trigger(s,distances[:e+1],states[:e+1],safe[:e+1])
    epochs=list(range(s,e+1,8))
    for stop in epochs:
        seen=trigger(s,distances[:stop+1],states[:stop+1],safe[:stop+1])
        assert seen==(anchor if anchor is not None and anchor<=stop else None)
    common=dict(lane=lane,seed=summary['seed'],start=s,end=e,feedback=len(epochs),prefixes_verified=len(epochs),step=anchor)
    counts=np.zeros(7,int)
    for n in epochs[2:]:
        idx=[n-16,n-8,n];vel=states[idx,-3:];speed=np.linalg.norm(vel,axis=1)
        conditions=[np.any(np.linalg.norm(states[s:n:8,-3:],axis=1)>.020),distances[n]<=.015,np.all(np.diff(distances[idx])<0),np.all(np.diff(speed)<0),moving(vel[-1]) and moving(vel[-2]),angle(vel[-2],vel[-1])<=18 if speed[-2:].min()>0 else False,safe[n-16:n+1].all()]
        counts+=np.logical_and.accumulate(conditions)
    common['cumulative_counts']=dict(zip(['prior_fast','within_radius','distance_decreasing','speed_decreasing','two_slow_down','angle_persistent','open_precontact'],counts.tolist()))
    if anchor is None:return dict(**common,status='no_trigger'),None
    status=window(anchor,s,e,safe,states)
    records=[dict(step=i,speed_mm_s=float(1000*np.linalg.norm(states[i,-3:])),angle_deg=angle(states[anchor,-3:],states[i,-3:]),remaining_mm=float(1000*distances[i]),open_precontact=bool(safe[i]),down=bool(states[i,-1]<0)) for i in range(anchor,min(anchor+8,e)+1)]
    hist=[dict(step=i,speed_mm_s=float(1000*np.linalg.norm(states[i,-3:])),remaining_mm=float(1000*distances[i])) for i in [anchor-16,anchor-8,anchor]]
    return dict(**common,status=status,history=hist,window=records),states[anchor] if status=='accepted' else None
asset=next(Path(n) for n in p['inputs'] if n.endswith('.xml'))
model=MotionGeometry(Model(asset))
results=[run(lane) for lane in [*p['design'],p['historical_training_holdout']]]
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
distance=np.array([.020,.016,.012]);velocity=np.array([[0,0,-.021],[0,0,-.017],[0,0,-.012]])
controls['terminal']=bool(eligible(distance,velocity,True,True))
controls['far']=not eligible(distance+.05,velocity,True,True)
accel=velocity.copy();accel[-1,2]=-.018
controls['reacceleration']=not eligible(distance,accel,True,True)
controls['no_progress']=not eligible(np.array([.020,.012,.012]),velocity,True,True)
assert all(controls.values())
print(json.dumps(dict(plan_sha256=sha(here/'plan.json'),lanes=[r for r,_ in results],held_out_matched_reference=match,comparisons=metrics,controls=controls,feasible=match is not None),indent=2))
