"""Paired counterfactual control inputs to a frozen, recursive seven-axis PD model."""
import ast
import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

r=Path(__file__).resolve().parent
plan=json.loads((r/'plan.json').read_bytes())
for filename,digest in plan['inputs'].items():
    assert hashlib.sha256(Path(filename).read_bytes()).hexdigest()==digest
prior=r.parent/'round-g1-causal-eight-step-response-20261130'
sealed=prior/'model.py'
tree=ast.parse(sealed.read_text())
assert isinstance(tree.body[-1],ast.If)
tree.body.pop()  # Only the final fit/eval CLI is omitted.
m={'__file__':str(sealed)}
exec(compile(tree,str(sealed),'exec'),m)
old=Path(next(k for k in plan['inputs'] if k.endswith('motion_controller.py')))
sys.path.insert(0,str(old.parents[3]))
from cloud_edge_robot_arm.simulation.mujoco import motion_controller as mc
assert Path(mc.__file__).resolve()==old.resolve()
ik=mc.MuJoCoMotionController(SimpleNamespace(_model=m['model'],_data=m['data'],_mujoco=m['mj']))
coeff=np.array(m['read'](prior/'coefficients.json')['raw_coefficients'])
quat=np.array([np.sqrt(.5),0,np.sqrt(.5),0])
dt=5/240
def causal(q0,endpoint,history,elapsed):
    # Only the prefix of applied targets through the feedback tick is supplied.
    m['data'].qpos[:7]=q0
    goal=ik._inverse_kinematics(endpoint,quat,m['site'])
    if goal is None:return None
    cmd=history[-1].copy()
    if elapsed:
        last=((elapsed-1)//5)*5
        previous=history[max(0,last-4)]
        vel=(cmd-previous)/dt
    else:
        vel=np.zeros(7)
    seq=[]
    for k in range(elapsed,elapsed+8):
        if k%5==0:
            desired=np.clip((goal-cmd)/dt,-.5,.5)
            vel+=np.clip(desired-vel,-(.5/.3)*dt,(.5/.3)*dt)
            cmd=cmd+vel*dt
        seq.append(cmd.copy())
    return np.array(seq)
def rollout(q,v,seq):
    qs=[q];vs=[v]
    for command in seq.transpose(1,0,2):
        v=v+(command-q)*coeff[:,0]+v*coeff[:,1]+coeff[:,2]
        q=q+v/240
        qs.append(q);vs.append(v)
    return np.stack(qs,1),np.stack(vs,1)
tables={};pair={};errors={};cmd_errors=[];first={};stems=0;unavailable=0
for item,s,q,v,u,c,goal,safe in m['course_data']('validation'):
    starts=np.arange(0,len(q)-8,8);ix=starts[:,None]+np.arange(9)
    truth,xyz=m['states'](q[ix,:7],v[ix,:7],q[ix,7:],v[ix,7:],c[ix])
    real=m['gates'](truth);near=np.linalg.norm(xyz[:,0]-goal,axis=1)<=.015
    oracle=u[ix[:,1:]]
    causal_rows=[causal(q[k,:7],goal,u[:k+1],k) for k in starts]
    valid=np.array([row is not None for row in causal_rows])
    unavailable+=int((~valid).sum())
    recon=np.stack([row if row is not None else np.full((8,7),np.nan) for row in causal_rows])
    diff=np.max(abs(recon-oracle),axis=2)
    cmd_errors.append(diff)
    if 'command' not in first and np.any(diff>1e-10):
        i,h=np.argwhere(diff>1e-10)[0];first['command']=dict(path=item['path'],start=int(s+starts[i]),h=int(h+1),err=diff[i,h])
    results={}
    for name,seq in [('hold',np.repeat(u[starts,None,:],8,axis=1)),('causal',recon),('oracle',oracle)]:
        qp,vp=rollout(q[starts,:7],v[starts,:7],seq)
        projected,_=m['states'](qp,vp,np.broadcast_to(q[starts,None,7:],truth[:,:,14:16].shape),
            np.broadcast_to(v[starts,None,7:],truth[:,:,16:18].shape),np.broadcast_to(c[starts,None],xyz.shape))
        pred=m['gates'](projected);results[name]=pred
        for region,mask in [('all',np.ones_like(near)),('near',near)]:
            if name=='causal':mask=mask&valid
            key=name+'/'+region
            m['update'](tables.setdefault(key,{}),real,pred,mask)
            for metric,arr in [('speed_vector',np.linalg.norm(projected[:,:,-3:]-truth[:,:,-3:],axis=2)),('position',np.linalg.norm(projected[:,:,18:21]+c[starts,None]-xyz,axis=2))]:
                errors.setdefault(key+'/'+metric,[]).append(arr[mask])
            bad=np.flatnonzero(mask&(pred['motion']!=real['motion']))
            if len(bad) and key not in first:
                i=bad[0];first[key]=dict(path=item['path'],start=int(s+starts[i]),actual=bool(real['motion'][i]),predict=bool(pred['motion'][i]))
    for name in ('causal','oracle'):
        for region,mask in [('all',np.ones_like(near)),('near',near)]:
            if name=='causal':mask=mask&valid
            for gate in real:
                a=results['hold'][gate]==real[gate]; b=results[name][gate]==real[gate]
                entry=pair.setdefault('/'.join((name,region,gate)),np.zeros(4,int))
                entry+=np.bincount((2*a+b)[mask],minlength=4)
    stems+=len(starts)
assert stems==8729
old_result=m['read'](prior/'validation-primary.json')
for region in ('all','near'):
    assert tables['hold/'+region]==old_result['matrices']['pd/'+region]
d=np.concatenate(cmd_errors);answer=dict(windows=stems,unknown=unavailable,first=first,
    reconstructed_disagree=int((np.nanmax(d,axis=1)>1e-10).sum()),max_command_error_rad=np.nanmax(d,axis=0).tolist(),
    matrices=tables,paired_correctness={k:v.tolist() for k,v in pair.items()},
    p90={k:np.quantile(np.concatenate(vals),.9,axis=0).tolist() for k,vals in errors.items()})
m['save'](Path(sys.argv[1]),answer)
