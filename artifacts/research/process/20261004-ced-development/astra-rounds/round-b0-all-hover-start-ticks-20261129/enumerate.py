"""Use each exact passive start state once, with the original MOVE_ABOVE controller."""
import copy
import ctypes
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import mujoco
import numpy as np
from cloud_edge_robot_arm.contracts import Pose
from cloud_edge_robot_arm.simulation.mujoco.skill_robot import MuJoCoSkillRobot

here=Path(__file__).resolve().parent
plan=json.loads((here/"plan.json").read_bytes())
pins=plan["input_sha256"]
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def path(suffix):
    return next(Path(p) for p in pins if p.endswith(suffix))
for p,h in pins.items():
    assert sha(Path(p))==h,p
sys.path.insert(0,str(path("/support_window.py").resolve().parent))
import support_window as src
out=Path(plan["private_output"])
out.mkdir(exist_ok=False)
lib=out/"stage_check.so"
subprocess.run(["cc","-O2","-shared","-fPIC","-I",str(Path(mujoco.__file__).parent/"include"),str(here/"stage_check.c"),"-lm","-o",str(lib)],check=True)
audit=ctypes.CDLL(str(lib.resolve()))
ptr=ctypes.c_void_p
audit.start.argtypes=[ptr,ptr,ctypes.c_int,ctypes.c_int,ctypes.c_int]
audit.minimum.restype=ctypes.c_double
audit.observe.argtypes=[ptr,ptr]
audit.observe.restype=None
reg=src.read(path("/registration.json"))
scene=src.SceneSpec.model_validate(reg["scene"]); cfg=src.simulator(scene.seed)
xml,scenario=src.compile_pilot_scene(scene,cfg)
assert xml==path("/compiled.xml").read_text() and src.scenario_json(scenario)==reg["scenario"]
passive={r["step"]:r for r in map(json.loads,path("/capture/physical.jsonl").read_bytes().splitlines())}
frozen=list(map(json.loads,path("/stages.jsonl").read_bytes().splitlines()))
assert [r["step"] for r in frozen]==list(range(121,2521))
reference=np.array([[s[0],*s[1],*s[2]] for r in frozen for s in r["stages"]],dtype="float64")
target=src.read(path("/endpoint.public.json"))["params"]
backend=src.MuJoCoPhysicsBackend()
sig=mujoco.mjtState.mjSTATE_INTEGRATION
def endpoint(b):
    obs=b.current_physics_observation()
    current=src.sample_state(obs,b); old=passive[obs.physics_step]
    for k in ("object_center_m","object_rotation_row_major","object_velocity","contacts","sim_time_s"):
        assert np.array_equal(current[k],old[k]),(obs.physics_step,k)
    return current
delay=None
try:
    backend.initialize(cfg,model_xml=xml)
    m=backend._model
    assert (m.nq,m.nv,m.opt.integrator)==(16,15,mujoco.mjtIntegrator.mjINT_RK4)
    joint=m.joint("object_free")
    assert joint.qposadr[0]==joint.dofadr[0]==9 and mujoco.get_mjcb_control() is None
    ids=[m.geom(k).id for k in ("object_geom","table","target_region_geom")]
    with patch.object(src.MuJoCoPhysicsBackend,"_update_sensor_frame",lambda self:None):
        backend.reset(scenario)
        backend.step(120)
        with (out/"branches.jsonl").open("x",buffering=1) as log:
            for delay in range(1201):
                if delay: backend.step(1)
                start=120+delay
                current=endpoint(backend)
                assert backend.total_physics_steps==start and not backend.command_records and not backend._pending_joint_targets
                assert current["robot_qpos"]==passive[start]["robot_qpos"] and current["ctrl"]==passive[start]["ctrl"]
                b=copy.copy(backend); b._data=copy.copy(backend._data)
                b._target_positions=backend._target_positions.copy()
                b._pending_joint_targets=[]; b._command_records=[]
                packed=np.empty(mujoco.mj_stateSize(m,sig))
                mujoco.mj_getState(m,b._data,packed,sig)
                start_sha=hashlib.sha256(packed.tobytes()).hexdigest()
                audit.start(b._data._address,reference[delay*4:].ctypes.data,*ids)
                mujoco.set_mjcb_control(audit.observe)
                try:
                    skill=MuJoCoSkillRobot(b).move_above("object",resolved_target=Pose.model_validate(target["target_pose"]),
                        tcp_velocity=target["tcp_velocity"],acceleration=target["acceleration"],timeout_ms=5000)
                    used=b.total_physics_steps-start
                    assert skill.success and 0<used<=1200,(delay,skill.error)
                    assert not audit.error(),(delay,audit.count(),audit.error())
                    b.step(1200-used)
                    assert not audit.error() and audit.count()==4800,(delay,audit.count(),audit.error())
                finally:
                    mujoco.set_mjcb_control(None)
                endpoint(b)
                log.write(json.dumps(dict(delay=delay,start_sha256=start_sha,skill_steps=used,position_error_m=skill.details["position_error_m"],
                    min_gap_m=audit.minimum(),checked_stages=audit.count(),end_step=b.total_physics_steps))+"\n")
    src.write(out/"receipt.json",dict(branches_sha256=sha(out/"branches.jsonl"),library_sha256=sha(lib),driver_sha256=sha(Path(__file__)),c_source_sha256=sha(here/"stage_check.c"),cases=1201))
except BaseException as exc:
    src.write(out/"failure.json",dict(delay=delay,error=repr(exc)))
    raise
finally:
    backend.shutdown()
