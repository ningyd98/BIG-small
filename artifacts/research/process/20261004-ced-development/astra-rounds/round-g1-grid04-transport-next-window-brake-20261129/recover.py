"""Replay original commands, then observe the native braked motion with cameras denied."""
from collections import defaultdict
from contextlib import ExitStack
from dataclasses import asdict
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np
from scripts.graduation.g1_complete_cv_clearance import camera_encoder_pose

here=Path(__file__).resolve().parent
p=json.loads((here/"plan.json").read_bytes())
for f,h in p["inputs"].items():
    assert sha256(Path(f).read_bytes()).hexdigest()==h,f
spec=importlib.util.spec_from_file_location("original",p["driver"])
d=importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)
rt=Path(p["runtime"]).resolve()
assert Path(d.backend.__file__).resolve().is_relative_to(rt)
for f,h in d.read(rt/"runtime-build.json")["runtime_files_sha256"].items():
    assert d.sha(rt/f)==h
raw=Path(p["raw"])
seal=d.read(raw/"seal.json")
def bound(name):
    f=raw/"g1-lift-grid-04"/name
    assert d.sha(f)==seal[str(f.relative_to(raw))]
    return d.read(f)
reset=bound("native-resets.json")[-1]
params=reset["parameters"]["requested"]
commands=bound("native-commands.json")
index=bound("rgbd-index.json")
assert index["episode_id"]==reset["episode_id"] and len(commands)==362
anchors=defaultdict(list)
for r,l in zip(index["rows"],bound("offline-physics.json")["frame_labels"],strict=True):
    e=r["robot"]
    assert e["frame_id"]==l["frame_id"] and e["checksum_sha256"]==l["checksum_sha256"]
    anchors[e["physics_step"]].append((e,l))
out=Path(p["output"])
out.mkdir(exist_ok=False)
d.save(out/"attempt.json",dict(plan_sha256=d.sha(here/"plan.json"),driver_sha256=d.sha(Path(__file__))))
def deny(*args,**kwargs):
    raise AssertionError("camera access during brake replay")
