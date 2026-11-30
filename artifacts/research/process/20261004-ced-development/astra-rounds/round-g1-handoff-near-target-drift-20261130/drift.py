"""Long-horizon closed-form response from one archived handoff per training pose."""
import ast,hashlib,json,sys
from pathlib import Path
import numpy as np

root=Path(__file__).resolve().parent
plan=json.loads((root/'plan.json').read_bytes())
for k,h in plan['inputs'].items():
    assert hashlib.sha256(Path(k).read_bytes()).hexdigest()==h
source=next(Path(k) for k in plan['inputs'] if k.endswith('dynamics.py'))
tree=ast.parse(source.read_text())
tree.body=tree.body[:next(i for i,n in enumerate(tree.body) if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='controls')]
g={'__file__':str(source)}
exec(compile(tree,str(source),'exec'),g)
m=g['m'];env=g['env'];ik=env['ik'];dt=5/240
reg=m['read'](next(Path(k) for k in plan['inputs'] if k.endswith('preregistration.json')))
def forecast(q0,v0,cmd0,cv0,target,known=None):
    qs=[q0[:7].copy()];vs=[v0[:7].copy()];commands=[];cmd=cmd0.copy();cv=cv0.copy();stable=0
    for k in range(0,2400,8):
        if known is not None and k>=len(known):return qs,vs,commands,'archive_end'
        q,v=qs[-1],vs[-1]
        bias,mass=g['static'](np.r_[q,q0[7:9]],np.r_[v,v0[7:9]],True)
        if known is None:
            m['data'].qpos[:7]=q;m['mj'].mj_kinematics(m['model'],m['data'])
            err,ang=ik._pose_error(target,env['quat'],m['site'])
            stable=stable+1 if err<=.005 and ang<=5 else 0
            if stable==3:return qs,vs,commands,'settled'
            goal=ik._inverse_kinematics(target,env['quat'],m['site'])
            if goal is None:return qs,vs,commands,'IK_unknown'
        seq=[]
        for j in range(k,k+8):
            if known is not None:cmd=known[j]
            elif j%5==0:
                desired=np.clip((goal-cmd)/dt,-.5,.5);cv+=np.clip(desired-cv,-(.5/.3)*dt,(.5/.3)*dt)
                cmd=cmd+cv*dt
            seq.append(cmd.copy())
        pq,pv=g['predict'](q,v,seq,bias,mass);qs.extend(pq[1:]);vs.extend(pv[1:]);commands.extend(seq)
    return qs,vs,commands,'timeout'
def metrics(rows,target,s):
    dist=np.linalg.norm(rows[:,18:21]+center-target,axis=1)
    hits=np.flatnonzero(dist[::8]<=.015);k=int(hits[0]*8) if len(hits) else None
    if k is None or k+8>=len(rows):return dict(first=None if k is None else s+k,complete=False),None
    window=rows[k:k+9];v=window[:,-3:];sp=np.linalg.norm(v,axis=1)
    angles=np.degrees(np.arccos(np.clip((v@v[0])/np.maximum(sp*sp[0],1e-19),-1,1)))
    band=(sp>.0025)&(sp<=.020);down=v[:,2]<0;direction=angles<=18
    return dict(first=s+k,complete=True,speed_mm_s=(sp*1000).tolist(),vz_mm_s=(v[:,2]*1000).tolist(),
                angle_deg=angles.tolist(),band=bool(band.all()),down=bool(down.all()),direction=bool(direction.all()),
                motion=bool((band&down&direction).all())),window
