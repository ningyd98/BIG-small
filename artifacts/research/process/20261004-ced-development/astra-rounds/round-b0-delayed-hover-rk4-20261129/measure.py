"""Record actual RK4 evaluation states inside a native delayed hover."""
import fcntl
import json
import sys
from pathlib import Path
from unittest.mock import patch

import mujoco
import numpy as np
from cloud_edge_robot_arm.contracts import Pose
from cloud_edge_robot_arm.simulation.mujoco.skill_robot import MuJoCoSkillRobot

here=Path(__file__).resolve().parent
plan=json.loads((here/"plan.json").read_bytes())
def path(suffix):
    return next(Path(p) for p in plan["input_sha256"] if p.endswith(suffix))
sys.path.insert(0,str(path("/support_window.py").resolve().parent))
import support_window as source

for f,h in plan["input_sha256"].items():
    assert source.sha(Path(f))==h,f
reg=source.read(path("/registration.json"))
scene=source.SceneSpec.model_validate(reg["scene"])
config=source.simulator(scene.seed)
xml,scenario=source.compile_pilot_scene(scene,config)
assert xml==path("/compiled.xml").read_text() and source.scenario_json(scenario)==reg["scenario"]
passive={r["step"]:r for r in map(json.loads,path("/capture/physical.jsonl").read_bytes().splitlines())}
params=source.read(path("/endpoint.public.json"))["params"]
step=source.read(path("/runtime-boundary.json"))["routes"][0]["source_record"]["input"]["execution_contract"]["steps"][0]
assert step["skill"]=="MOVE_ABOVE" and step["timeout_ms"]==5000
out=Path(plan["private_output"])
backend=source.MuJoCoPhysicsBackend()
frames=[]
original_camera=source.MuJoCoRGBDCamera._capture
def capture(cam,data,**kw):
    assert len(frames)<3
    frames.append(backend.total_physics_steps)
    return original_camera(cam,data,**kw)
def verify(p):
    actual=source.sample_state(p,backend)
    expected=passive[p.physics_step]
    for k in ("object_center_m","object_rotation_row_major","object_velocity","contacts","sim_time_s"):
        assert np.array_equal(actual[k],expected[k]),(p.physics_step,k)
    assert not p.estop_engaged and len(p.contact_pairs)>0 and all(set(c)=={"object_geom","table"} for c in p.contact_pairs)
with source.LOCK.open("rb") as lock:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    out.mkdir(exist_ok=False)
    try:
        backend.initialize(config,model_xml=xml)
        backend._sensor_noise_std_m=0.0
        with patch.object(source.MuJoCoRGBDCamera,"_capture",capture):
            backend.reset(scenario)
            backend.step(120)
            model=backend._model
            assert model.opt.integrator==mujoco.mjtIntegrator.mjINT_RK4 and mujoco.get_mjcb_control() is None
            data=backend._data
            obj=model.geom("object_geom").id
            assert np.all(model.geom_pos[obj]==0)
            geom=np.array([i for i in range(model.ngeom) if model.geom(i).name not in ("table","target_region_geom")])
            rest=geom[geom!=obj]
            obj_q=int(model.joint("object_free").qposadr[0])
            obj_v=int(model.joint("object_free").dofadr[0])
            obs=source.observation_from_sensor_frame(backend.get_sensor_frame(),source="mujoco_camera")
            initial=source.read(path("/capture/receipt.json").parent/"step-0120/observation.json")
            assert all(obs.evidence()[k]==initial[k] for k in ("depth_sha256","rgb_sha256"))
            verify(backend.current_physics_observation())
            robot=MuJoCoSkillRobot(backend)
            original_step=mujoco.mj_step
            with (out/"stages.jsonl").open("x") as log:
                def traced_step(m,d):
                    assert d is data and m is model and 120<=backend.total_physics_steps<2520
                    before=d.qpos[obj_q:obj_q+3].copy()
                    stages=[]
                    def callback(m,d):
                        R=d.geom_xmat.reshape(-1,3,3)
                        center=d.geom_xpos+np.einsum("ijk,ik->ij",R,m.geom_aabb[:,:3])
                        half=np.einsum("ijk,ik->ij",abs(R),m.geom_aabb[:,3:])
                        gaps=np.linalg.norm(np.maximum(0,abs(center[rest]-center[obj])-half[rest]-half[obj]),axis=1)
                        assert np.isfinite(gaps).all() and gaps.min()>0
                        stages.append([float(d.time),d.qpos[obj_q:obj_q+3].tolist(),d.qvel[obj_v:obj_v+6].tolist(),float(gaps.min())])
                    mujoco.set_mjcb_control(callback)
                    try:
                        original_step(m,d)
                    finally:
                        mujoco.set_mjcb_control(None)
                    assert len(stages)==4
                    end=d.qpos[obj_q:obj_q+3].copy()
                    log.write(json.dumps(dict(step=backend.total_physics_steps+1,before=before.tolist(),stages=stages,after=end.tolist()))+"\n")
                with patch.object(mujoco,"mj_step",traced_step),backend.sensor_capture_on_demand(),backend.observe_physics_steps(verify):
                    backend.step(1200)
                    result=robot.move_above("object",resolved_target=Pose.model_validate(params["target_pose"]),tcp_velocity=params["tcp_velocity"],acceleration=params["acceleration"],timeout_ms=step["timeout_ms"])
                    returned=backend.total_physics_steps
                    assert result.success and returned<=2520
                    backend.step(2520-returned)
        assert frames==[0,120,2520]
        source.write(out/"receipt.json",dict(frames=frames,return_step=returned,skill=result.model_dump(mode="json"),
                        stage_sha256=source.sha(out/"stages.jsonl"),driver_sha256=source.sha(Path(__file__)),dt=model.opt.timestep))
    except BaseException as exc:
        source.write(out/"failure.json",dict(error=repr(exc),step=backend.total_physics_steps,frames=frames))
        raise
    finally:
        backend.shutdown()