from cloud_edge_robot_arm.simulation.mujoco.clearance_control import CartesianMotionReference
from cloud_edge_robot_arm.simulation.mujoco.skill_robot import _DOWNWARD
from cloud_edge_robot_arm.simulation.mujoco.visual_servo import JointCommand
motion=d.read(Path(p["motion_file"]))
def branch(delay):
    stop=2368+delay
    native = d.backend.MuJoCoPhysicsBackend()
    centers, rotations = [], []
    try:
        with ExitStack() as stack:
            for owner,name,func in ((d.backend,"MuJoCoRGBDCamera",deny),(d.mujoco,"Renderer",deny),
                                    (type(native),"_update_sensor_frame",lambda self:None)):
                stack.enter_context(patch.object(owner,name,func))
            native.initialize(d.SimulatorConfig(model_path=p["asset"],physics_dt_s=1/240,seed=params["seed"],
                              domain_randomization=False,render_rgb=True,render_depth=True,camera_width=320,camera_height=240))
            native.reset(d.PhysicalScenarioConfig(**(params | {k:d.Pose(**params[k]) for k in ("object_pose","target_region_pose")})))
            original=reset["result"]["physics_state"]
            state=json.loads(json.dumps(asdict(native.current_physics_observation())))
            assert all(state[k]==v for k,v in original.items() if k!="episode_id")
            checked = 0
            generated=[]
            for t in range(stop+1):
                for e,l in anchors[t]:
                    while native.next_command_sequence <= e["native_last_command_seq"]:
                        d.replay_command(native, commands[native.next_command_sequence-1])
                    d.check_anchor(native,e,l)
                    assert all(e[k]==v for k,v in camera_encoder_pose(native._model,native._data).items())
                    checked += 1
                if t == 2200:
                    assert native.next_command_sequence==326 and np.max(abs(native._data.qvel[:7]))<.02
                    delta=native._target_positions.copy()-native._data.qpos[:7]
                    assert np.max(abs(delta))<.10
                    vlim=motion["tcp_velocity_m_s"]/.3
                    alim=motion["tcp_acceleration_m_s2"]/.3
                    dt=5*native._config.physics_dt_s
                    pose=native.get_tcp_pose()
                    ref=CartesianMotionReference(native,(pose.x,pose.y,pose.z),(.2,.25,.16),np.array(_DOWNWARD),control_steps=5,timeout_s=motion["motion_timeout_ms"]/1000,max_velocity=vlim,max_acceleration=alim,initialize_load_from_feedback=True)
                    command=np.array(native.get_joint_command_state().positions_rad)
                    velocity=np.zeros(7)
                if t>=2368 and t<stop:
                    centers.append(native._data.geom_xpos.copy())
                    rotations.append(native._data.geom_xmat.reshape(-1,3,3).copy())
                if t == stop:
                    break
                if t>=2200 and (t-2200)%5==0:
                    goal=ref.joint_target(t-2200,5)
                    if t>2200:
                        desired=np.clip((goal-command)/dt,-vlim,vlim)
                        velocity+=np.clip(desired-velocity,-alim*dt,alim*dt)
                        command+=velocity*dt
                    if t<2368:
                        assert np.array_equal(command,commands[native.next_command_sequence-1]["target_positions_rad"]),t
                    else:
                        native.apply_joint_targets(JointCommand(positions=command.tolist(),max_velocity=vlim))
                    generated.append(dict(step=t,target=command.tolist()))
                while t<2368 and commands[native.next_command_sequence-1]["physics_step"] == t:
                    d.replay_command(native, commands[native.next_command_sequence-1])
                native.step()
                if t>=2200: ref.observe_step()
            feedback, = [row for row in index["rows"] if row["skill"]=="MOVE_TO_REGION" and row["phase"]=="FEEDBACK" and row["robot"]["physics_step"]==2368]
            seq = feedback["robot"]["native_last_command_seq"]
            assert seq==359 and checked==113 and native.next_command_sequence==seq+1+len(generated)-34
            data=native._data
            model=native._model
            gains=model.actuator_gainprm[:7,0].copy()
            def sample():
                return np.array([data.qpos[:7],data.qvel[:7],native._target_positions,data.ctrl[:7],
                                 data.qfrc_bias[:7],data.qfrc_actuator[:7]])
            before=sample()
            controls=native._apply_control
            def compensated():
                controls()
                if native._estop_engaged:
                    data.ctrl[:7]=np.clip(data.ctrl[:7]+delta,model.actuator_ctrlrange[:7,0],model.actuator_ctrlrange[:7,1])
            stack.enter_context(patch.object(native,"_apply_control",compensated))
            native.hold_current_joints()
            native.emergency_stop()
            actual=native.command_records
            assert len(actual)==seq+3+len(generated)-34<=364
            for a,b in zip(actual[:seq],commands[:seq],strict=True):
                assert {k:v for k,v in a.items() if k!="episode_id"}=={k:v for k,v in b.items() if k!="episode_id"}
            assert [x["type"] for x in actual[-3:]]==["hold_current_joints","hold_current_joints","emergency_stop"]
            obj=native._model.geom("object_geom").id
            samples=[]
            finger=data.ctrl[7:9].copy()
            for off in range(241):
                if off:
                    native.step()
                state=native.current_physics_observation()
                assert state.physics_step==stop+off and state.estop_engaged
                assert np.array_equal(data.ctrl[7:9],finger) and np.array_equal(native._target_positions,before[0])
                samples.append(sample())
                centers.append(native._data.geom_xpos.copy())
                rotations.append(native._data.geom_xmat.reshape(-1,3,3).copy())
            path=out/f"stop-{stop}.npz"
            np.savez_compressed(path,centers=centers,rotations=rotations,samples=samples,before=before,gains=gains,finger=finger,delta=delta)
            return dict(generated=generated,step=stop,frame=feedback["robot"]["frame_id"],prefix_commands=seq,anchors=checked,poses=d.sha(path))
    finally:
        native.shutdown()


receipts=[]
try:
    for delay in range(9):
        receipts.append(branch(delay))
        d.save(out/f"receipt-{delay}.json",receipts[-1])
    d.save(out/"receipt.json",receipts)
except Exception as exc:
    d.save(out/"failure.json",dict(delay=delay,type=type(exc).__name__,message=str(exc)))
    raise
