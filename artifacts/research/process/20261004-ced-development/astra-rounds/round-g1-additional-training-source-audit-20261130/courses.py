"""Training allow-list only. Aggregate by physical pose, de-duplicate APPROACH byte streams."""
import json,hashlib
from pathlib import Path
import numpy as np
from scripts.graduation.g1_complete_cv_motion import MotionGeometry
from scripts.graduation.g1_complete_cv_geometry import Model
from scripts.graduation.g1_complete_cv_support_domain import state_rows,locate
here=Path(__file__).resolve().parent; rounds=here.parent
base=Path('experiments/results')
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
lift=rounds/'round-g1-lift-corridor-20261125';sel=rounds/'round-g1-grasp-approach-selection-20261125'
reg=lift/'handoff-physics-candidate-preregistration.json'; extra=lift/'handoff-physics-sensor-preview-preregistration.json'; reg2=sel/'physics_selection_preregistration.json'
asset=Path('assets/robots/franka_panda/scene_g1_development_dual_id7_minusx130_id8_plusx130_end_wings_v1.xml')
motion=MotionGeometry(Model(asset))
cases=[(base/'g1-lift-corridor-20261125/candidate-calibration-01',r) for r in read(reg)['cases'] if r['role']=='fit']
cases.extend((cases[0][0],r) for r in read(extra)['extra_fit_poses'])
for r in read(reg2)['fit']:
    folder=base/'g1-grasp-approach-selection-20261125/physical-selection-01'
    cases.extend([(folder,r),(folder/'owner-registered-physics',r)])
files={str(p):sha(p) for p in [reg,extra,reg2,lift/'handoff-physics-candidates.py',sel/'physics_selection_study.py',sel/'physics_selection_owner_readback.py',asset]}
rows=[]; seen={};windows=[];rejects={}; source_meta={}
for folder,rec in cases:
    name=rec['name'];role=rec['role'];assert role in ['fit','extra_fit_for_kinematic_prediction','fit_reexposed_exact_placement']
    pose=tuple(rec['physical_object_center_m'])+(rec['yaw_deg'],)
    pref=folder/'prefix'/name/'prefix.json';pf=read(pref);files[str(pref)]=sha(pref)
    assert pf['case']==name and pf['role']==role
    for path in sorted((folder/'courses'/name).glob('*/result.json')):
        result=read(path);zpath=path.with_name('series.npz')
        problems=[]
        if not (result['role']==role and result['case']==name and result['entry_unchanged']):problems.append('identity')
        if result['registration_sha256']!=pf['registration_sha256'] or result['source_pixel_file_sha256']!=pf['above']['file_sha256']:problems.append('prefix_link')
        assert sha(zpath)==result['series_sha256']
        files[str(path)]=sha(path); files[str(zpath)]=result['series_sha256']
        phase=result['actions'][0] if result['actions'] else {}
        if phase.get('stage')!='APPROACH' or not phase.get('success'):problems.append('no_successful_approach')
        if problems:
            rejects[str(path)]=problems;continue
        s=result['source_return_step'];e=phase['end'];n=e-s+1;fb=phase['details']['visual_servo']['feedback_count']
        if e-s!=phase['details']['physics_steps'] or e-s!=8*(fb-1):rejects[str(path)]=['clock'];continue
        goal=np.array(result['actual_approach_target']);assert np.allclose(goal,[phase['details']['target_pose'][k] for k in 'xyz'],rtol=0,atol=1e-12)
        with np.load(zpath) as z:
            assert np.array_equal(z['step'][:n],np.arange(s,e+1)) and np.all(z['stage'][:n]=='APPROACH')
            q=z['q'][:n];v=z['qvel'][:n];ctr=z['cube'][:n];tcp=z['tcp'][:n];ct=z['contact_count'][:n];op=z['command_open'][:n]
            token=hashlib.sha256(b''.join(array.tobytes() for array in [goal,q,v,ctr,tcp,ct,op])).hexdigest()
            if token in seen:
                assert seen[token][0]==pose;rows.append(dict(path=str(path),duplicate_of=seen[token][1]));continue
            seen[token]=(pose,str(path))
            state=state_rows(motion,q[:,:7],q[:,7:9],v[:,:7],v[:,7:9],ctr)
            gap=np.linalg.norm(tcp-goal,axis=1); safe=op.astype(bool)&(q[:,7:9]>=.035).all(1)&(ct[:,[0,1,3]]==0).all(1)
            counts=np.zeros(7,int)
            for i in range(0,n,8):
                sl=slice(i,i+9);vel=state[sl,-3:];speed=np.linalg.norm(vel,axis=1)
                chain=np.logical_and.accumulate([True,gap[i]<=.015,i+8<n,((speed>.0025)&(speed<=.020)).all(),(vel[:,2]<0).all(),(vel@vel[0]>=np.cos(np.radians(18))*speed*speed[0]).all(),safe[sl].all()])
                counts+=chain
                if chain[-1]:windows.append((pose,state[i].copy()))
            rows.append(dict(path=str(path),pose=pose,approach_sha256=token,counts=counts.tolist()))
eligible=[r for r in rows if 'counts' in r]
pairs=sum(p!=q for p,_ in windows for q,_ in windows)
matches=sum(locate(v,u[None]) is not None for p,v in windows for q,u in windows if p!=q)
print(json.dumps(dict(inputs=files,rows=rows,rejects=rejects,total_courses=len(rows)+len(rejects),unique_courses=len(eligible),unique_poses=len({tuple(r['pose']) for r in eligible}),counts=np.sum([r['counts'] for r in eligible],axis=0).tolist(),window_poses=len({p for p,_ in windows}),ordered_cross_pose_pairs=pairs,matched_pairs=matches),indent=2))
