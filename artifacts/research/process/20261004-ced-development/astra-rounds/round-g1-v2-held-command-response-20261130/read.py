"""Causal plant response conditional on the archived software dispatch at each tick."""
import ast,gzip,hashlib,json,sys
from pathlib import Path
import numpy as np
r=Path(__file__).resolve().parent
plan=json.loads((r/'plan.json').read_bytes())
for k,h in plan['inputs'].items():assert hashlib.sha256(Path(k).read_bytes()).hexdigest()==h
src=next(Path(k) for k in plan['inputs'] if k.endswith('dynamics.py'))
tree=ast.parse(src.read_text());tree.body=tree.body[:next(i for i,n in enumerate(tree.body) if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='controls')]
g={'__file__':str(src)};exec(compile(tree,str(src),'exec'),g);m=g['m']
files=[Path(k) for k in plan['inputs']]
xml=[p for p in files if p.suffix=='.xml'];assert len(xml)==2 and xml[0].read_bytes()==xml[1].read_bytes()
models=[m['mj'].MjModel.from_xml_path(str(p)) for p in xml]
parameters=['jnt_range','dof_damping','dof_armature','body_mass','body_inertia','actuator_gainprm','actuator_biasprm','actuator_gear','actuator_ctrlrange','actuator_forcerange']
for key in parameters:
    assert all(np.array_equal(getattr(x,key),getattr(m['model'],key)) for x in models)
def method(path,name):
    tree=ast.parse(path.read_text())
    return ast.dump(next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name==name))
back=[p for p in files if p.name=='backend.py'];ast_match={n:method(back[0],n)==method(back[1],n) for n in ['_apply_control','_advance_unobserved_physics_step','apply_joint_targets']}
ledger=json.loads(gzip.decompress(next(p for p in files if p.suffix=='.gz').read_bytes()))
jobs={(x['case'],x['mode']):x for x in ledger if x['mode'] in ('zero','update','two')}
assert len(jobs)==5
def run(case,mode,with_patch=False):
    job=jobs[case,mode];base=next(p.parent for p in files if p.name=='normal.npz' and p.parent.name==case)
    summary=m['read'](base/'summary.json');assert summary['role']=='train'
    phase,=[a for a in m['read'](base/'actions.json') if a['stage']=='APPROACH'];s=phase['start_step']
    active,=[a['actual_active_commands'] for a in m['read'](base/'handoffs.json') if a['start_step']==s and a['incoming']=='APPROACH']
    with np.load(base/'normal.npz') as z:
        q0=z['q'][s,:9];v0=z['qvel'][s,:9];center=z['centers'][s,10]
    assert np.array_equal(q0,active['q'][:9]) and np.array_equal(v0,active['qvel'][:9])
    initial=active['last_accepted_native_arm_command'];assert initial['physics_step']==s and initial['type']=='hold_current_joints'
    commands=dict(job['commands']);assert sorted(commands)==list(range(0,job['tick']+1,5))
    assert np.array_equal(commands[0],initial['applied_target_positions_rad'])
    q=q0[:7];v=v0[:7];cmd=np.array(initial['applied_target_positions_rad'])
    qs=[q];vs=[v];goal=np.array(summary['aim_m']);anchor=None;distances={}
    for t in range(job['tick']):
        if t==8 and mode!='zero':goal[0]+=.001
        if t==40 and mode=='two':goal[1]-=.001
        if t%8==0:
            bias,mass=g['static'](np.r_[q,q0[7:]],np.r_[v,v0[7:]],True)
            distances[t]=float(np.linalg.norm(m['fk'](q)-goal))
            if distances[t]<=.015 and anchor is None:anchor=t
        if t%5==0:cmd=np.array(commands[t])
        if with_patch and anchor is not None and t>=anchor+8:cmd=cmd+.0001
        qp,vp=g['predict'](q,v,[cmd],bias,mass);q=qp[-1];v=vp[-1];qs.append(q);vs.append(v)
    assert anchor is not None and anchor+8<len(qs)
    ticks=np.arange(anchor,anchor+9);q=np.array(qs)[ticks];v=np.array(vs)[ticks]
    rows,_=m['states'](q,v,np.tile(q0[7:],(9,1)),np.tile(v0[7:],(9,1)),np.tile(center,(9,1)))
    vel=rows[:,-3:];sp=np.linalg.norm(vel,axis=1);angles=np.degrees(np.arccos(np.clip(vel@vel[0]/(sp*sp[0]),-1,1)))
    gates=m['gates'](rows[None]);return rows,dict(start=s,relative=ticks.tolist(),historical_absolute=(s+ticks).tolist(),
        previous_distance_mm=1000*distances[anchor-8],distance_mm=1000*distances[anchor],speed_mm_s=(sp*1000).tolist(),
        vz_mm_s=(vel[:,2]*1000).tolist(),angle_deg=angles.tolist(),motion=bool(gates['motion'][0]),band=bool(gates['band'][0]),down=bool(gates['down'][0]),direction=bool(gates['direction'][0]))
out={};bank={}
for case,mode in jobs:
    bank[case,mode],out[case+'/'+mode]=run(case,mode)
pairs={}
for mode in ['zero','update']:
    a,b=(bank[c,mode] for c in ['fit-a','fit-b']);v,w=a[:,-3:],b[:,-3:];angle=np.degrees(np.arccos(np.clip((v*w).sum(1)/np.linalg.norm(v,axis=1)/np.linalg.norm(w,axis=1),-1,1)))
    delta=abs(a-b)/m['tol'];ok=(delta<=1).all(1)&(angle<=18)
    pairs[mode]=dict(match=ok.tolist(),max_normalized_per_row=delta.max(1).tolist(),angle_deg=angle.tolist(),both_motion=all(out[c+'/'+mode]['motion'] for c in ('fit-a','fit-b')))
assert np.array_equal(run('fit-a','update',True)[0],bank['fit-a','update'])
m['save'](Path(sys.argv[1]),dict(lanes=out,pairs=pairs,rows={k+'/'+j:v.tolist() for (k,j),v in bank.items()},parameters=parameters,backend_method_ast_equal=ast_match,after_window_command_perturbation_invariant=True))
