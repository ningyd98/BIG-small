"""Original MuJoCo FK only. All actual response samples come from archived native encoder rows."""
import gzip,hashlib,json,math,sys
from pathlib import Path
import mujoco as mj
import numpy as np

r=Path(__file__).resolve().parent
plan=json.loads((r/'plan.json').read_bytes())
for f,h in plan['inputs'].items():assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h
rawroot=Path('experiments/results/g1-skill-handoff-20261125/physical-capture-01')
prior=r.parent/'round-g1-candidate-command-window-20261130'
windows=json.loads((prior/'windows.json').read_bytes())['jobs']
arch=json.loads(gzip.decompress((r.parent/'round-g1-training-visual-reference-update-20261130/final-recording.json.gz').read_bytes()))
old=Path('experiments/results/g1-complete-cv-repair-20261125/builds/9ed09852049be122ae5ff684af8d89e20012dcae7486db44e93421e075d57caf/runtime-source')
new=Path('experiments/results/g1-training-single-runtime-20261130/builds/511b159c390e5592383ee56575ae6c8e8841934f6c488c6654464275046d215b/runtime-source')
xml=json.loads((new/'training/issuance/batches/train-supervised-fit/fit-a/allocation.json').read_bytes())['geometry']['asset_path']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
model=mj.MjModel.from_xml_path(str(old/xml));data=mj.MjData(model);site=model.site('tcp').id
def fk(q):
    data.qpos[:7]=q;mj.mj_fwdPosition(model,data);return data.site_xpos[site].copy()
def velocity(q,v):
    return 240*(fk(q+v/240)-fk(q))
def angle(x,y):
    den=np.linalg.norm(x)*np.linalg.norm(y)
    return float(np.degrees(np.arccos(np.clip(x@y/den,-1,1)))) if den>0 else 180.
def features(u,prev,prior,phase):
    v=(u-prev)*48;vp=(prev-prior)*48;a=(v-vp)*48
    q=u+v*phase/240
    return np.r_[u,v,vp,a,velocity(q,v)],q,v
def load(case):
    base=rawroot/case
    summary=json.loads((base/'summary.json').read_bytes())
    assert summary['role']=='train' and summary['case']==case and summary['registered_build']==old.parent.name
    action,=[j for j in json.loads((base/'actions.json').read_bytes()) if j['stage']=='APPROACH']
    s,e=action['start_step'],action['step'];cmds=json.loads((base/'commands.json').read_bytes())
    cmds=[c for c in cmds if c['type']=='joint_target' and c['accepted'] and s<=c['physics_step']<e]
    u={c['physics_step']:np.array(c['applied_target_positions_rad']) for c in cmds}
    assert len(u)==len(cmds) and all((k-s)%5==0 for k in u)
    rows=[];fker=[];joins=0;pre_changed=0;vs=[]
    with np.load(base/'normal.npz') as z:
        assert np.array_equal(z['step'][s:e+1],np.arange(s,e+1))
        for k in u:
            pre_changed+=not np.array_equal(z['command_q'][k],u[k])
            for t in range(k+1,min(k+5,e)+1):
                assert z['stage'][t]=='APPROACH' and np.array_equal(z['command_q'][t],u[k])
                joins+=1
                if k-5 not in u or k-10 not in u:continue
                x,q,v=features(u[k],u[k-5],u[k-10],t-k)
                actual=z['q'][t,:7];dq=z['qvel'][t,:7];P=fk(actual);V=velocity(actual,dq)
                fker.append([np.linalg.norm(P-z['tcp'][t]),np.linalg.norm(fk(z['q'][t-1,:7])-z['tcp'][t])])
                vs.append(np.linalg.norm(V))
                err=np.r_[np.abs(actual-q),np.abs(dq-v),np.abs(P-fk(q)),np.linalg.norm(V-x[-3:])]
                rows.append((t,t-k,x,err))
    return rows,dict(start=s,end=e,feedback_ticks=list(range(s,e+1,8)),native_commands=len(u),
        post_steps=e-s,matched_post_steps=joins,changed_at_issue=pre_changed,
        warmup_or_unobserved=e-s-len(rows),scored=len(rows),seed=summary['seed'],
        max_stored_tcp_vs_post_pre_FK_mm=(1000*np.max(fker,axis=0)).tolist(),
        actual_speed_range_mm_s=(1000*np.array([min(vs),max(vs)])).tolist())

ab=[];info={}
for case in ('fit-a','fit-b'):
    rows,info[case]=load(case);ab.extend(rows)
phase={p:np.stack([v[2] for v in ab if v[1]==p]) for p in range(1,6)}
caps={p:np.max([v[3] for v in ab if v[1]==p],axis=0) for p in phase}
def domain(x,p):
    bank=phase[p];tol=np.repeat([.10,.10,.10,4.8],7)
    same=(abs(bank[:,:28]-x[:28])<=tol).all(axis=1)
    a=np.linalg.norm(x[-3:]);b=np.linalg.norm(bank[:,-3:],axis=1)
    direction=b<=.0025 if a<=.0025 else (b>.0025)&(bank[:,-3:]@x[-3:]>=a*b*np.cos(np.radians(18)))
    outside=((x[:28]<bank[:,:28].min(axis=0))|(x[:28]>bank[:,:28].max(axis=0))).reshape(4,7).any(axis=1)
    return bool((same&direction).any()),outside.tolist()

