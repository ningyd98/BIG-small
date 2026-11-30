"""Offline causal predictive screen. Historical physical centers are evaluation-only."""
import ast,hashlib,json
from pathlib import Path
from collections import Counter
from itertools import combinations
import numpy as np
r=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for k,h in json.loads((r/'plan.json').read_bytes())['inputs'].items():assert sha(Path(k))==h
old=r.parent/'round-g1-causal-eight-step-response-20261130';src=old/'model.py'
tree=ast.parse(src.read_bytes());tree.body=tree.body[:next(i for i,n in enumerate(tree.body) if isinstance(n,ast.If) and 'sys.argv' in ast.unparse(n.test))]
g={'__file__':str(src)};exec(compile(tree,str(src),'exec'),g)
states,gates=g['states'],g['gates'];coeff=np.array(json.loads((old/'coefficients.json').read_bytes())['raw_coefficients'])
def encoder_velocity(q,v):
    return (g['fk'](q+v/240)-g['fk'](q))*240
def trajectory(method,q,v,u,prev_q,prev_v):
    q0=q.copy();v0=v.copy();qs=[q0];vs=[v0];override=None
    if method=='acceleration':
        h=np.arange(9)[None,:,None]
        delta=v-prev_v;qs=q[:,None,:]+(v[:,None,:]*h+.5*delta[:,None,:]*h*h)/240
        vs=v[:,None,:]+delta[:,None,:]*h
        vk=encoder_velocity(q,v);oldv=encoder_velocity(prev_q,prev_v)
        override=vk[:,None,:]+h*(vk-oldv)[:,None,:]
        return qs,vs,override
    for _ in range(8):
        if method=='pd':v0=v0+(u-q0)*coeff[:,0]+v0*coeff[:,1]+coeff[:,2]
        q0=q0+v0/240;qs.append(q0);vs.append(v0)
    return np.stack(qs,axis=1),np.stack(vs,axis=1),override
def direct(a,b):
    va,vb=a[:,-3:],b[:,-3:];s,t=np.linalg.norm(va,axis=1),np.linalg.norm(vb,axis=1)
    return bool((abs(a-b)<=g['tol']).all() and (s>.0025).all() and (t>.0025).all() and
                ((va*vb).sum(1)>=g['angle_min']*s*t).all())
def templates(a):return [i for i,ref in enumerate(g['refs']) if direct(a,ref)]
table={}; first=[];samples={}; counts=Counter();controls=0
methods=('pd','frozen_velocity','acceleration')
for item,start,q,v,u,c,goal,safe in g['course_data']('validation'):
    key=item['path'];pose=json.dumps(item['pose']);n=len(q);times=np.arange(0,n,8);assert times[-1]+1==n
    counts['courses']+=1;counts['scheduled']+=len(times);counts['no_future']+=1;counts['no_same_stage_history']+=1
    xyz=g['fk'](q[times,:7]);near=np.linalg.norm(xyz-goal,axis=1)<=.015
    t=times[:-1];ix=t[:,None]+np.arange(9)
    a,_=states(q[ix,:7],v[ix,:7],q[ix,7:9],v[ix,7:9],c[ix]);ag=gates(a)
    for method in methods:
        elig=times>0 if method=='acceleration' else np.ones(len(times),bool);ts=times[elig]
        prev=np.maximum(ts-1,0)
        qp,vp,ov=trajectory(method,q[ts,:7],v[ts,:7],u[ts],q[prev,:7],v[prev,:7])
        if method=='acceleration':
            # Independent prefix-only call at the midpoint. No full future arrays enter trajectory().
            k=len(ts)//2;j=ts[k];qq=q[:j+1,:7];vv=v[:j+1,:7]
            tmp=trajectory(method,qq[-1:],vv[-1:],np.full((1,7),np.nan),qq[-2:-1],vv[-2:-1])
            assert np.allclose(tmp[0][0],qp[k]) and np.array_equal(tmp[2][0],ov[k]);controls+=1
        shape=(len(ts),9,2);fg=np.broadcast_to(q[ts,None,7:9],shape);df=np.broadcast_to(v[ts,None,7:9],shape)
        center=np.broadcast_to(c[ts,None,:],(len(ts),9,3))
        pred,_=states(qp,vp,fg,df,center)
        if ov is not None:pred[:,:,-3:]=ov
        pg=gates(pred);indices=np.flatnonzero(elig);valid=indices[:-1]
        for name,mask in [('all',np.ones(len(times),bool)),('near',near),('common_all',times>0),('common_near',(times>0)&near)]:
            ids=valid[mask[valid]];pi=np.flatnonzero(mask[valid])
            dest=table.setdefault(method+'/'+name,dict())
            for gate in ('motion','joint','template24'):
                y,h=ag[gate][ids],pg[gate][pi];bins=np.bincount((2*y+h).astype(int),minlength=4)
                d=dest.setdefault(gate,Counter());d.update(dict(zip(('TN','FP','FN','TP'),map(int,bins))))
                d['missing_past']+=int((mask&~elig).sum());d['missing_future']+=int(mask[-1]);d['scheduled']+=int(mask.sum())
        hits=np.flatnonzero(near[indices]&pg['motion'])
        row=dict(course=key,pose=pose,method=method,status='NO_HIT')
        if len(hits):
            i=int(hits[0]);j=int(indices[i]);row.update(step=int(start+times[j]),relative=int(times[j]))
            if j==len(times)-1:row['status']='NO_FUTURE'
            else:
                x=a[j];ps=pred[i];row.update(status='OBSERVED',actual_motion=bool(ag['motion'][j]),
                    actual_safe=bool(safe[ix[j]].all()),actual_templates=templates(x),predicted_templates_conditional=templates(ps),
                    speed_mm_s=(1000*np.linalg.norm(x[:,-3:],axis=1)).tolist(),vz_mm_s=(1000*x[:,-1]).tolist())
                vel=x[:,-3:];sp=np.linalg.norm(vel,axis=1)
                row['angle_deg']=[None if sp[0]*s==0 else float(np.rad2deg(np.arccos(np.clip(w@vel[0]/(s*sp[0]),-1,1)))) for w,s in zip(vel,sp)]
                samples[(method,key)]=x
        first.append(row)
pairs={}
for method in methods:
    pool=[x for x in first if x['method']==method and x['status']=='OBSERVED'];d=Counter()
    for a,b in combinations(pool,2):
        if a['pose']==b['pose']:continue
        d['different_pose_course_pairs']+=1
        if not (a['actual_motion'] and b['actual_motion'] and a['actual_safe'] and b['actual_safe']):continue
        d['both_true_safe_motion']+=1
        matched=direct(samples[(method,a['course'])],samples[(method,b['course'])]);d['direct_24_and_direction']+=int(matched)
        d['direct_and_shared_frozen_template']+=int(matched and bool(set(a['actual_templates'])&set(b['actual_templates'])))
    pairs[method]=d
for meth in methods[:2]:
    oldres=json.loads((old/'validation-primary.json').read_bytes())
    for scope in ('all','near'):
        for gate in ('motion','joint','template24'):
            d=table[meth+'/'+scope][gate];assert [d[k] for k in ('TN','FP','FN','TP')]==oldres['matrices'][meth+'/'+scope][gate]
print(json.dumps(dict(counts=counts,controls=controls,matrices=table,first=first,pairs=pairs),indent=2))
