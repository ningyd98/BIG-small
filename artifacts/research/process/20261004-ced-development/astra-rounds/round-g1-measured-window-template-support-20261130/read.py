"""Fixed-split census; validation reads only its preregistered course."""
import ast,hashlib,json,sys
from collections import Counter
from itertools import combinations
from pathlib import Path
import numpy as np
r=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_bytes())
for k,h in load(r/'plan.json')['inputs'].items():assert sha(k)==h
old=r.parent/'round-g1-causal-eight-step-response-20261130';src=old/'model.py'
tree=ast.parse(src.read_bytes());tree.body=tree.body[:next(i for i,n in enumerate(tree.body) if isinstance(n,ast.If) and 'sys.argv' in ast.unparse(n.test))]
g={'__file__':str(src)};exec(compile(tree,str(src),'exec'),g)
with np.load(g['reg']['file']) as f:names=[k for k in f if k.endswith('__clamped_spline')]
labels=[f'{k}{i+1}' for k,n in [('q',7),('dq',7),('finger_pos',2),('finger_vel',2)] for i in range(n)]+[f'{p}_{ax}' for p in ('tcp_minus_cube','tcp_velocity') for ax in 'xyz']
def compare(a,b):
    diff=np.abs(a-b);v,w=a[:,-3:],b[:,-3:];s,t=np.linalg.norm(v,axis=1),np.linalg.norm(w,axis=1)
    bad=diff>g['tol'];den=s*t;cos=np.divide(np.sum(v*w,axis=1),den,out=np.zeros(9),where=den>0);angle=np.rad2deg(np.arccos(np.clip(cos,-1,1)))
    direction=((s>.0025)&(t>.0025)&(np.sum(v*w,axis=1)>=g['angle_min']*den))|((s<=.0025)&(t<=.0025))
    failures=[]
    for h in range(9):
        if bad[h].any() or not direction[h]:
            failures.append(dict(offset=h,angle_deg=float(angle[h]),direction_failed=not bool(direction[h]),
                                  component_excess={labels[i]:dict(delta=float(diff[h,i]),limit=float(g['tol'][i])) for i in np.flatnonzero(bad[h])}))
    return dict(match=not failures,first=None if not failures else failures[0]['offset'],failures=failures)
def matrix(z,k):
    ix=np.arange(k,k+9)
    return g['states'](z['q'][ix,:7],z['qvel'][ix,:7],z['q'][ix,7:9],z['qvel'][ix,7:9],z['cube'][ix])[0]
def tmpl(a):return {name:compare(a,b) for name,b in zip(names,g['refs'],strict=True)}
if sys.argv[1]=='design':
    out=[];counts=Counter();per={};poses=set();jobs=set()
    for item,s,q,v,u,c,goal,safe in g['course_data']('design'):
        pose=json.dumps(item['pose']);poses.add(pose);counts['courses']+=1
        per.setdefault(pose,Counter())['courses']+=1
        ticks=np.arange(0,len(q),8);dist=np.linalg.norm(g['fk'](q[ticks,:7])-goal,axis=1)
        counts['scheduled']+=len(ticks);counts['near_scheduled']+=int((dist<=.015).sum())
        for t in ticks[dist<=.015]:
            if t+8>=len(q):counts['near_no_future']+=1;continue
            counts['near_complete']+=1;ix=t+np.arange(9);a,_=g['states'](q[ix,:7],v[ix,:7],q[ix,7:9],v[ix,7:9],c[ix])
            gate=g['gates'](a[None]);safe9=bool(safe[ix].all()); counts['safe']+=safe9;counts['motion']+=bool(gate['motion'][0])
            if safe9 and gate['motion'][0]:
                counts['joint_motion_safety']+=1;per[pose]['windows']+=1;jobs.add(item['path'])
                out.append(dict(path=item['path'],pose=item['pose'],step=int(s+t),rows=a.tolist(),templates=tmpl(a)))
    pairs=[]
    for a,b in combinations(out,2):
        if a['pose']==b['pose']:continue
        pairs.append(dict(left=[a['path'],a['step']],right=[b['path'],b['step']],comparison=compare(np.asarray(a['rows']),np.asarray(b['rows']))))
    assert len(poses)==27 and counts['courses']==388
    print(json.dumps(dict(counts=counts,poses=per,qualified_jobs=len(jobs),windows=out,cross_pose_pairs=pairs),indent=2))
else:
    design_file=r/'design-1.json'
    assert sha(design_file)==(r/'design-freeze.sha256').read_text().split()[0]
    path=Path('experiments/results/g1-grasp-approach-selection-20261125/physical-selection-01/courses/learn08/h16_t+0/result.json')
    item,=[i for i in g['course']['rows'] if i['path']==str(path)]
    assert g['role_by_pose'][tuple(item['pose'])]=='validation'
    zpath=path.with_name('series.npz')
    for f in (path,zpath):assert sha(f)==g['course']['inputs'][str(f)]
    meta=load(path);k=1328-meta['source_return_step'];assert k%8==0
    with np.load(zpath) as z:
        ix=k+np.arange(9);assert np.all(z['stage'][ix]=='APPROACH') and np.array_equal(z['step'][ix],np.arange(1328,1337))
        a=matrix(z,k)
        assert np.linalg.norm(g['fk'](z['q'][k,:7])-meta['actual_approach_target'])<=.015 and g['gates'](a[None])['motion'][0]
        assert np.all(z['q'][ix,7:9]>=.035) and z['command_open'][ix].all() and not z['contact_count'][ix][:,[0,1,3]].any()
    cross=[dict(path=w['path'],step=w['step'],comparison=compare(a,np.asarray(w['rows']))) for w in load(design_file)['windows'] if w['pose']!=item['pose']]
    print(json.dumps(dict(path=str(path),step=1328,pose=item['pose'],rows=a.tolist(),templates=tmpl(a),design_comparisons=cross),indent=2))
