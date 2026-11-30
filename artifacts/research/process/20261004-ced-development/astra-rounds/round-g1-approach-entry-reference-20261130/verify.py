from pathlib import Path
from types import SimpleNamespace
from contextlib import nullcontext
import ast,hashlib,importlib.util,json,sys
import numpy as np
import mujoco as mj
from reference import EntryReference
from cloud_edge_robot_arm.contracts import Pose
from cloud_edge_robot_arm.simulation.mujoco.motion_controller import MotionTarget,_rotation_error
from cloud_edge_robot_arm.simulation.mujoco.skill_robot import _DOWNWARD
from cloud_edge_robot_arm.simulation.mujoco.visual_servo import VisualServoSession,MuJoCoVisualServoController
from cloud_edge_robot_arm.simulation.mujoco.clearance_control import CartesianMotionReference

here=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
plan=read(here/'plan.json');tree=Path(plan['runtime']).resolve()
for p,h in plan['inputs'].items(): assert sha(Path(p))==h
assert Path(sys.modules[CartesianMotionReference.__module__].__file__).resolve().is_relative_to(tree)
domain=Path('scripts/graduation/g1_complete_cv_support_domain.py')
spec=importlib.util.spec_from_file_location('domain',domain);gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
model=mj.MjModel.from_xml_path(str(tree/plan['asset']));site=model.site('tcp').id
def pose(v):return Pose(x=float(v[0]),y=float(v[1]),z=float(v[2]))
def run(lane):
    src=Path('experiments/results/g1-skill-handoff-20261125/physical-capture-01')/lane
    act,=[x for x in read(src/'actions.json') if x['stage']=='APPROACH']
    start=act['start_step']; low=act['details']['target_pose']
    assert [low[k] for k in 'xyz']==read(src/'summary.json')['aim_m']
    low=np.array([low[k] for k in 'xyz'])
    with np.load(src/'normal.npz') as z:
        # Use only the handoff row. The observed later trajectory is unavailable to the proposal.
        assert int(z['step'][start])==start and bool(z['command_open'][start]) and not z['contacts'][start,[0,1,3]].any()
        q=z['q'][start,:7];dq=z['qvel'][start,:7];f=z['q'][start,7:9];c=z['centers'][start,10];xyz=z['tcp'][start]
    ref=EntryReference(xyz,low); initial=MotionTarget(pose(low),tuple(_DOWNWARD))
    data=mj.MjData(model);data.qpos[:7]=q;data.qvel[:7]=dq;mj.mj_forward(model,data)
    cmds=[v for v in read(src/'commands.json') if v['physics_step']<=start and v['accepted'] and v['type'] in ('hold_current_joints','joint_target')]
    # MOVE_ABOVE exits on HOLD; a same-tick subsequent APPROACH target is not an incoming command.
    hold=next(v for v in reversed(cmds) if v['physics_step']==start and v['type']=='hold_current_joints')
    sent=SimpleNamespace(positions_rad=hold['applied_target_positions_rad'],velocity_rad_s=np.zeros(7),retained_target=False,sim_time_s=start/240)
    holds=[];attempts=[]
    backend=SimpleNamespace(_model=model,_data=data,_mujoco=mj,_config=SimpleNamespace(physics_dt_s=1/240,control_dt_s=.02),_joint_names=[f'joint{i}' for i in range(1,8)],total_physics_steps=start,estop_engaged=False,get_tcp_pose=lambda:pose(xyz),get_sim_time=lambda:start/240,get_joint_command_state=lambda:sent,sensor_capture_on_demand=nullcontext,hold_current_joints=lambda:holds.append(True))
    def sample(prior):
        attempts.append(backend.total_physics_steps)
        return MotionTarget(pose(ref.point(0,True)),prior.orientation_wxyz)
    try:
        MuJoCoVisualServoController(backend).move_tcp(initial,10.,session=VisualServoSession(sample),max_joint_velocity_rad_s=.5,max_joint_acceleration_rad_s2=.5/.3)
    except ValueError as e:reason=str(e)
    else:raise AssertionError('unexpected admission')
    assert reason=='visual servo target jump' and attempts==[start] and holds==[True]
    try:
        native=CartesianMotionReference(backend,tuple(xyz),tuple(low),np.asarray(_DOWNWARD),control_steps=5,timeout_s=10,max_velocity=.5,max_acceleration=.5/.3)
    except ValueError as e:native_status=str(e)
    else:native_status='constructed offline only'
    # Independent tight geometric IK continuation. This is not the native servo command.
    scratch=mj.MjData(model);jp=np.zeros((3,model.nv));jr=jp.copy()
    lower=model.jnt_range[:7,0]+.001;upper=model.jnt_range[:7,1]-.001
    def fk(q0):
        scratch.qpos[:7]=q0;mj.mj_fwdPosition(model,scratch);return scratch.site_xpos[site].copy()
    qk=q.copy();path=[]
    for t in range(0,int(np.ceil(ref.length/.015*240))+11):
        target=ref.point(t)
        for _ in range(50):
            pos=fk(qk);err=np.r_[target-pos,.12*_rotation_error(np.asarray(_DOWNWARD),scratch.site_xmat[site])]
            if np.linalg.norm(err)<1e-9:break
            mj.mj_jacSite(model,scratch,jp,jr,site);J=np.vstack([jp[:,:7],.12*jr[:,:7]])
            qk=np.clip(qk+J.T@np.linalg.solve(J@J.T+1e-10*np.eye(6),err),lower,upper)
        else:raise AssertionError('geometric IK unreachable')
        path.append(qk.copy())
    path=np.array(path);near=next(i for i in range(0,len(path),8) if np.linalg.norm(ref.point(i)-low)<=.015)
    states=[];velocities=[]
    for t in range(near,near+9):
        v=(path[t+1]-path[t])*240;pos=fk(path[t]);speed=(fk(path[t]+v/240)-pos)*240
        states.append(np.r_[path[t],v,f,[0.,0.],pos-c,speed]);velocities.append(speed)
    u=np.array(velocities);speed=np.linalg.norm(u,axis=1)
    qt=path[::5];v5=np.diff(qt,axis=0)*48
    ideal_duration=ref.length/.015
    first_delta=np.linalg.norm(ref.point(0,True)-low)
    return dict(lane=lane,start=start,first_jump_mm=1000*first_delta,initial_correction_limit_mm=50,first_jump_limit_mm=10,minimum_possible_two_endpoint_radius_mm=first_delta*500,first_to_final_mm=1000*first_delta,native_entry_reason=reason,sample_calls=len(attempts),cleanup_holds=len(holds),emitted_joint_targets=0,entry_peak_measured_joint_speed=float(max(abs(dq))),original_cartesian_constructor=native_status,duration_s=ideal_duration,terminal_three_samples_ideal_timeout_ok=ideal_duration+3/30<10,near_grid=near,near_time_s=near/240,near_x9_speed_mm_s=(1000*speed).tolist(),ideal_nine_pass=bool(((speed>.0025)&(speed<=.020)&(u[:,2]<0)&(u@u[0]>=np.cos(np.radians(18))*speed*speed[0])).all()),geometry_entry_joint_discontinuity_rad=float(max(abs(path[0]-q))),geometry_peak_5tick_joint_rate=float(abs(v5).max()),geometry_peak_5tick_joint_accel=float(abs(np.diff(v5,axis=0)*48).max()),geometry_peak_start_rate_change=float(abs(v5[0]-sent.velocity_rad_s).max()*48),physical_response=None),np.array(states)
cases=[run(k) for k in ['fit-a','fit-b']]
a,b=[v for _,v in cases]
print(json.dumps(dict(jobs=[j for j,_ in cases],hypothetical_geometric_cross_same_tick=[gate.locate(x,y[None]) for x,y in zip(a,b,strict=True)],max_24_component_ratio=float((abs(a-b)/gate.TOLERANCE).max()),actual_cross=None),indent=2))
