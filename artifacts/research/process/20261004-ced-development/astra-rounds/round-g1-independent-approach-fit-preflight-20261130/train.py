"""One fixed supervised native development allocation. Run from the worktree."""
from copy import copy
import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path('experiments/results/g1-independent-approach-fit-20261130/train-91261')
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p, obj):
    with p.open('x') as stream:
        json.dump(obj, stream, allow_nan=False, indent=2)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--collect', required=True, action='store_true')
    parser.parse_args()
    import numpy as np
    from cloud_edge_robot_arm.simulation.models import JointCommand
    from cloud_edge_robot_arm.simulation.mujoco.motion_controller import MuJoCoMotionController
    from scripts.graduation.perception_io import ROOT
    p = json.loads((HERE/'plan.json').read_bytes())
    for name, checksum in json.loads((HERE/'train-inputs.json').read_bytes()).items():
        if digest(Path(name)) != checksum:
            raise ValueError(name)
    if ROOT.resolve() != Path(next(k for k in p['input_sha256'] if k.endswith('/runtime-build.json'))).resolve().parent:
        raise ValueError('runtime generation')
    runtime_files=json.loads((ROOT/'runtime-build.json').read_bytes())['runtime_files_sha256']
    if len(runtime_files)!=620 or any(digest(ROOT/k)!=v for k,v in runtime_files.items()):
        raise ValueError('runtime members')
    old = HERE.parent/'round-g1-skill-handoff-20261125/handoff-physics-native.py'
    spec = importlib.util.spec_from_file_location('supervised_teacher',old)
    teacher = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(teacher)
    OUT.mkdir(parents=True,exist_ok=False)
    write(OUT/'claim.json',dict(plan=digest(HERE/'plan.json'),entry=digest(Path(__file__)),seed=p['seed'],role='train'))
    x,y,z=p['fixture_center_m']; yaw=math.radians(p['yaw_deg'])
    row=dict(object_position_m=[x,y,z],object_geom_rotation_row_major=[math.cos(yaw),-math.sin(yaw),0,math.sin(yaw),math.cos(yaw),0,0,0,1],joint_positions_rad=[-.8,0,0,0,0,0,0],finger_positions_m=[.04,.04])
    b=teacher.io.init(ROOT/teacher.REG['frozen_asset'],row,{'case':{'seed':p['seed']}})
    robot=teacher.MuJoCoSkillRobot(b); sensors=teacher.Sensors(b)
    stage='SETTLE'; aim=[x,y,z+.01]; anchor=None; total=0; branch=False; files={}
    normal=[]; goals={}; cache={}; native_step=b.step
    def snap():
        got,_=sensors.snap(b)
        if got['contacts'][[0,1,3]].any() or not got['command_open']:
            raise RuntimeError('non-table contact or closed gripper')
        return dict(q=got['q'],dq=got['qvel'],center=got['centers'][10],rotation=got['rotation'][10],tcp=got['tcp'],step=b.total_physics_steps,stage=stage)
    def save(name, records):
        path=OUT/(name+'.npz')
        np.savez_compressed(path,**{k:np.asarray([r[k] for r in records]) for k in records[0]})
        files[path.name]=digest(path)
    class WindowComplete(Exception): pass
    def checked_step(steps=1):
        nonlocal total
        for _ in range(steps):
            if total>=7624 or (not branch and b.total_physics_steps>=1600):
                raise RuntimeError('step cap')
            native_step(1); total+=1
            if not branch:
                normal.append(snap())
                if anchor is not None and b.total_physics_steps==anchor+8:
                    raise WindowComplete
    b.step=checked_step
    solve=MuJoCoMotionController._inverse_kinematics
    def audited_ik(controller,*args,**kwargs):
        nonlocal anchor
        n=b.total_physics_steps
        if stage=='APPROACH' and anchor is None and (n-start)%8==0:
            current=normal[-1]
            if 0 < current['tcp'][2]-aim[2] <= .010:
                if n-8 not in goals: raise RuntimeError('previous feedback unavailable')
                anchor=n
                cache['checkpoint']=teacher.io.pack(b)
                cache['records']=list(b._command_records)
                cache['data']=copy(b._data)
                sent=b.get_joint_command_state()
                cache['pos']=np.asarray(sent.positions_rad)
                cache['vel']=np.asarray(sent.velocity_rad_s)
        goal=solve(controller,*args,**kwargs)
        if stage=='APPROACH' and goal is not None: goals[n]=np.array(goal)
        return goal
    MuJoCoMotionController._inverse_kinematics=audited_ik
    try:
        assert b._camera is None and abs(float(b._model.body('object').mass[0])-.10126432)<1e-10
        normal.append(snap()); b.step(120)
        stage='MOVE_ABOVE'
        action,_=teacher.execute(robot,b,stage,aim,'fit-91261')
        if not action.success: raise RuntimeError(action.error_code)
        stage='APPROACH'; start=b.total_physics_steps
        try:
            teacher.execute(robot,b,stage,aim,'fit-91261')
        except WindowComplete:
            pass
        if anchor is None or b.total_physics_steps!=anchor+8: raise RuntimeError('incomplete window')
        schedule={c['physics_step']:c for c in b.command_records if anchor<=c['physics_step']<anchor+8 and c['accepted']}
        if not schedule or any(c['type']!='joint_target' for c in schedule.values()): raise RuntimeError('control handoff')
        branch=True; save('normal',normal)
        write(OUT/'commands.json',b.command_records)
        write(OUT/'anchor.json',dict(step=anchor,start=start,previous_goal=goals[anchor-8].tolist(),current_goal=goals[anchor].tolist(),control_steps=sorted(schedule)))
        def checkpoint():
            return teacher.io.pack(b),list(b._command_records),copy(b._data)
        def restore(cp):
            teacher.io.restore(b,cp[0]);b._command_records=list(cp[1]);b._data=copy(cp[2])
        def brake(label,cp):
            restore(cp); b.hold_current_joints(); b.emergency_stop()
            assert b.estop_engaged and not b._pending_joint_targets
            rows=[snap()]
            for _ in range(240): b.step(); rows.append(snap())
            save(label,rows)
        first=(cache['checkpoint'],cache['records'],cache['data'])
        brake('immediate',first)
        for label,goal in [('retained',None),('previous',goals[anchor-8]),('current',goals[anchor])]:
            restore(first); rows=[snap()]; stops=[]
            pos=cache['pos'].copy(); vel=cache['vel'].copy(); dt=5/240
            for i in range(8):
                cmd=schedule.get(anchor+i)
                if cmd is not None and goal is not None:
                    vel+=np.clip(np.clip((goal-pos)/dt,-.5,.5)-vel,-(.5/.3)*dt,(.5/.3)*dt)
                    pos+=vel*dt
                    if label=='current' and not np.allclose(pos,cmd['target_positions_rad'],rtol=0,atol=1e-11): raise RuntimeError('native command mismatch')
                    b.apply_joint_targets(JointCommand(positions=pos.tolist(),max_velocity=.5))
                b.step(); rows.append(snap()); stops.append(checkpoint())
                if label=='current' and not np.allclose(rows[-1]['q'],normal[anchor+i+1]['q'],rtol=0,atol=1e-11): raise RuntimeError('normal replay mismatch')
            save(label,rows)
            for delay,cp in enumerate(stops,1): brake(f'{label}-{delay}',cp)
        write(OUT/'seal.json',dict(role='train',seed=p['seed'],plan=digest(HERE/'plan.json'),entry=digest(Path(__file__)),anchor=anchor,steps=total,members=files,metadata={n:digest(OUT/n) for n in ['claim.json','commands.json','anchor.json']}))
    except BaseException as error:
        if normal and not (OUT/'normal.npz').exists(): save('partial-normal',normal)
        write(OUT/'failure.json',dict(reason=repr(error),steps=total,stage=stage,anchor=anchor,members=files))
        raise
    finally:
        MuJoCoMotionController._inverse_kinematics=solve
        b.shutdown()
if __name__=='__main__': main()
