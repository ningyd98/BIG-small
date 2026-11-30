"""Read only PRE optical features bound to the registered first close."""
from pathlib import Path
import json,hashlib
r=Path(__file__).resolve().parent
data=json.loads((r/'read-1.json').read_bytes())
p=Path('../harness-candidate-20261118/experiments/results/phase9/p1-live-development-20261119/native')
for x in data['rows']:
    if not x['preclose']: continue
    d=p/x['slot']/'component';step=x['preclose']['step']
    def load(name):
        f=d/name;b=f.read_bytes()
        assert hashlib.sha256(b).hexdigest()==data['sha256'][str(f)]
        return json.loads(b)
    e=load('episode.json');a=next(a for a in e['actions'] if a['skill']=='GRASP')
    g=a['grounding'];f=next(f for f in e['marker_frames'] if f['label']=='pre-02-grasp')
    assert f['physics_step']==step and g['observation_id']==f['observation_id'] and g['checksum_sha256']==f['observation_checksum_sha256']
    z=next(t['tcp_position_m'][2] for t in load('robot-feedback.json') if t['physics_step']==step)
    v=next(a for a in e['actions'] if a['skill']=='APPROACH')['visual_servo']['visual_samples'][-1]
    print(x['slot'],round(1000*(z-f['marker_center_world_m'][2]),3),round((x['preclose']['sim_s']-v['sim_time_s'])*1000,3),f['status'],g['formal_geometry_qualification'],round(v['target_pose']['z']*1000,3),v['ground_truth_used_for_control'])
