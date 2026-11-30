"""Independent command ledger, time and final FK checks; no entry or recorder imports."""
from pathlib import Path
import gzip,json
import mujoco
import numpy as np
root=Path(__file__).resolve().parent
raw=json.loads(gzip.decompress((root/'final-recording.json.gz').read_bytes()))
plan=json.loads((root/'plan.json').read_bytes())
model=mujoco.MjModel.from_xml_path(next(p for p in plan['inputs'] if p.endswith('.xml')))
data=mujoco.MjData(model)
ref={r['case']:r for r in raw if r['mode']=='zero'}
out=[]
for r in raw:
    ticks=np.array([c[0] for c in r['commands']])
    q=np.array([c[1] for c in r['commands']])
    assert np.array_equal(ticks,np.arange(0,ticks[-1]+1,5))
    assert [x[0] for x in r['samples']]==list(range(0,r['samples'][-1][0]+1,8))
    dt=5/240
    v=np.diff(q,axis=0)/dt
    a=np.diff(np.vstack([np.zeros(7),v]),axis=0)/dt
    assert abs(v).max()<=.5 and abs(a).max()<=.5/.3
    assert np.all(q>=model.jnt_range[:7,0]+.001) and np.all(q<=model.jnt_range[:7,1]-.001)
    assert r['tick']<=2400 and r['max_latency_s']<=.1
    base=np.array([c[1] for c in ref[r['case']]['commands']])
    assert np.array_equal(base[:2],q[:2])
    change=np.nonzero(np.any(q!=base[:len(q)],axis=1))[0]
    first=int(ticks[change[0]]) if len(change) else None
    if r['mode'] in ('update','two'):
        assert first==10 and r['tick']==ref[r['case']]['tick']
    else:
        assert first is None
    if r['mode']=='two':
        prior=next(v for v in raw if v['case']==r['case'] and v['mode']=='update')
        single=np.array([c[1] for c in prior['commands']])
        assert np.array_equal(single[ticks<40],q[ticks<40])
        assert ticks[np.where(np.any(single!=q,axis=1))[0][0]]==40
    error=None
    angle=None
    if r['reason']=='SUCCEEDED':
        data.qpos[:7]=r['final_q'];mujoco.mj_fwdPosition(model,data)
        goal=np.array([r['target'][k] for k in 'xyz'])
        quat=np.empty(4)
        mujoco.mju_mat2Quat(quat,data.site('tcp').xmat)
        angle=float(2*np.rad2deg(np.arccos(min(1.,abs((quat[0]+quat[2])/np.sqrt(2))))))
        assert angle<1e-4
        expected=np.array([.447,0,.045] if r['case']=='fit-a' else [.4435,.005,.047])
        if r['mode'] in ('update','two'):
            expected[0]+=.001
        if r['mode']=='two':
            expected[1]-=.001
        assert np.allclose(goal,expected,rtol=0,atol=1e-15)
        error=np.linalg.norm(data.site('tcp').xpos-goal)
        assert error<1e-8 and np.array_equal(q[-1],q[-2]) and np.array_equal(q[-1],r['final_q'])
    else:
        assert r['holds']==[r['tick']] and ticks[-1]<r['tick']
    out.append(dict(case=r['case'],mode=r['mode'],reason=r['original_terminal_reason'],
                    first_changed_command_tick=first,terminal_tick=r['tick'],endpoint_error_m=error,orientation_error_deg=angle,
                    max_velocity=float(abs(v).max()),max_acceleration=float(abs(a).max()),
                    maximum_accepted_sample_ms=1000*r['max_latency_s']))
print(json.dumps(out,indent=2))