result={};traces={};banks={k:{} for k in ['actual','causal','conditional']}
for lane in ('fit-a','fit-b','fit-c'):
    base=Path('experiments/results/g1-skill-handoff-20261125/physical-capture-01')/lane
    summary=m['read'](base/'summary.json');recipe=reg['fresh_poses'][lane]
    assert summary['role']==reg['roles'][lane]=='train' and summary['seed']==recipe['seed']
    target=np.array(recipe['object_center_m'])+np.r_[recipe['bench_target_xy_error_mm'],recipe['bench_target_height_above_center_mm']]/1000
    assert np.allclose(target,summary['aim_m'],rtol=0,atol=1e-14)
    phase,=[a for a in m['read'](base/'actions.json') if a['stage']=='APPROACH'];s,e=phase['start_step'],phase['step']
    active,=[a['actual_active_commands'] for a in m['read'](base/'handoffs.json') if a['start_step']==s]
    with np.load(base/'normal.npz') as z:
        q=z['q'][s:e+1,:9];v=z['qvel'][s:e+1,:9];u=z['command_q'][s:e+1]
        centers=z['centers'][s:e+1,10];center=centers[0]
        safe=z['command_open'][s:e+1].astype(bool)&(q[:,7:9]>=.035).all(1)&(z['contacts'][s:e+1][:,[0,1,3]]==0).all(1)
    assert np.array_equal(q[0],np.array(active['q'])[:9]) and np.array_equal(v[0],np.array(active['qvel'])[:9])
    held=active['last_accepted_native_arm_command'];assert held['type']=='hold_current_joints' and held['physics_step']==s and np.array_equal(held['applied_target_positions_rad'],active['command_q'])
    commands=[j for j in m['read'](base/'commands.json') if j['type']=='joint_target' and j['accepted'] and s<=j['physics_step']<e]
    assert np.array_equal(u[1:],np.array([j['applied_target_positions_rad'] for j in commands])[np.arange(e-s)//5])
    # Recover spatial positions relative to the fixed initial center only for first-near measurements.
    truth,xyz=m['states'](q[:,:7],v[:,:7],q[:,7:],v[:,7:],centers)
    distance_rows=truth.copy();distance_rows[:,18:21]=xyz-center
    am,aw=metrics(distance_rows,target,s);ai=am['first']-s
    am['safe']=bool(safe[ai:ai+9].all());out={'actual':am,'actual_end':e};result[lane]=out
    if am['motion'] and am['safe']:banks['actual'][lane]=truth[ai:ai+9]
    for name,known in [('causal',None),('conditional',u[1:])]:
        qs,vs,us,reason=forecast(q[0],v[0],np.array(active['command_q']),np.array(active['native_sent_arm_velocity_rad_s']),target,known)
        qp,vp=np.array(qs),np.array(vs);n=len(qp)
        projection,pos=m['states'](qp,vp,np.tile(q[0,7:],(n,1)),np.tile(v[0,7:],(n,1)),np.tile(center,(n,1)))
        pm,pw=metrics(projection,target,s)
        if pm.get('motion'):banks[name][lane]=pw
        length=min(n,len(q));pe=np.linalg.norm(pos[:length]-xyz[:length],axis=1)*1000
        ve=np.linalg.norm(projection[:length,-3:]-truth[:length,-3:],axis=1)*1000
        ce=np.max(abs(np.array(us)[:length-1]-u[1:length]),axis=1)
        window=projection[ai:ai+9];match=None
        if len(window)==9:
            ref=truth[ai:ai+9];a,b=window[:,-3:],ref[:,-3:];aa=np.linalg.norm(a,axis=1);bb=np.linalg.norm(b,axis=1)
            dir_ok=((aa<=.0025)&(bb<=.0025))|((aa>.0025)&(bb>.0025)&((a*b).sum(axis=1)>=aa*bb*m['angle_min']))
            match=bool(((abs(window-ref)<=m['tol']).all(axis=1)&dir_ok).all())
        out[name]=dict(window=pm,end=s+n-1,reason=reason,common_steps=length,
            position_max_mm=float(pe.max()),velocity_max_mm_s=float(ve.max()),command_max_rad=float(ce.max()),
            pos_at_actual_near_mm=float(pe[ai]) if ai<length else None,vel_at_actual_near_mm_s=float(ve[ai]) if ai<length else None,
            actual_near_same_time_24_and_direction=match)
        traces[lane+'/'+name]=dict(start=s,position_error_mm=pe.tolist(),velocity_error_mm_s=ve.tolist(),max_axis_command_error_rad=ce.tolist())
cross={}
for mode,pool in banks.items():
    refs=[p for p in ['fit-a','fit-b'] if p in pool]
    pairs={}
    if 'fit-c' in pool:
        for lane in refs:
            a,b=pool[lane],pool['fit-c'];v,w=a[:,-3:],b[:,-3:]
            align=(v*w).sum(1)>=np.linalg.norm(v,axis=1)*np.linalg.norm(w,axis=1)*m['angle_min']
            pairs[lane]=bool((abs(a-b)<=m['tol']).all() and align.all())
    cross[mode]=dict(reference_lanes=refs,probe_eligible='fit-c' in pool,matched=pairs)
m['save'](Path(sys.argv[1]),dict(lanes=result,cross=cross,traces=traces))
