import gzip,hashlib,importlib.util,json
from pathlib import Path
import numpy as np
import mujoco as mj
from reference import path,phase
r=Path(__file__).resolve().parent;d=r.parent
plan=json.loads((r/'plan.json').read_bytes())
for n,h in plan['inputs'].items():assert hashlib.sha256(Path(n).read_bytes()).hexdigest()==h
tree=next(Path(n).parent for n in plan['inputs'] if '59772a83' in n and n.endswith('runtime-build.json'))
recipe=json.loads((d/'round-g1-training-endwing-execution-recipes-20261130/fit-a.json').read_bytes())
model=mj.MjModel.from_xml_path(str(tree/recipe['settings']['model_path']));data=mj.MjData(model);site=model.site('tcp').id
old=json.loads(gzip.decompress((d/'round-g1-training-visual-reference-update-20261130/final-recording.json.gz').read_bytes()))
tmpl=np.load(d/'round-g1-candidate-command-window-20261130/rows.npz');tol=np.repeat([.10,.10,.003,.030,.025,.035],[7,7,2,2,3,3])
def fk(q):
    data.qpos[:7]=q;mj.mj_kinematics(model,data);return data.site_xpos[site].copy()
def stats(v):
    speed=np.linalg.norm(v,axis=1);angles=[]
    for x,s in zip(v,speed):angles.append(float(np.degrees(np.arccos(np.clip(x@v[0]/(s*speed[0]),-1,1)))) if s*speed[0]>0 else None)
    drops=-np.diff(speed)*1000
    return dict(speed_mm_s=(speed*1000).tolist(),vz_mm_s=(v[:,2]*1000).tolist(),angles=angles,
                minimum_drop_mm_s=float(min(drops)),strict=bool((drops>0).all()),
                sufficient_uniform_speed_error_strictly_below_mm_s=float(min(drops)/2) if min(drops)>0 else None,
                motion=bool((speed>.0025).all() and (speed<=.020).all() and (v[:,2]<0).all() and all(a is not None and a<=18 for a in angles)))
def match(a,b):
    va,vb=a[:,-3:],b[:,-3:];sa,sb=np.linalg.norm(va,axis=1),np.linalg.norm(vb,axis=1)
    return bool((abs(a-b)<=tol).all() and (sa>.0025).all() and (sb>.0025).all() and ((va*vb).sum(1)>=np.cos(np.deg2rad(18))*sa*sb).all())
def nodes(row):
    a=np.array([x[1] for x in row['commands']]);n=np.flatnonzero(np.any(a!=a[-1],axis=1))[-1]+1
    return a[:n+1]
def limits(curve):
    # CubicSpline derivative roots give exact per-axis extrema on the dispatch grid.
    peaks=[]
    for deg in (0,1,2):
        poly=curve.derivative(deg);roots=poly.derivative().roots(extrapolate=False)
        lo=[];hi=[]
        for ax in range(7):
            x=np.r_[curve.x,roots[ax][np.isfinite(roots[ax])]];val=poly(x)[:,ax]*(240**deg)
            lo.append(min(val));hi.append(max(val))
        peaks.append(np.array([lo,hi]))
    return bool((peaks[0][0]>=model.jnt_range[:7,0]+.001).all() and (peaks[0][1]<=model.jnt_range[:7,1]-.001).all() and abs(peaks[1]).max()<=.5 and abs(peaks[2]).max()<=.5/.3),[float(abs(x).max()) for x in peaks]
