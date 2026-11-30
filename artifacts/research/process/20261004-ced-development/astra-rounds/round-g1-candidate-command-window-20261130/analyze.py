"""FK-only readback of archived command nodes and separately recorded software encoders."""
import gzip,hashlib,importlib.util,json,sys
from pathlib import Path
import numpy as np
import mujoco as mj
from scipy.interpolate import CubicSpline

here=Path(__file__).resolve().parent
repo=Path.cwd()
plan=json.loads((here/'plan.json').read_bytes())
for n,h in plan['inputs'].items():assert hashlib.sha256((repo/n).read_bytes()).hexdigest()==h
tree=repo/'experiments/results/g1-training-single-runtime-20261130/builds'/plan['candidate']/'runtime-source'
rd=here.parent.relative_to(repo)
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
traj=load('command_trajectory',tree/rd/'round-g1-bounded-training-handoff-20261130/trajectory.py')
domain=load('original_domain',tree/'scripts/graduation/g1_complete_cv_support_domain.py')
xml=json.loads((tree/'training/issuance/batches/train-supervised-fit/fit-a/allocation.json').read_bytes())['geometry']['asset_path']
model=mj.MjModel.from_xml_path(str(tree/xml));data=mj.MjData(model);site=model.site('tcp').id
def fk(q):
    data.qpos[:7]=q
    mj.mj_fwdPosition(model,data)
    return data.site_xpos[site].copy()
def exact(q,v):
    fk(q);jp=np.zeros((3,model.nv));jr=jp.copy()
    mj.mj_jacSite(model,data,jp,jr,site)
    return jp[:,:7]@v
def stats(vel):
    speed=np.linalg.norm(vel,axis=1)
    dots=vel@vel[0];den=speed*speed[0];angle=np.full(len(speed),np.nan)
    ok=den>0;angle[ok]=np.rad2deg(np.arccos(np.clip(dots[ok]/den[ok],-1.,1.)))
    passes=(speed>.0025)&(speed<=.020)&(vel[:,2]<0)&(angle<=18)
    return dict(speed_mm_s=(speed*1000).tolist(),vz_mm_s=(vel[:,2]*1000).tolist(),
                angle_deg=[float(a) if np.isfinite(a) else None for a in angle],passed=bool(passes.all()),
                passed_points=int(passes.sum()))
def goal_at(case,mode,t):
    p=np.array([.447,0.,.045] if case=='fit-a' else [.4435,.005,.047])
    if mode in ('update','two') and t>=8:p[0]+=.001
    if mode=='two' and t>=40:p[1]-=.001
    return p

