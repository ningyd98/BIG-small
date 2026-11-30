import json,hashlib,sys,importlib.util
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import mujoco as mj
from bench_reference import TerminalReference
from cloud_edge_robot_arm.contracts import Pose
from cloud_edge_robot_arm.simulation.mujoco.motion_controller import MuJoCoMotionController,MotionTarget
from cloud_edge_robot_arm.simulation.mujoco.skill_robot import _DOWNWARD
from cloud_edge_robot_arm.simulation.mujoco.visual_servo import VisualServoSession
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
here=Path(__file__).resolve().parent;plan=read(here/'plan.json');runtime=Path(plan['runtime']).resolve()
for name,h in plan['inputs'].items():assert sha(Path(name))==h
assert Path(sys.modules[MuJoCoMotionController.__module__].__file__).resolve().is_relative_to(runtime)
# Applicability algebra is read from the registered later development analysis.
domain=Path('scripts/graduation/g1_complete_cv_support_domain.py')
spec=importlib.util.spec_from_file_location('domain',domain);gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
m=mj.MjModel.from_xml_path(str(runtime/plan['asset']));data=mj.MjData(m);site=m.site('tcp').id
ik=MuJoCoMotionController(SimpleNamespace(_model=m,_data=data,_mujoco=mj))
def tcp(q,f):
    data.qpos[:7]=q;data.qpos[7:9]=f;mj.mj_fwdPosition(m,data);return data.site_xpos[site].copy()
def state(q,v,f,center):
    xyz=tcp(q,f);speed=(tcp(q+v/240,f)-xyz)*240
    return np.r_[q,v,f,[0.,0.],xyz-center,speed]
def advance(pos,vel,goal):
    dt=5/240
    vel=vel+np.clip(np.clip((goal-pos)/dt,-.5,.5)-vel,-(.5/.3)*dt,(.5/.3)*dt)
    return pos+dt*vel,vel
def flags(v):
    speed=np.linalg.norm(v,axis=1)
    moving=(speed>.0025)&(speed<=.020)
    direction=(v@v[0]>=np.cos(np.radians(18))*speed*speed[0])&(speed>0)&(speed[0]>0)
    return dict(speed_mm_s=(speed*1000).tolist(),vz_mm_s=(1000*v[:,2]).tolist(),band_n=int(moving.sum()),down_n=int((v[:,2]<0).sum()),direction_n=int(direction.sum()),all=bool((moving&(v[:,2]<0)&direction).all()))
def run(lane):
    base=Path('experiments/results/g1-skill-handoff-20261125/physical-capture-01')/lane
    summary=read(base/'summary.json');assert summary['role']=='train' and summary['case']==lane
    ph,=[x for x in read(base/'actions.json') if x['stage']=='APPROACH']
    low=Pose(**ph['details']['target_pose']);initial=MotionTarget(low,tuple(_DOWNWARD));cmd=initial
    s,e=ph['start_step'],ph['step']
    assert ph['success'] and ph['servo_feedback_count']==(e-s)//8+1
    with np.load(base/'normal.npz') as z:
        xyz=z['tcp'];q=z['q'];dq=z['qvel'];center=z['centers'][:,10];op=z['command_open'];contacts=z['contacts']
        assert np.array_equal(z['step'],np.arange(len(q)))
    def observe():
        return n,xyz[n],bool(op[n] and min(q[n,7:9])>=.035),not contacts[n,[0,1,3]].any()
    ref=TerminalReference(low,observe); session=VisualServoSession(ref)
    for n in range(s,e+1,8):
        cmd=session.sample(cmd)
        if ref.first is not None:break
    if ref.first is None or n+8>e:return dict(status='no_complete_trigger'),None
    anchor=n; current=cmd
    n+=8;next_cmd=session.sample(cmd)
    targets={c['physics_step']:np.array(c['target_positions_rad']) for c in read(base/'commands.json') if c['type']=='joint_target' and c['accepted'] and s<=c['physics_step']<e}
    last=max(t for t in targets if t<anchor)
    assert last-5 in targets and all(t in targets for t in range(last,anchor+9,5))
    def solve(target):
        data.qpos[:7]=q[anchor,:7]
        return ik._inverse_kinematics(np.array([target.position.x,target.position.y,target.position.z]),np.array(target.orientation_wxyz),site)
    def generated(target):
        goal=solve(target);assert goal is not None
        values={last-5:targets[last-5],last:targets[last]}
        pos=targets[last];vel=(pos-targets[last-5])*48
        for t in range(last+5,anchor+8,5):
            pos,vel=advance(pos,vel,goal);values[t]=pos.copy()
        return values,goal
    original,_=generated(initial);alt,goal=generated(current)
    err=max(abs(pos-targets[t]).max() for t,pos in original.items())
    assert err<1e-11,(lane,err)
    changed=max(abs(pos-targets[t]).max() for t,pos in alt.items())
    interp=[]; held=[]; f=q[anchor,7:9];c=center[anchor]
    for t in range(anchor,anchor+9):
        k=max(k for k in alt if k<=t)
        vel=(alt[k]-alt[k-5])*48
        # Interpolant progresses from the preceding equilibrium to this command over five ticks.
        x=alt[k-5]+(t-k)/240*vel
        interp.append(state(x,vel,f,c));held.append(tcp(alt[k],f))
    ideal=(current.position.z-next_cmd.position.z)*30
    history=np.array([state(q[i,:7],dq[i,:7],q[i,7:9],center[i])[-3:] for i in range(anchor,anchor+9)])
    result=dict(status='kinematic_only',step=anchor,start=s,end=e,source_seed=summary['seed'],goal=summary['aim_m'],requested_z=[current.position.z,next_cmd.position.z],requested_down_mm_s=ideal*1000,control_phase=sorted(t-anchor for t in alt if t>=anchor),native_fixed_reproduction_max_rad=float(err),changed_command_max_rad=float(changed),linear_joint_interpolant=flags(np.array(interp)[:,-3:]),held_target_8_interval=flags(240*np.diff(held,axis=0)),original_fixed_measured=flags(history),new_measured=None)
    return result,np.array(interp)
lanes=[run(lane) for lane in ['fit-a','fit-b']]
a,b=lanes[0][1],lanes[1][1]
cross=None if a is None or b is None else dict(anchor_match=gate.locate(a[0],b[:1]),same_tick_matches=sum(gate.locate(x,y[None]) is not None for x,y in zip(a,b,strict=True)),component_max_ratio=float((abs(a[0]-b[0])/gate.TOLERANCE).max()))
print(json.dumps(dict(lanes=[x for x,_ in lanes],cross=cross),indent=2))
