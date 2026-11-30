"""Frozen local mechanical response; static rigid-body operators, no native steps."""
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

r=Path(__file__).resolve().parent
plan=json.loads((r/'plan.json').read_bytes())
for k,h in plan['inputs'].items():
    assert hashlib.sha256(Path(k).read_bytes()).hexdigest()==h
parent=next(Path(k) for k in plan['inputs'] if k.endswith('attribute.py'))
tree=ast.parse(parent.read_text())
# Reuse the hash-checked previous command reconstruction, without running its evaluation.
tree.body=tree.body[:next(i for i,n in enumerate(tree.body) if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='tables')]
env={'__file__':str(parent)}
exec(compile(tree,str(parent),'exec'),env)
m=env['m']; model=m['model']; mj=m['mj'];data=mj.MjData(model)
period=1/240
gain=model.actuator_gainprm[:7,0]; kd=-model.actuator_biasprm[:7,2]+model.dof_damping[:7]
assert np.all(gain==gain[0]) and np.all(kd==kd[0]) and np.all(-model.actuator_biasprm[:7,1]==gain)
assert np.all(model.actuator_gear[:7,0]==1) and not np.any(model.actuator_forcelimited[:7])
limits=model.actuator_ctrlrange[:7]
matrix=np.empty((model.nv,model.nv))
def static(q,v,need_mass=False):
    data.qpos[:9]=q
    data.qvel[:9]=v
    mj.mj_kinematics(model,data);mj.mj_comPos(model,data);mj.mj_comVel(model,data)
    bias=np.empty(model.nv);mj.mj_rne(model,data,0,bias)
    if not need_mass:return bias[:7]
    mj.mj_makeM(model,data);mj.mj_fullM(model,matrix,data.qM)
    return bias[:7],matrix[:7,:7].copy()
def control(q,cmd,bias):
    return np.clip(q+np.clip(cmd-q,-.1,.1)+bias/gain,limits[:,0],limits[:,1])
def predict(q0,v0,seq,bias,mass):
    # In the principal inertia basis, a held reference gives seven damped oscillators.
    inertia,U=np.linalg.eigh(mass);assert np.min(inertia)>0
    gap=np.sqrt((kd[0]**2-4*inertia*gain[0]).astype(complex))
    a=(-kd[0]+gap)/(2*inertia);b=(-kd[0]-gap)/(2*inertia)
    assert np.min(abs(a-b))>1e-8
    ea=np.exp(a*period);eb=np.exp(b*period)
    F00=((a*eb-b*ea)/(a-b)).real;F01=((ea-eb)/(a-b)).real
    F10=-gain[0]/inertia*F01;F11=((a*ea-b*eb)/(a-b)).real
    q=q0.copy();v=v0.copy();qs=[q];vs=[v]
    for command in seq:
        eq=control(q,command,bias)-bias/gain
        delta=(q-eq)@U;vel=v@U
        q=eq+(F00*delta+F01*vel)@U.T
        v=(F10*delta+F11*vel)@U.T
        qs.append(q);vs.append(v)
    return np.stack(qs),np.stack(vs)
controls=[];negative=[];local=[];edge=[];first={};tables={};errors={};paired={};count=Counter()
for item,s,q,v,u,c,endpoint,safe in m['course_data']('validation'):
    n=len(q)
    with np.load(Path(item['path']).with_name('series.npz')) as z:ctrl=z['ctrl'][:n,:7].copy()
    biases=np.stack([static(a,b) for a,b in zip(q,v)])
    reconstructed=control(q[:-1,:7],u[1:],biases[:-1])
    axis_err=abs(ctrl[1:]-reconstructed).max(axis=1)
    controls.append(axis_err)
    negative.append(abs(ctrl[1:]-control(q[1:,:7],u[1:],biases[1:])).max(axis=1))
    if np.any(axis_err>1e-10) and 'ctrl' not in first:
        h=np.flatnonzero(axis_err>1e-10)[0];first['ctrl']=dict(path=item['path'],post_step=int(s+h+1),error_rad=axis_err[h])
    starts=np.arange(0,n-8,8);ix=starts[:,None]+np.arange(9)
    seq=np.stack([env['causal'](q[t,:7],endpoint,u[:t+1],t) for t in starts])
    assert np.max(abs(seq-u[ix[:,1:]]))<1e-10
    forecasts=[predict(q[t,:7],v[t,:7],seq[i],*static(q[t],v[t],True)) for i,t in enumerate(starts)]
    qp,vp=(np.stack(x) for x in zip(*forecasts))
    truth,xyz=m['states'](q[ix,:7],v[ix,:7],q[ix,7:],v[ix,7:],c[ix])
    near=np.linalg.norm(xyz[:,0]-endpoint,axis=1)<=.015
    f=np.broadcast_to(q[starts,None,7:],truth[:,:,14:16].shape)
    df=np.broadcast_to(v[starts,None,7:],f.shape);cent=np.broadcast_to(c[starts,None],xyz.shape)
    projected,pos=m['states'](qp,vp,f,df,cent)
    original_q,original_v=env['rollout'](q[starts,:7],v[starts,:7],seq)
    old=m['gates'](m['states'](original_q,original_v,f,df,cent)[0])
    actual=m['gates'](truth);pred=m['gates'](projected)
    for key,mask in [('all',np.ones_like(near)),('near',near)]:
        m['update'](tables.setdefault(key,{}),actual,pred,mask)
        for metric,arr in [('velocity_m_s',np.linalg.norm(projected[:,:,-3:]-truth[:,:,-3:],axis=2)),('position_m',np.linalg.norm(pos-xyz,axis=2))]:
            errors.setdefault(key+'/'+metric,[]).append(arr[mask])
        for gate in actual:
            a=old[gate]==actual[gate];b=pred[gate]==actual[gate]
            paired.setdefault(key+'/'+gate,np.zeros(4,int))[:]+=np.bincount((2*a+b)[mask],minlength=4)
        bad=np.flatnonzero(mask&(actual['motion']!=pred['motion']))
        if len(bad) and key not in first:
            j=bad[0];first[key]=dict(path=item['path'],step=int(s+starts[j]),predicted=bool(pred['motion'][j]),actual=bool(actual['motion'][j]))
    count['windows']+=len(starts);count['intervals']+=n-1
    count['target_clip_steps']+=int((abs(u[1:]-q[:-1,:7])>.1).any(axis=1).sum())
    edge.append(np.max(abs(biases[:-1]/gain),axis=1))
    count['ctrlrange_clip_steps']+=int(((reconstructed==limits[:,0])|(reconstructed==limits[:,1])).any(axis=1).sum())
def stats(a):
    v=np.concatenate(a);return dict(n=len(v),above_1e10=int((v>1e-10).sum()),p90=float(np.quantile(v,.9)),maximum=float(v.max()))
assert count['windows']==8729
m['save'](Path(sys.argv[1]),dict(count=dict(count),ctrl_error_rad=stats(controls),wrong_clock_error_rad=stats(negative),
    bias_correction_rad=stats(edge),gains=gain.tolist(),damping=kd.tolist(),matrices=tables,first=first,
    paired_vs_pd={k:v.tolist() for k,v in paired.items()},p90={k:np.quantile(np.concatenate(a),.9,axis=0).tolist() for k,a in errors.items()}))
