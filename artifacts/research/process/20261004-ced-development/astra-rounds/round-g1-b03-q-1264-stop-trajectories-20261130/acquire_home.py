"""Replay the archived native prefix; fork only the preregistered control/stop schedules."""
from collections import defaultdict
from copy import copy
from dataclasses import asdict
from pathlib import Path
import hashlib
import json
import numpy as np
import mujoco as mj
from scripts.graduation.g1_dual_trials import RegisteredAssemblyBackend
from scripts.graduation.perception_io import ROOT, sha, read, write
from cloud_edge_robot_arm.simulation.models import JointCommand,PhysicalScenarioConfig
from cloud_edge_robot_arm.contracts import Pose
from cloud_edge_robot_arm.simulation.config import SimulatorConfig
from cloud_edge_robot_arm.simulation.mujoco.skill_robot import _DOWNWARD
from cloud_edge_robot_arm.simulation.mujoco.motion_controller import MuJoCoMotionController

HERE=Path(__file__).resolve().parent
REPO=Path.cwd()
PRIOR=REPO/'experiments/results/g1-b03-q-normal-prefix-second-20261130'
OUT=REPO/'experiments/results/g1-b03-q-1264-stop-trajectories-20261130/home-bound'
STATE=mj.mjtState.mjSTATE_INTEGRATION
DT=5/240
GEOMS=('left_finger_geom','right_finger_geom','object_geom','table',*(f'g1_dual_id{i}_{n}' for i in [7,8] for n in ['plate','crossbar','upright']),'hand')
PAIRS=[(i,j) for i in [0,1,10] for j in range(2,10)]

def strip(row):
    return {k:v for k,v in row.items() if k!='episode_id'}

def native_target(b, entry):
    point=np.array([entry['target_xyz'][k] for k in 'xyz'])
    target=MuJoCoMotionController(b)._inverse_kinematics(point,np.asarray(_DOWNWARD),b._model.site('tcp').id)
    if target is None: raise ValueError('archived target has no native IK solution')
    return target

def next_target(pos,vel,goal):
    wanted=np.clip((goal-pos)/DT,-.15/.3,.15/.3)
    vel=vel+np.clip(wanted-vel,-(.5/.3)*DT,(.5/.3)*DT)
    return pos+vel*DT,vel

