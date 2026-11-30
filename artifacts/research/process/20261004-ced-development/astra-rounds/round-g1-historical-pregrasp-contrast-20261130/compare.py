from pathlib import Path
import hashlib,json,math
r=Path(__file__).resolve().parent
plan=json.loads((r/'plan.json').read_bytes())
p=Path('../harness-candidate-20261118/experiments/results/phase9/p1-live-development-20261119')
sha={};rows=[]
def load(f):
    b=f.read_bytes();sha[str(f)]=hashlib.sha256(b).hexdigest();return json.loads(b)
for f,h in plan['inputs'].items():
    assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h
allocation=load(next(Path(f) for f in plan['inputs'] if f.endswith('allocation.json')))
for k in plan['slots']:
    spec=next(x for x in allocation['development'] if x['assignment_id']==k)
    assert spec['scene']['condition']=='VISIBLE_POSE' and spec['scene']['split']=='development'
    d=p/'native'/k; c=d/'component'; res=load(d/'result.json');ep=load(c/'episode.json')
    assert res['seed']==spec['pose_seed']
    actions=ep['actions'];last=actions[-1] if actions else {};servo=last.get('visual_servo') or {}
    cmd=load(c/'commands.json') if (c/'commands.json').exists() else []
    close=next((x for x in cmd if x['type']=='gripper' and x.get('target_open') is False and x['accepted']),None)
    row=dict(slot=k,scene=spec['scene'],component=res['component_success'],physical=res['physical_success'],online=res['online_reported_complete'],terminal=ep.get('terminal_reason'),last_skill=last.get('skill'),last_visual_reason=servo.get('terminal_reason'),preclose=None)
    if close:
        t=close['physics_step'];g=next(a for a in actions if a['skill']=='GRASP');assert t==g['start_step']
        phys=next(v for v in load(c/'physical-evidence.json') if v['physics_step']==t)
        rob=next(v for v in load(c/'robot-feedback.json') if v['physics_step']==t)
        assert close['episode_id']==phys['episode_id'] and abs(close['sim_time_s']-rob['sim_time_s'])<1e-8 and abs(phys['sim_time_s']-rob['sim_time_s'])<1e-8
        delta=[1000*(a-b) for a,b in zip(rob['tcp_position_m'],phys['object_position_m'])]
        row['preclose']=dict(step=t,sim_s=rob['sim_time_s'],tcp_minus_center_mm=delta,xy_mm=math.hypot(*delta[:2]),finger_m=rob['finger_positions_m'],open=phys['gripper_open'],contacts=phys['contact_pairs'],finger_contact=[phys['left_finger_contact'],phys['right_finger_contact']])
    rows.append(row)
print(json.dumps(dict(rows=rows,sha256=sha),indent=2,sort_keys=True))