arch=json.loads(gzip.decompress((here.parent/'round-g1-training-visual-reference-update-20261130/final-recording.json.gz').read_bytes()))
jobs=[r for r in arch if r['mode'] in ('zero','update','two')]
raw=np.load(here/'software-states.npz');all_rows={};reports=[]
for r in jobs:
    case,mode=r['case'],r['mode'];ticks=np.array([c[0] for c in r['commands']]);nodes=np.array([c[1] for c in r['commands']])
    assert np.array_equal(ticks,np.arange(len(nodes))*5)
    first_final=np.flatnonzero(np.any(nodes!=nodes[-1],axis=1))[-1]+1
    spline=CubicSpline(ticks[:first_final+1]/240,nodes[:first_final+1],bc_type=((1,np.zeros(7)),(1,np.zeros(7))))
    bounds=traj.bounds(spline);joint_limits=model.jnt_range[:7]
    rates=np.diff(nodes,axis=0)*48;acc=np.diff(np.vstack([np.zeros(7),rates,np.zeros(7)]),axis=0)*48
    grid_ok=bool((nodes>=joint_limits[:,0]+.001).all() and (nodes<=joint_limits[:,1]-.001).all()
        and abs(rates).max()<=.5 and abs(acc).max()<=.5/.3)
    spline_ok=bool((bounds[:,0,0]>=joint_limits[:,0]+.001).all() and (bounds[:,0,1]<=joint_limits[:,1]-.001).all()
        and abs(bounds[:,1]).max()<=.5 and abs(bounds[:,2]).max()<=.5/.3)
    old=next(j for j in jobs if j['case']==case and j['mode']=='zero')
    reference=np.array([c[1] for c in old['commands']])
    delta=np.flatnonzero(np.any(reference!=nodes,axis=1))
    assert (mode=='zero' and not delta.size) or ticks[delta[0]]==10
    first2=None
    if mode=='two':
        single=next(j for j in jobs if j['case']==case and j['mode']=='update')
        first2=int(ticks[np.flatnonzero(np.any(nodes!=np.array([c[1] for c in single['commands']]),axis=1))[0]])
        assert first2==40
    folder=repo/'experiments/results/g1-skill-handoff-20261125/physical-capture-01'/case
    start,=[a['start_step'] for a in json.loads((folder/'actions.json').read_bytes()) if a['stage']=='APPROACH']
    with np.load(folder/'normal.npz') as n:
        assert n['step'][start]==start
        fingers=n['q'][start,7:9];center=n['centers'][start,10]
    states=raw[case+'_'+mode]
    assert np.array_equal(states[:,0],np.arange(1,r['tick']+1))
    tick=np.arange(r['tick']+1)
    hold=nodes[tick//5];vhold=np.diff(hold,axis=0,prepend=hold[:1])*240
    recorder=np.vstack([nodes[:1],states[:,1:8]]);vrec=np.vstack([np.zeros(7),states[:,8:]])
    assert np.array_equal(recorder[1:],hold[:-1]) and np.array_equal(vrec[1:],vhold[:-1])
    interp=np.minimum(tick,ticks[first_final])/240
    qs=spline(interp);vs=spline(interp,1);vs[tick>ticks[first_final]]=0
    seg=np.minimum(tick//5,len(nodes)-2);frac=np.minimum((tick-seg*5)/5,1.)
    linear=nodes[seg]+(nodes[seg+1]-nodes[seg])*frac[:,None]
    vl=rates[seg];vl[-1]=0
    err=float(np.linalg.norm(fk(nodes[-1])-goal_at(case,mode,tick[-1])))
    quat=np.empty(4);mj.mju_mat2Quat(quat,data.site_xmat[site])
    orient=float(np.degrees(2*np.arccos(np.clip(abs((quat[0]+quat[2])/np.sqrt(2)),0,1))))
    assert err<1e-8 and orient<.0001 and grid_ok and tick[-1]<=2400
    report=dict(case=case,mode=mode,end_tick=int(tick[-1]),first_change=None if not delta.size else int(ticks[delta[0]]),
        second_change=first2,endpoint_error_m=err,orientation_deg=orient,grid_limits=grid_ok,spline_limits=spline_ok,
        grid_max_v=float(abs(rates).max()),grid_max_a=float(abs(acc).max()),spline_max_v=float(abs(bounds[:,1]).max()),
        spline_max_a=float(abs(bounds[:,2]).max()),modes={})
    for name,q,v in [('clamped_spline',qs,vs),('linear',linear,vl),('held',hold,vhold),('recorder',recorder,vrec)]:
        grids=list(range(0,len(tick),8))
        anchor=next(i for i in grids if np.linalg.norm(fk(q[i])-goal_at(case,mode,i))<=.015)
        assert anchor+8<len(tick)
        f,df,c=fingers,np.zeros(2),center
        if name=='recorder':
            f=np.array([.031,.034]);df=np.array([.001,-.002])
            fk(q[anchor]);c=data.geom('object_geom').xpos.copy()
        rows=[];vel=[]
        for i in range(anchor,anchor+9):
            pos=fk(q[i]);fd=240*(fk(q[i]+v[i]/240)-pos)
            tcp_v=(pos-fk(q[i-1]))*240 if name in ('held','recorder') else exact(q[i],v[i])
            vel.append(tcp_v);rows.append(np.r_[q[i],v[i],f,df,pos-c,fd])
        all_rows[(case,mode,name)]=np.array(rows)
        report['modes'][name]=dict(anchor=anchor,previous_distance_mm=1000*np.linalg.norm(fk(q[anchor-8])-goal_at(case,mode,anchor-8)),
            anchor_distance_mm=1000*np.linalg.norm(fk(q[anchor])-goal_at(case,mode,anchor)),kinematic=stats(np.array(vel)),
            original_state_rows=stats(np.array(rows)[:,-3:]),surrogate_finger_m=f.tolist(),
            arm_axis_fd_peak_v=float(abs(np.diff(q,axis=0)*240).max()),arm_axis_fd_peak_a=float(abs(np.diff(q,n=2,axis=0)*240**2).max()))
    reports.append(report)
cross=[]
for mode in ('zero','update'):
    for name in ('clamped_spline','linear','held','recorder'):
        a,b=(all_rows[(case,mode,name)] for case in ('fit-a','fit-b'))
        ratios=np.max(abs(a-b)/domain.TOLERANCE,axis=1)
        matched=[domain.locate(x,y[None])==0 and domain.locate(y,x[None])==0 for x,y in zip(a,b,strict=True)]
        rates_ok=all(stats(v[:,-3:])['passed'] for v in (a,b))
        cross.append(dict(mode=mode,interpretation=name,matched=matched,max_ratio=float(ratios.max()),
                          complete_motion_and_cross=bool(all(matched) and rates_ok)))
out=Path(sys.argv[1]);out.write_text(json.dumps(dict(jobs=reports,cross=cross),indent=2,allow_nan=False)+'\n')
if len(sys.argv)>2:np.savez_compressed(sys.argv[2],**{'__'.join(k):v for k,v in all_rows.items()})
