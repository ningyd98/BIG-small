"""Full training allowlist only. No renderer, solver, controller, job or integration."""
import gzip,hashlib,json,sys
from collections import Counter
from pathlib import Path
import numpy as np
import mujoco as mj

r=Path(__file__).resolve().parent; out=Path(sys.argv[1]);purpose=sys.argv[2]
out.mkdir(exist_ok=True)
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,obj):p.write_text(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+'\n')
plan=read(r/'plan.json')
for path,h in plan['inputs'].items():assert sha(Path(path))==h
prev=r.parent/'round-g1-additional-training-source-audit-20261130'
receipt=read(prev/'course-receipt.json')
split={tuple(i['pose']):i['role'] for i in plan['split']}
path_poses={row['path']:tuple(row['pose']) for row in receipt['rows'] if 'pose' in row}
assert Counter(split.values())=={'design':27,'validation':9}
files={};prefcache={};seen={};role_counts=Counter();joined=Counter();stats={};first=None
asset=next(Path(k) for k in receipt['inputs'] if k.endswith('.xml'))
model=mj.MjModel.from_xml_path(str(asset));data=mj.MjData(model);site=model.site('tcp').id
def fk(q):
    xyz=np.empty((len(q),3))
    for i,u in enumerate(q):
        data.qpos[:7]=u
        mj.mj_kinematics(model,data)
        xyz[i]=data.site_xpos[site]
    return xyz
def vel(q,dq):return 240*(fk(q+dq/240)-fk(q))
prior=read(r.parent/'round-g1-training-command-response-transfer-20261130/read-1/result.json')
ledger=json.loads(gzip.decompress((r.parent/'round-g1-training-visual-reference-update-20261130/final-recording.json.gz').read_bytes()))
candidates=[]
for course in prior['candidate']:
    c,m=course['case'],course['mode'];log=next(a for a in ledger if (a['case'],a['mode'])==(c,m))
    u=np.array([x[1] for x in log['commands']])
    for j in course['rows']:
        i=(j['t']-1)//5;v=(u[i]-u[i-1])*48;vp=(u[i-1]-u[i-2])*48
        candidates.append(dict(case=c,mode=m,t=j['t'],phase=j['phase'],x=np.r_[u[i],v,vp,(v-vp)*48,j['command_velocity_m_s']],
                               n=0,poses=set(),maximum=np.zeros(18)))
