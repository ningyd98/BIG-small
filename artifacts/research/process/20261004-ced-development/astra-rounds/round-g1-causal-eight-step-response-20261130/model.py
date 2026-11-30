"""Fit once on training placements, then roll out from pre-feedback state with frozen input."""
import hashlib,json,sys
from collections import Counter
from pathlib import Path
import mujoco as mj
import numpy as np

r=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n')
plan=read(r/'plan.json')
for f,h in plan['inputs'].items():assert sha(Path(f))==h
old=r.parent/'round-g1-expanded-command-response-20261130'
role_by_pose={tuple(i['pose']):i['role'] for i in read(old/'plan.json')['split']}
course=read(r.parent/'round-g1-additional-training-source-audit-20261130/course-receipt.json')
reg=read(r/'reference-registration.json');assert sha(Path(reg['file']))==reg['sha256']
with np.load(reg['file']) as f:refs=np.stack([f[k] for k in f if k.endswith('__clamped_spline')])
assert refs.shape==(5,9,24)
dt=1/240; tol=np.repeat([.10,.10,.003,.030,.025,.035],[7,7,2,2,3,3])
angle_min=np.cos(np.deg2rad(18))
model=mj.MjModel.from_xml_path(next(k for k in course['inputs'] if k.endswith('.xml')))
data=mj.MjData(model);site=model.site('tcp').id
def fk(q):
    shape=q.shape[:-1];q=q.reshape(-1,7);xyz=np.empty((len(q),3))
    for i,v in enumerate(q):
        data.qpos[:7]=v;mj.mj_kinematics(model,data);xyz[i]=data.site_xpos[site]
    return xyz.reshape(*shape,3)
def states(q,v,f,df,center):
    p=fk(q);vel=(fk(q+v*dt)-p)/dt
    return np.concatenate([q,v,f,df,p-center,vel],axis=-1),p