def run():
    plan=read(HERE/'plan.json')
    for n,token in plan['input_sha256'].items(): assert sha(REPO/n)==token,n
    slot=PRIOR/'batch/b03-q';inst=slot/'instance'
    inputs=read(slot/'allocation.json');case=inputs['case']
    assert ROOT.parent.name==sha(ROOT/'runtime-build.json')==inputs['runtime_build_sha256']
    assert sha(ROOT/case['asset_path'])==inputs['asset_sha256']
    rows=read(inst/'offline-truth.json')['samples'];commands=read(inst/'backend-commands.json')
    events=read(PRIOR/'owner-evidence.json')['events']
    assert [r['physics_step'] for r in events[-2:]]==[1256,1264]
    assert events[-2]['status']=='CLEAR' and events[-1]['status']=='UNKNOWN'
    issued=defaultdict(list)
    for row in commands: issued[row['physics_step']].append(row)
    assert [x['command_seq'] for x in issued[1264]]==[232,233,234]
    assert {x['episode_id'] for x in commands}=={rows[0]['episode_id']}
    OUT.mkdir(exist_ok=False,parents=True)
    write(OUT/'claim.json',{'plan':sha(HERE/'plan.json'),'entry':sha(Path(__file__)),'max_steps':7288,'renderer':False})
    b=RegisteredAssemblyBackend(OUT,case)
    steps=0
    def advance():
        nonlocal steps
        assert steps<7288
        b.step();steps+=1
    def checkpoint():
        assert not b._pending_joint_targets
        return (copy(b._data),b._target_positions.copy(),b._gripper_open,b.total_physics_steps,list(b._command_records),list(b._last_contacts))
    def restore(saved):
        data,targets,opened,n,log,contacts=saved
        b._data=copy(data);b._target_positions=targets.copy();b._gripper_open=opened;b._total_physics_steps=n
        b._estop_engaged=False;b._command_records=log.copy();b._last_contacts=contacts.copy()
    try:
        b.initialize(SimulatorConfig(model_path=str(ROOT/case['asset_path']),seed=case['seed'],physics_dt_s=1/240,
                                     domain_randomization=False,render_rgb=False,render_depth=False))
        x,y,z=case['reset_fixture_center_m']
        b.reset(PhysicalScenarioConfig(scenario_id=case['scene_id'],seed=case['seed'],object_pose=Pose(x=x,y=y,z=z),object_yaw_rad=case['yaw_rad']))
        assert rows[0]['joint_positions_rad']==[-.8,0,0,0,0,0,0]
        j=b._model.joint('joint1')
        b._data.qpos[j.qposadr[0]]=rows[0]['joint_positions_rad'][0]
        b._target_positions[0]=rows[0]['joint_positions_rad'][0]
        mj.mj_forward(b._model,b._data)
        assert read(OUT/'assembly-reset.json')==read(inst/'assembly-reset.json')
        goal0=None;preflight_max=0.
        for n,src in enumerate(rows):
            obs=json.loads(json.dumps(asdict(b.current_physics_observation())))
            assert strip(obs)==strip(src),(n,[k for k in obs if k!='episode_id' and obs[k]!=src[k]])
            if n==1256:
                goal0=native_target(b,events[-2])
                sent=b.get_joint_command_state(); pred=np.array(sent.positions_rad);vel=np.array(sent.velocity_rad_s)
            if n==1264: break
            for c in issued[n]:
                assert c['accepted']
                if c['type']=='joint_target':
                    if n in (1258,1263):
                        pred,vel=next_target(pred,vel,goal0)
                        preflight_max=max(preflight_max,float(np.max(abs(pred-c['target_positions_rad']))))
                    b.apply_joint_targets(JointCommand(positions=c['target_positions_rad']))
                else:
                    assert c['type']=='hold_current_joints'
                    b.hold_current_joints()
                assert strip(b.command_records[-1])==strip(c),(n,c['command_seq'])
            advance()
        assert len(b.command_records)==231 and b.total_physics_steps==1264 and b._camera is None
        initial=checkpoint();goal1=native_target(b,events[-1])
        istate=np.empty(mj.mj_stateSize(b._model,STATE));mj.mj_getState(b._model,b._data,istate,STATE)
        np.savez(OUT/'anchor.npz',integration=istate,control=b._data.ctrl,targets=b._target_positions,
                 active_target=goal0,counterfactual_target=goal1,command_pos=pred,command_velocity=vel)
        write(OUT/'prefix.json',dict(all_original_state_fields_exact_except_episode=True,states=1265,original_commands_exact=231,
              source_episode=rows[0]['episode_id'],cpu_episode=b._episode_id,archived_command_validation_max_rad=preflight_max,
              integration_sha256=hashlib.sha256(istate.tobytes()).hexdigest(),step=1264,source_frame=events[-1]['frame_id']))
        assert preflight_max<1e-11,preflight_max
        ids=[b._model.geom(n).id for n in GEOMS]
        scratch=mj.MjData(b._model)
        write(OUT/'geometry.json',dict(names=GEOMS,pairs=PAIRS,geom_ids=ids,half=b._model.geom_size[ids].tolist(),
              all_names=[b._model.geom(i).name for i in range(b._model.ngeom)]))
        def sample():
            data=b._data
            scratch.qpos[:]=data.qpos; mj.mj_fwdPosition(b._model,scratch)
            near=np.empty((len(PAIRS),6));dist=[]
            for j,(u,v) in enumerate(PAIRS):
                dist.append(mj.mj_geomDistance(b._model,scratch,ids[u],ids[v],2.,near[j]))
            forces=[]
            for k,c in enumerate(data.contact):
                force=np.zeros(6);mj.mj_contactForce(b._model,data,k,force)
                forces.append([int(c.geom1),int(c.geom2),float(c.dist),float(force[0])])
            return dict(step=b.total_physics_steps,q=data.qpos.copy(),dq=data.qvel.copy(),target=b._target_positions.copy(),
                ctrl=data.ctrl.copy(),centers=scratch.geom_xpos[ids].copy(),rotation=scratch.geom_xmat[ids].reshape(-1,3,3).copy(),
                distance=np.array(dist),nearest=near,contacts=forces)
        members={}
        def archive(name,records):
            pairs=[r.pop('contacts') for r in records]
            fields={k:np.asarray([r[k] for r in records]) for k in records[0]}
            fields['contacts']=np.asarray([v for group in pairs for v in group],dtype=float).reshape(-1,4)
            fields['contact_offsets']=np.cumsum([0]+[len(s) for s in pairs])
            path=OUT/(name+'.npz');np.savez_compressed(path,**fields);members[path.name]=sha(path)
        def stop_branch(name):
            b.hold_current_joints();b.emergency_stop()
            assert b.estop_engaged and not b._pending_joint_targets
            if name=='immediate-0': assert [strip(x) for x in b.command_records[-3:]]==[strip(x) for x in commands[-3:]]
            count=len(b.command_records);a=[sample()]
            for tick in range(240):
                advance();a.append(sample())
            assert len(b.command_records)==count
            archive(name,a)
        stop_branch('immediate-0')
        for label,goal in [('retained',None),('accepted-1256',goal0),('proposed-1264',goal1)]:
            restore(initial);continuation=[sample()];anchors=[]
            pos=pred.copy();velocity=vel.copy()
            for delay in range(1,9):
                now=b.total_physics_steps
                if goal is not None and (now-1263)%5==0:
                    pos,velocity=next_target(pos,velocity,goal)
                    b.apply_joint_targets(JointCommand(positions=pos.tolist(),max_velocity=.15/.3))
                advance();continuation.append(sample());anchors.append(checkpoint())
            archive(label+'-prefix',continuation)
            for delay,saved in enumerate(anchors,1):
                restore(saved);stop_branch(f'{label}-{delay}')
        write(OUT/'seal.json',dict(steps=steps,branches=25,continuation_streams=3,exposures=0,
              members=members,other_sha256={n:sha(OUT/n) for n in ['claim.json','geometry.json','prefix.json','anchor.npz','assembly-reset.json','reset-observed.json']}))
    finally:
        write(OUT/'accounting.json',dict(integration_steps=steps,renderer_created=b._camera is not None))
        b.shutdown()

if __name__=='__main__': run()
