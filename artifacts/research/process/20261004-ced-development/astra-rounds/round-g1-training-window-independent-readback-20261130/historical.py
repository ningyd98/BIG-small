"""Fixed first near-target feedback on three old supervised training placements."""
from pathlib import Path
import json
import numpy as np
from read import model_and_refs, vectors,endpoint_results,sha
model,refs=model_and_refs()
profile=json.load(open('scripts/graduation/g1_complete_cv_tracking_profile.json'))
out={}
for slot in ('fit-a','fit-b','fit-c'):
    root=Path('experiments/results/g1-skill-handoff-20261125/physical-capture-01')/slot
    phase=next(a for a in json.loads((root/'actions.json').read_bytes()) if a['stage']=='APPROACH')
    start,end=phase['start_step'],phase['step']
    target=np.array([phase['details']['target_pose'][k] for k in 'xyz'])
    assert sha(root/'normal.npz')==profile['sources'][slot]['normal.npz']
    with np.load(root/'normal.npz') as z:
        first=next(k for k in range(start,end+1,8) if np.linalg.norm(z['tcp'][k]-target)<=.015)
        assert first+8<=end
        rows=[]
        for k in range(first,first+9):
            assert z['step'][k]==k and z['stage'][k]=='APPROACH'
            rows.append(dict(physics_step=k,joint_positions_rad=z['q'][k,:7],joint_velocities_rad_s=z['qvel'][k,:7],
                 finger_positions_m=z['q'][k,7:9],finger_velocities_m_s=z['qvel'][k,7:9],object_geom_position_m=z['centers'][k,10],
                 tcp_position_m=z['tcp'][k],contact_pairs=[] if not z['contacts'][k,[0,1,3]].any() else [('archived_contact','flag')]))
        a=vectors(model,rows); endpoints=endpoint_results(a,rows,[bool(x) for x in z['command_open'][first:first+9]])
        out[slot]=dict(first=first,endpoints=endpoints,first_failure=next((x for x in endpoints if x['reasons']),None),
                       original_sha256=sha(root/'normal.npz'),action_sha256=sha(root/'actions.json'))
print(json.dumps(out,indent=2))