def course_data(role):
    archive=read(old/(role+'.json'))
    for item in course['rows']:
        if 'pose' not in item or role_by_pose[tuple(item['pose'])]!=role:continue
        p=Path(item['path']);ser=p.with_name('series.npz');cp=p.with_name('commands.json')
        assert sha(p)==course['inputs'][str(p)] and sha(ser)==course['inputs'][str(ser)]
        assert sha(cp)==archive['files'][str(cp)]
        a=read(p);s=a['source_return_step'];n=a['actions'][0]['end']-s+1
        with np.load(ser) as z:
            assert np.array_equal(z['step'][:n],s+np.arange(n)) and np.all(z['stage'][:n]=='APPROACH')
            q=z['q'][:n,:9];v=z['qvel'][:n,:9];u=z['command_q'][:n];c=z['cube'][:n]
            safe=(np.min(q[:,7:9],axis=1)>=.035)&z['command_open'][:n].astype(bool)&(z['contact_count'][:n,[0,1,3]]==0).all(axis=1)
        cmds=[j for j in read(cp) if j['type']=='joint_target' and j['accepted'] and s<=j['physics_step']<s+n-1]
        assert np.array_equal([j['physics_step'] for j in cmds],s+np.arange(0,n-1,5))
        assert np.array_equal(u[1:],np.array([j['applied_target_positions_rad'] for j in cmds])[np.arange(n-1)//5])
        yield item,s,q,v,u,c,np.array(a['actual_approach_target']),safe
def fit():
    gram=np.zeros((7,3,3));rhs=np.zeros((7,3));N=jobs=0
    for item,s,q,v,u,c,g,safe in course_data('design'):
        delta=np.diff(v[:,:7],axis=0)
        X=np.stack([u[1:]-q[:-1,:7],v[:-1,:7],np.ones_like(delta)],axis=-1)
        gram+=np.einsum('nai,naj->aij',X,X);rhs+=np.einsum('nai,na->ai',X,delta)
        N+=len(delta);jobs+=1
    coef=[];scales=[]
    for a in range(7):
        mu=gram[a,:2,2]/N
        sd=np.sqrt(np.diag(gram[a])[:2]/N-mu**2)
        transform=np.eye(3);transform[[0,1],[0,1]]=1/sd;transform[2,:2]=-mu/sd
        beta=np.linalg.solve(transform.T@gram[a]@transform+np.diag([1.,1.,0]),transform.T@rhs[a])
        coef.append((transform@beta).tolist());scales.append(sd.tolist())
    assert jobs==388
    return dict(design_courses=jobs,transitions=N,poses=27,raw_coefficients=coef,standardization_sd=scales,code_sha=sha(Path(__file__)))
def gates(a):
    vel=a[:,:,-3:];speed=np.linalg.norm(vel,axis=2);v0=vel[:,:1]
    moving=((speed>.0025)&(speed<=.020)).all(axis=1)
    down=(vel[:,:,2]<0).all(axis=1)
    angle=(np.sum(vel*v0,axis=2)>=angle_min*speed*speed[:,:1]).all(axis=1)&(speed>0).all(axis=1)
    match=np.zeros(len(a),bool)
    for ref in refs:
        rs=np.linalg.norm(ref[:,-3:],axis=1)
        component=(abs(a-ref)<=tol).all(axis=2)
        direction=((speed<=.0025)&(rs<=.0025))|((speed>.0025)&(rs>.0025)&((vel*ref[:,-3:]).sum(axis=2)>=angle_min*speed*rs))
        match|=(component&direction).all(axis=1)
    motion=moving&down&angle
    return dict(band=moving,down=down,direction=angle,motion=motion,template24=match,joint=motion&match)
def update(mat,actual,pred,mask):
    for k in actual:
        z=mat.setdefault(k,[0,0,0,0]);a=actual[k][mask];p=pred[k][mask]
        for i in range(4):z[i]+=int(((2*a+p)==i).sum())
def evaluate(coeff):
    table={};perpose={};errors={};first={};support=Counter();terms=0;jobs=0
    for item,s,q,v,u,c,goal,safe in course_data('validation'):
        starts=np.arange(0,len(q)-8,8);ix=starts[:,None]+np.arange(9);jobs+=1
        assert starts[-1]+8==len(q)-1
        terms+=1
        actual,pos=states(q[ix,:7],v[ix,:7],q[ix,7:],v[ix,7:],c[ix])
        real=gates(actual)
        near=np.linalg.norm(pos[:,0]-goal,axis=1)<=.015;speed0=np.linalg.norm(actual[:,0,-3:],axis=1)
        valid=(speed0>.0025)&(speed0<=.020);pose=json.dumps(item['pose'])
        masks={'all':np.ones_like(near),'near':near,'initial_band':valid,'near_initial_band':near&valid}
        for name,mask in masks.items():
            support[name]+=int(mask.sum())
        support['actual_near_motion_and_safe']+=int((near&real['motion']&safe[ix].all(axis=1)).sum())
        for method in ('pd','frozen_velocity'):
            q0=q[starts,:7].copy();v0=v[starts,:7].copy();qs=[q0];vs=[v0];u0=u[starts]
            for h in range(8):
                if method=='pd':v0=v0+(u0-q0)*coeff[:,0]+v0*coeff[:,1]+coeff[:,2]
                q0=q0+dt*v0;qs.append(q0);vs.append(v0)
            qp=np.stack(qs,axis=1);vp=np.stack(vs,axis=1)
            f=np.broadcast_to(q[starts,None,7:],actual[:,:,14:16].shape)
            df=np.broadcast_to(v[starts,None,7:],f.shape)
            cp=np.broadcast_to(c[starts,None,:],pos.shape)
            predicted,pp=states(qp,vp,f,df,cp)
            assert np.allclose(actual[:,0],predicted[:,0],rtol=0,atol=1e-12)
            pg=gates(predicted)
            live=(abs(predicted-actual)<=tol).all(axis=2)
            av=actual[:,:,-3:];pv=predicted[:,:,-3:];sa=np.linalg.norm(av,axis=2);sp=np.linalg.norm(pv,axis=2)
            direct=((sa<=.0025)&(sp<=.0025))|((sa>.0025)&(sp>.0025)&((av*pv).sum(axis=2)>=angle_min*sa*sp))
            support[method+'_within_same_row_24_and_direction']+=int((live&direct).all(axis=1).sum())
            for name,mask in masks.items():
                update(table.setdefault(method+'/'+name,{}),real,pg,mask)
                if name=='near':
                    update(perpose.setdefault(pose+'/'+method,{}),real,pg,mask)
                for metric,arr in [('velocity_m_s',np.linalg.norm(av-pv,axis=2)),('position_m',np.linalg.norm(pos-pp,axis=2)),
                                   ('q_max_rad',abs(qp-q[ix,:7]).max(axis=2)),('dq_max_rad_s',abs(vp-v[ix,:7]).max(axis=2))]:
                    errors.setdefault(method+'/'+name+'/'+metric,[]).append(arr[mask])
                for k in ('motion','joint','template24'):
                    wrong=np.flatnonzero(mask&(real[k]!=pg[k]))
                    key=method+'/'+name+'/'+k
                    if len(wrong) and key not in first:
                        j=wrong[0];first[key]=dict(course=item['path'],step=int(s+starts[j]),actual=bool(real[k][j]),predicted=bool(pg[k][j]))
    stats={}
    for k,blocks in errors.items():
        a=np.concatenate(blocks)
        if len(a):stats[k]=dict(n=len(a),mean=a.mean(axis=0).tolist(),p90=np.quantile(a,.9,axis=0).tolist(),maximum=a.max(axis=0).tolist())
    assert jobs==152
    return dict(validation_courses=jobs,terminal_feedback_without_future=terms,support=dict(support),confusion_order=['TN','FP','FN','TP'],
                matrices=table,by_pose_near=perpose,first_disagreement=first,horizon_error=stats)
if sys.argv[1]=='fit':
    p=Path(sys.argv[2]);assert not p.exists();save(p,fit())
else:
    p=read(r/'coefficients.json');assert p['code_sha']==sha(Path(__file__))
    save(Path(sys.argv[2]),evaluate(np.array(p['raw_coefficients'])))