bank={};result={}
for job in json.loads((r/'record-complete.json').read_bytes()):
    case,mode=job['case'],job['mode'];key=case+'__'+mode
    src=next(x for x in old if (x['case'],x['mode'])==(case,mode));base=np.array(job['source_nodes']);T=(len(base)-1)*5;assert abs(T/240-job['source_duration'])<1e-9
    new=np.array([c[1] for c in job['result']['commands'][:len(base)]]);assert new.shape==base.shape
    goal=np.array([job['result']['target'][k] for k in 'xyz'])
    curve=path(new);orig=path(base);grid=np.arange(len(new))*5
    error=float(abs(new-orig(phase(grid,T))).max());assert error<1e-12
    ok,peaks=limits(curve)
    oldrows=tmpl[key+'__clamped_spline'];anchor=next(t for t in range(48,T,8) if np.linalg.norm(fk(curve(t))-goal)<=.015)
    assert all(np.linalg.norm(fk(curve(t))-goal)>.018 for t in range(0,48,8))  # also covers up to 2 mm programmed corrections
    old_anchor=next(t for t in range(48,T,8) if np.linalg.norm(fk(orig(t))-goal)<=.015)
    states=[];snap=[];linear=[];held=[];delayed=[]
    for t in range(anchor,anchor+9):
        q=curve(t);dq=curve(t,1)*240;v=(fk(q+dq/240)-fk(q))*240
        def jv(q,dq):
            fk(q);mj.mj_comPos(model,data);jp=np.zeros((3,model.nv));mj.mj_jacSite(model,data,jp,None,site);return jp[:,:7]@dq
        snap.append(jv(q,dq));idx=t//5;frac=(t%5)/5
        linear.append(jv((1-frac)*new[idx]+frac*new[idx+1],(new[idx+1]-new[idx])*48))
        held.append(240*(fk(new[t//5])-fk(new[(t-1)//5])))
        delayed.append(240*(fk(new[(t-1)//5])-fk(new[(t-2)//5])))
        # Original software template uses the same slot-specific fixed object center and finger surrogate.
        oldcenter=fk(orig(old_anchor))-oldrows[0,18:21]
        states.append(np.r_[q,dq,oldrows[0,14:18],fk(q)-oldcenter,v])
    a=np.array(states);bank[key]=a
    u=(anchor-40)/(T-40);accel=-.25*(6*u-2)/(T-40)*240
    result[key]=dict(anchor=anchor,anchor_end=anchor+8,nominal_source_tick=float(phase(anchor,T)),old_anchor=old_anchor,
        duration=T,settled=job['result']['tick'],command_error_rad=error,endpoint_error_m=float(np.linalg.norm(fk(new[-1])-goal)),
        grid_peak_v=float(abs(np.diff(new,axis=0)*48).max()),grid_peak_a=float(abs(np.diff(np.vstack([np.zeros(7),np.diff(new,axis=0)*48,np.zeros(7)]),axis=0)*48).max()),
        exact_spline_bounds=ok,peaks=peaks,phase_accel_at_entry_per_s=accel,
        phase_cruise=bool(180<phase(anchor,T) and phase(anchor+8,T)<T-180),
        old_window=stats(oldrows[:,-3:]),proposed=stats(a[:,-3:]),jacobian=stats(np.array(snap)),linear=stats(np.array(linear)),
        held=stats(np.array(held)),delayed_recorder=stats(np.array(delayed)),
        template_matches=[n for n in tmpl if n.endswith('__clamped_spline') and match(a,tmpl[n])])
    held_anchor=next(t for t in range(48,T,8) if np.linalg.norm(fk(new[t//5])-goal)<=.015)
    lin_anchor=next(t for t in range(48,T,8) if np.linalg.norm(fk(new[t//5]+(t%5)/5*(new[t//5+1]-new[t//5]))-goal)<=.015)
    result[key]['held_own']=dict(anchor=held_anchor,window=stats(np.array([240*(fk(new[t//5])-fk(new[(t-1)//5])) for t in range(held_anchor,held_anchor+9)])))
    result[key]['linear_own']=dict(anchor=lin_anchor,window=stats(np.array([jv(new[t//5]+(t%5)/5*(new[t//5+1]-new[t//5]),(new[t//5+1]-new[t//5])*48) for t in range(lin_anchor,lin_anchor+9)])))
    obs=job['software_window'];speed=[]
    for row in obs:
        q=np.array(row['joint_positions_rad']);dq=np.array(row['joint_velocities_rad_s']);speed.append(240*(fk(q+dq/240)-fk(q)))
    result[key]['actual_recorder']=dict(anchor=job['software_anchor'],window=stats(np.array(speed)),
        minimum_fingers=np.min([x['finger_positions_m'] for x in obs],axis=0).tolist(),
        contacts=[x['contact_pairs'] for x in obs],source='synthetic recording backend')
pairs={mode:match(bank['fit-a__'+mode],bank['fit-b__'+mode]) for mode in ('zero','update')}
print(json.dumps(dict(rows=result,pairs=pairs),indent=2))