out=Path(sys.argv[1]);out.mkdir(exist_ok=True)
design=dict(inputs={k:v for k,v in info.items()},phase_max_abs_q_dq_P_norm_V={p:caps[p].tolist() for p in phase},
            estimator='three current/past commands; phase indexed maxima only on fit-a/b',source_sha256=sha(Path(__file__)))
design_bytes=(json.dumps(design,sort_keys=True,indent=2)+'\n').encode()
if sys.argv[2]=='freeze':
    with (out/'design.json').open('xb') as f:f.write(design_bytes)
    sys.exit(0)
assert design_bytes==(r/'design.json').read_bytes()
rows,info['fit-c']=load('fit-c');first=None;first_domain=None;in_count=0;passed=0;in_passed=0;outside=np.zeros(4,int);holdout=[]
for t,p,x,err in rows:
    inside,box=domain(x,p);ok=bool((err<=caps[p]).all());in_count+=inside;passed+=ok;in_passed+=inside and ok;outside+=box
    row=dict(step=t,phase=p,in_domain=inside,outside_by_group=box,passed=ok,failed_columns=np.flatnonzero(err>caps[p]).tolist(),
             actual_errors=err.tolist(),TCP_velocity_cap_mm_s=float(caps[p][-1]*1000))
    holdout.append(row)
    if not ok and first is None:first=row
    if not inside and first_domain is None:first_domain=t
candidate=[]
for sr in windows:
    case,mode=sr['case'],sr['mode'];a=sr['modes']['clamped_spline']['anchor']
    record=next(v for v in arch if v['case']==case and v['mode']==mode)
    nodes=np.array([c[1] for c in record['commands']]);lane=[]
    for t in range(a,a+9):
        k=(t-1)//5*5;i=k//5;p=t-k
        x,q,v=features(nodes[i],nodes[i-1],nodes[i-2],p);V=x[-3:];speed=np.linalg.norm(V);eps=caps[p][-1]
        inside,box=domain(x,p);cone=math.degrees(math.asin(eps/speed)) if eps<speed else 180.
        if not lane: v0=V.copy();cone0=cone
        angular_margin=18-angle(v0,V)-cone0-cone
        lane.append(dict(t=t,phase=p,in_domain=inside,outside_by_group=box,command_velocity_m_s=V.tolist(),
            observed_error_cap_mm_s=1000*eps,pred_speed_mm_s=1000*speed,lower_margin_mm_s=1000*(speed-eps-.0025),
            upper_margin_mm_s=1000*(.020-speed-eps),down_margin_mm_s=1000*(-V[2]-eps),
            angular_margin_deg=angular_margin,cone_deg=cone,command_q=q.tolist(),command_dq=v.tolist(),tcp=fk(q).tolist()))
    candidate.append(dict(case=case,mode=mode,anchor=a,rows=lane))
pairs=[]
for mode in ('zero','update'):
    aa,bb=[next(j for j in candidate if j['case']==c and j['mode']==mode)['rows'] for c in ('fit-a','fit-b')]
    for offset,(a,b) in enumerate(zip(aa,bb)):
        x,y=caps[a['phase']],caps[b['phase']]
        gapq=.1-np.abs(np.array(a['command_q'])-b['command_q'])-x[:7]-y[:7]
        gapv=.1-np.abs(np.array(a['command_dq'])-b['command_dq'])-x[7:14]-y[7:14]
        # Only the coordinate transform term can be assessed conditional on known object centres.
        with np.load(prior/'rows.npz') as saved:
            centers=[]
            for c in ('fit-a','fit-b'):
                s=saved[f'{c}__{mode}__clamped_spline'][offset];centers.append(fk(s[:7])-s[18:21])
        pt=np.array(a['tcp'])-centers[0]-(np.array(b['tcp'])-centers[1])
        gapP=.025-abs(pt)-x[14:17]-y[14:17]
        va,vb=[np.array(j['command_velocity_m_s']) for j in (a,b)]
        gapV=.035-abs(va-vb)-x[-1]-y[-1]
        pairs.append(dict(mode=mode,offset=offset,min_q_margin=float(gapq.min()),min_dq_margin=float(gapv.min()),
            min_tcp_relative_margin_if_fixed_center_m=float(gapP.min()),min_V_margin_m_s=float(gapV.min()),
            angle_margin_deg=18-angle(va,vb)-a['cone_deg']-b['cone_deg'],four_finger_channels='unknown'))
paths=[xml,'src/cloud_edge_robot_arm/simulation/mujoco/visual_servo.py','src/cloud_edge_robot_arm/simulation/mujoco/motion_controller.py',
       'src/cloud_edge_robot_arm/simulation/mujoco/backend.py','src/cloud_edge_robot_arm/simulation/mujoco/skill_robot.py']
result=dict(info=info,domain_sources={k:{'historical':sha(old/k),'candidate':sha(new/k)} for k in paths},
            validation=dict(total=len(rows),in_domain=in_count,passed=passed,passed_in_domain=in_passed,
                            first_failed=first,first_outside=first_domain,outside_group_counts=outside.tolist()),
            candidate=candidate,pairs=pairs)
(out/'result.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
(out/'fit-c-all-steps.json').write_text(json.dumps(holdout,sort_keys=True,separators=(',',':'))+'\n')
