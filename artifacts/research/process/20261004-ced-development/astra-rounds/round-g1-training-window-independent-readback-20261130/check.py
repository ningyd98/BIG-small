import copy,json,sys
from pathlib import Path
import numpy as np
from read import first_window, match, model_and_refs, motion, vectors
r=Path(__file__).resolve().parent
model,refs=model_and_refs()
# Actual archived command templates qualify motion but carry no measured contact evidence.
for k,a in refs.items():
    assert all(motion(a)[g] for g in ("band","direction","down")) and match(a,a)
wrong=a.copy();wrong[1,0]+=.11;assert not match(a,wrong)
rev=a.copy();rev[1,-3:]*=-1;assert not motion(rev)['direction'] and not motion(rev)['down']
stationary=a.copy();stationary[1,-3:]=0;assert not motion(stationary)['band']
def fixture():
    states=[dict(episode_id='fixture',physics_step=k,sim_time_s=k/240,tcp_position_m=[0.,0.,0.]) for k in range(17)]
    t=dict(identity=states[0].copy(),states=states,feedback=[dict(episode_id='fixture',physics_step=k,sim_time_s=k/240,outcome='returned',frame_id=str(k),target=dict(x=x,y=0,z=0)) for k,x in [(0,.016),(8,.015)]],errors=[],terminal=states[-1])
    raw=dict(total_physics_steps=16,physics=[dict(physics_step=s['physics_step'],post_state_payload=s.copy()) for s in states])
    stop='first training window complete'
    return t,raw,dict(first_stop=stop),dict(window_end=16,stop=stop,returned={"physics":16})
t,raw,e,m=fixture();assert first_window(t,raw,e,m)[0]['start']==8
for bad in ('missing','episode','duplicate','clock','wrong_first','frame','wrong_stop'):
    t,raw,e,m=fixture()
    if bad=='missing':del t['states'][10]
    if bad=='episode':t['states'][4]['episode_id']='other'
    if bad=='duplicate':raw['physics'].append(raw['physics'][-1])
    if bad=='clock':t['feedback'][1]['physics_step']=7
    if bad=='wrong_first':m['window_end']=8
    if bad=='frame':t['feedback'][1]['frame_id']='0'
    if bad=='wrong_stop':e['first_stop']='other'
    try:first_window(t,raw,e,m)
    except ValueError:pass
    else:raise AssertionError(bad)
t,raw,e,m=fixture();m['stop']=e['first_stop']='optical rejected';assert first_window(t,raw,e,m)[0]['status']=='OTHER_REFUSAL_AT_ENDPOINT'
t['states']=t['states'][:12]
try:first_window(t,raw,e,m)
except ValueError:pass
else:raise AssertionError('truncated tail')
def stop_at(k):
    t['states']=t['states'][:k+1];raw['physics']=raw['physics'][:k+1]
    raw['total_physics_steps']=m['returned']['physics']=k;t['terminal']=t['states'][-1]
stop_at(11)
assert first_window(t,raw,e,m)[0]['status']=='REFUSAL_IN_WINDOW'
stop_at(4);t['feedback']=t['feedback'][:1];m['window_end']=None;assert first_window(t,raw,e,m)[0]['status']=='REFUSAL_BEFORE_WINDOW'
print(json.dumps(dict(archived_command_templates=len(refs),fixture='clock, missing, episode, duplicate, first-window, frame, endpoint-refusal, movement and 24-component controls passed',physical_samples=0)))

from read import endpoint_results
t,raw,e,m=fixture();t['feedback']=[]
try:first_window(t,raw,e,m)
except ValueError:pass
else:raise AssertionError("empty feedback")
a=next(iter(refs.values())).copy()
a[2,-3:]=[.05,0,.05]
rows=[dict(physics_step=100+i,finger_positions_m=[.039,.039],contact_pairs=[]) for i in range(9)]
multi=endpoint_results(a,rows,[True]*9)[2]
assert set(multi['reasons'])=={'speed_above_20_mm_s','not_downward','direction_exceeds_18_deg'}
print(json.dumps(dict(first_multifailure=multi['step'],reasons=multi['reasons'],empty_feedback_rejected=True)))
