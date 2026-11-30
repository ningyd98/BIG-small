import hashlib,importlib.util,json
from pathlib import Path
import numpy as np
import mujoco as mj
from scipy.spatial.transform import Rotation
from trajectory import nominal,bounds,DT
here=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
plan=read(here/'plan.json')
for n,h in plan['inputs'].items():assert sha(Path(n))==h
tree=Path(plan['runtime']);m=mj.MjModel.from_xml_path(str(tree/plan['asset']))
site=m.site('tcp').id
dom=Path('scripts/graduation/g1_complete_cv_support_domain.py')
spec=importlib.util.spec_from_file_location('domain',dom);domain=importlib.util.module_from_spec(spec);spec.loader.exec_module(domain)
def run(case):
    base=Path('experiments/results/g1-skill-handoff-20261125/physical-capture-01')/case
    act,=[r for r in read(base/'actions.json') if r['stage']=='APPROACH']
    start=act['start_step'];summary=read(base/'summary.json')
    assert summary['role']=='train' and summary['case']==case
    goal=np.array(summary['aim_m']);assert np.allclose(goal,[act['details']['target_pose'][k] for k in 'xyz'])
    commands=read(base/'commands.json');hold=next(c for c in commands if c['physics_step']==start and c['type']=='hold_current_joints' and c['accepted'])
    last=[r for r in commands if r['accepted'] and r['type']=='joint_target' and r['command_seq']<hold['command_seq']][-2:]
    qfrom=lambda c:np.array(c['applied_target_positions_rad'])
    q0=qfrom(hold);prev=qfrom(last[-1]);prior=qfrom(last[-2]);dold=(last[-1]['physics_step']-last[-2]['physics_step'])/240
    delta=(start-last[-1]['physics_step'])/240
    with np.load(base/'normal.npz') as z:
        assert z['step'][start]==start
        actual=z['q'][start,:7];dq=z['qvel'][start,:7];finger=z['q'][start,7:9];df=z['qvel'][start,7:9];center=z['centers'][start,10]
    tr,nodes,target,duration=nominal(m,q0,goal)
    limits=bounds(tr)
    d=np.diff(nodes,axis=0)/DT
    acc=np.diff(np.vstack([np.zeros(7),d,np.zeros(7)]),axis=0)/DT
    data=mj.MjData(m);jp=np.zeros((3,m.nv));jr=jp.copy()
    def fk(q):
        data.qpos[:7]=q;mj.mj_fwdPosition(m,data);return data.site_xpos[site].copy(),Rotation.from_matrix(data.site_xmat[site].reshape(3,3))
    frames=[];maxp=maxr=0.;start_angle=end_angle=None
    for tick in range(round(duration*240)+1):
        t=tick/240;pos,rot=fk(tr(t));ideal,ori=target(t);err=np.linalg.norm(pos-ideal)
        erra=np.degrees((ori.inv()*rot).magnitude());maxp=max(maxp,err);maxr=max(maxr,erra)
        if tick==0:start_angle=erra
        if tick==round(duration*240):end_angle=erra
        if tick%8==0 and not frames and np.linalg.norm(pos-goal)<=.015:frames.append(tick)
    anchor=frames[0];states=[];exact=[];qs0=[]
    for i in range(anchor,anchor+9):
        t=i/240;q=tr(t);v=tr(t,1);tcp,_=fk(q);mj.mj_jacSite(m,data,jp,jr,site);exact.append(jp[:,:7]@v)
        velocity=240*(fk(q+v/240)[0]-tcp)
        states.append(np.r_[q,v,finger,np.zeros(2),tcp-center,velocity])
        qs0.append(q.tolist())
    def check(vel):
        speed=np.linalg.norm(vel,axis=1);direction=(vel@vel[0])/(speed*speed[0])
        return dict(range_mm_s=(1000*np.array([min(speed),max(speed)])).tolist(),max_angle_deg=float(np.degrees(np.arccos(np.clip(direction,-1,1))).max()),max_vz_mm_s=float(1000*vel[:,2].max()),passed=bool(((speed>.0025)&(speed<=.020)&(vel[:,2]<0)&(direction>=np.cos(np.radians(18)))).all()))
    joint_pass=bool((limits[:,0,0]>=m.jnt_range[:7,0]+.001).all() and (limits[:,0,1]<=m.jnt_range[:7,1]-.001).all() and abs(limits[:,1]).max()<=.5 and abs(limits[:,2]).max()<=.5/.3 and abs(d).max()<=.5 and abs(acc).max()<=.5/.3)
    return dict(case=case,start=start,prev_command_steps=[r['physics_step'] for r in last],hold_step=hold['physics_step'],incoming_active_v=((prev-prior)/dold).tolist(),hold_jump_rad=(q0-prev).tolist(),hold_jump_interval_s=delta,implied_hold_difference_rad_s=((q0-prev)/delta).tolist(),actual_dq_rad_s=dq.tolist(),actual_finger_velocity=df.tolist(),hold_measured_q_error_rad=(q0-actual).tolist(),initial_target_error_rad=(nodes[0]-q0).tolist(),spline_endpoint_velocity=[tr(0,1).tolist(),tr(duration,1).tolist()],duration_s=duration,nominal_timeout_with_settle=duration+.1<=10,limits=limits.tolist(),max_rate=float(abs(limits[:,1]).max()),max_accel=float(abs(limits[:,2]).max()),max_control_grid_rate=float(abs(d).max()),max_control_grid_accel=float(abs(acc).max()),joints_pass=joint_pass,start_orientation_error_deg=start_angle,end_orientation_error_deg=end_angle,end_position_error_mm=float(1000*np.linalg.norm(fk(nodes[-1])[0]-goal)),max_240hz_position_error_mm=1000*maxp,max_240hz_orientation_error_deg=maxr,first_near_tick=anchor,near_time_s=anchor/240,jacobian=check(np.array(exact)),state_rows_equivalent=check(np.array(states)[:,-3:]),new_measured=None),np.array(states)
cases=[run(n) for n in ['fit-a','fit-b']];a,b=[v for _,v in cases]
print(json.dumps(dict(jobs=[r for r,_ in cases],cross_24_max_ratio=float((abs(a-b)/domain.TOLERANCE).max()),matched_18deg_same_tick=sum(domain.locate(x,y[None]) is not None for x,y in zip(a,b,strict=True)),physical_cross=None),indent=2))