caps=np.zeros((5,18)) if purpose=='design' else np.array(read(r/'design.json')['caps'])
lo=np.full((5,28),np.inf);hi=-lo; errmax=np.zeros((5,18))
den=Counter();fails=Counter(); first_v=None
for row in receipt['rows']:
    path=Path(row['path']);pose=path_poses[row.get('duplicate_of',row['path'])]
    if split[pose]!=purpose:continue
    folder=path.parents[3];case=path.parents[1].name;pr=folder/'prefix'/case
    if pr not in prefcache:
        pmeta=read(pr/'prefix.json');assert sha(pr/'prefix.json')==receipt['inputs'][str(pr/'prefix.json')]
        assert sha(pr/'commands.json')==pmeta['native_command_sha256']
        assert sha(pr/'return.npz')==pmeta['native_state_sha256']
        prefcache[pr]=(pmeta,read(pr/'commands.json'))
        for n in ('commands.json','return.npz'):files[str(pr/n)]=sha(pr/n)
    pf,oldcmd=prefcache[pr]
    assert sha(path)==receipt['inputs'][str(path)]
    a=read(path);role=a['role'];s=a['source_return_step'];e=a['actions'][0]['end'];n=e-s
    assert role==pf['role'] and role in ('fit','extra_fit_for_kinematic_prediction','fit_reexposed_exact_placement')
    assert pf['case']==a['case']==case and pf['return_step']==s and pf['registration_sha256']==a['registration_sha256']
    ser=path.with_name('series.npz');assert sha(ser)==a['series_sha256']==receipt['inputs'][str(ser)]
    cmdpath=path.with_name('commands.json');edge=path.with_name('handoffs.json')
    for k in [cmdpath,edge]:files[str(k)]=sha(k)
    assert read(edge)[0]['step']==s and read(edge)[0]['stage']=='APPROACH'
    cmd=read(cmdpath);assert cmd[:len(oldcmd)]==oldcmd
    targets=[x for x in cmd[len(oldcmd):] if x['type']=='joint_target' and x['accepted'] and s<=x['physics_step']<e]
    ks=np.array([x['physics_step'] for x in targets]);u=np.array([x['applied_target_positions_rad'] for x in targets])
    assert np.array_equal(ks,np.arange(s,e,5))
    assert all(abs(x['sim_time_s']-x['physics_step']/240)<1e-8 for x in targets)
    assert all(b['command_seq']>a0['command_seq'] for a0,b in zip(targets,targets[1:]))
    with np.load(ser) as z:
        assert np.array_equal(z['step'][:n+1],np.arange(s,e+1)) and np.all(z['stage'][:n+1]=='APPROACH')
        command=z['command_q'][:n+1];q=z['q'][:n+1,:7];dq=z['qvel'][:n+1,:7]
        ctr=z['ctrl'][:n+1,:7];tcp=z['tcp'][:n+1]
    assert np.array_equal(command[1:],u[np.arange(n)//5])
    assert np.isfinite(ctr).all() and ctr.shape==(n+1,7)
    token=hashlib.sha256(command.tobytes()+q.tobytes()+dq.tobytes()+np.asarray(a['actual_approach_target']).tobytes()).hexdigest()
    role_counts[str(folder)]+=1;joined[str(folder)]+=n
    if token in seen:
        assert seen[token]==pose
        continue
    seen[token]=pose
    ticks=np.arange(11,n+1);i=(ticks-1)//5;ph=ticks-i*5
    v=(u[i]-u[i-1])*48;vp=(u[i-1]-u[i-2])*48;acc=(v-vp)*48
    qh=u[i]+v*ph[:,None]/240;P=fk(qh);V=vel(qh,v)
    actualP=fk(q[ticks]);actualV=vel(q[ticks],dq[ticks])
    fk_error=np.max(abs(actualP-tcp[ticks]))
    pre_fk_error=float(np.max(abs(fk(q[ticks-1])-tcp[ticks])))
    X=np.c_[u[i],v,vp,acc,V]
    E=np.c_[abs(q[ticks]-qh),abs(dq[ticks]-v),abs(actualP-P),np.linalg.norm(actualV-V,axis=1)]
    ok=(E<=caps[ph-1]).all(axis=1);vk=E[:,-1]<=caps[ph-1,-1]
    pk=json.dumps(pose)
    sums=stats.setdefault(pk,dict(courses=0,rows=0,complete=0,velocity_complete=0))
    sums['max_tcp_vs_post_FK_m']=max(sums.get('max_tcp_vs_post_FK_m',0.),float(fk_error))
    sums['max_tcp_vs_pre_FK_m']=max(sums.get('max_tcp_vs_pre_FK_m',0.),pre_fk_error)
    sums['courses']+=1;sums['rows']+=len(E)
    if purpose=='validation':
        sums['complete']+=int(ok.sum());sums['velocity_complete']+=int(vk.sum())
        if first is None and not ok.all():
            j=np.flatnonzero(~ok)[0];first=dict(path=str(path),step=int(s+ticks[j]),phase=int(ph[j]),columns=np.flatnonzero(E[j]>caps[ph[j]-1]).tolist(),errors=E[j].tolist())
        if first_v is None and not vk.all():
            j=np.flatnonzero(~vk)[0];first_v=dict(path=str(path),step=int(s+ticks[j]),phase=int(ph[j]),actual_mm_s=1000*E[j,-1],cap_mm_s=1000*caps[ph[j]-1,-1])
    for k in range(1,6):
        mask=ph==k;x=X[mask];err=E[mask];den[k]+=len(err);errmax[k-1]=np.maximum(errmax[k-1],err.max(axis=0))
        lo[k-1]=np.minimum(lo[k-1],x[:,:28].min(axis=0));hi[k-1]=np.maximum(hi[k-1],x[:,:28].max(axis=0))
        speeds=np.linalg.norm(x[:,-3:],axis=1)
        for c in candidates:
            if c['phase']!=k:continue
            y=c['x'];rate=np.linalg.norm(y[-3:])
            local=(abs(x[:,:28]-y[:28])<=np.repeat([.10,.10,.10,4.8],7)).all(axis=1)
            local &=(speeds>.0025)&(x[:,-3:]@y[-3:]>=np.cos(np.deg2rad(18))*speeds*rate)
            if local.any():
                c['n']+=int(local.sum());c['poses'].add(pk);c['maximum']=np.maximum(c['maximum'],err[local].max(axis=0))
def jsonrow(c):
    y=c['x'];p=c['phase']-1
    return dict(case=c['case'],mode=c['mode'],tick=c['t'],phase=p+1,matched_rows=c['n'],matched_poses=len(c['poses']),
        max_local_observed=c['maximum'].tolist() if c['n'] else None,
        outside_groups=((y[:28]<lo[p])|(y[:28]>hi[p])).reshape(4,7).any(axis=1).tolist(),
        speed_mm_s=1000*np.linalg.norm(y[-3:]),down_mm_s=-1000*y[-1])
result=dict(role=purpose,files=files,joined_courses=dict(role_counts),joined_post_steps=dict(joined),distinct=len(seen),
    poses=stats,phase_rows=dict(den),maxima=errmax.tolist(),candidates=[jsonrow(c) for c in candidates],
    first_failed=first,first_velocity_failure=first_v)
if purpose=='design':result['caps']=errmax.tolist()
write(out/(purpose+'.json'),result)
