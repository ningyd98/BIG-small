"""Check the registered retreat target in the actual Q encoder pose, without integration."""
import hashlib
import json
import sys
from pathlib import Path
from time import perf_counter_ns

import mujoco
import numpy as np

here=Path(__file__).resolve().parent
pins=json.loads((here/'ik-plan.json').read_bytes())['input_sha256']
for f,h in pins.items():
    assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h,f
get=lambda suffix: next(Path(f) for f in pins if f.endswith(suffix))
data=json.loads(get('/observable.json').read_bytes())
asset=Path(data['isolation']['asset_path'])
source=asset.parents[3]/'src'
sys.path.insert(0,str(source))
from cloud_edge_robot_arm.simulation.mujoco import motion_controller as mc
from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend
from cloud_edge_robot_arm.simulation.mujoco.skill_robot import _DOWNWARD

assert Path(mc.__file__).resolve()==get('/motion_controller.py').resolve()
role=sys.argv[1]
assert role in ('DWELL-30','AUDIT')
slot=next(s for s in data['slots'] if s['role']==role)
packet=slot['robot']
gate=json.loads(get('/cold-primary.json').read_bytes())['audits'][role]['gate']
assert gate['status']=='CLEAR' and (gate['skill'],gate['phase'])==('RETREAT','PRE')
assert packet['frame_id']==gate['frame_id'] and packet['checksum_sha256']==gate['checksum_sha256']
assert packet['physics_step']==5565 and packet['last_accepted_gripper_open']
model=mujoco.MjModel.from_xml_path(str(asset))
actual=mujoco.MjData(model)
actual.qpos[:9]=packet['joint_positions_rad']+packet['finger_positions_m']
mujoco.mj_fwdPosition(model,actual)
q0=actual.qpos.copy()
site=model.site('tcp').id
tcp=np.array(packet['tcp_position_m'])
fk_difference=float(np.linalg.norm(actual.site_xpos[site]-tcp))
target=np.array(gate['commanded_target_xyz_m'])
assert np.allclose(target,[tcp[0],tcp[1],max(.16,tcp[2]+.1)],atol=1e-12,rtol=0)
backend=MuJoCoPhysicsBackend()
backend._model,backend._data,backend._mujoco=model,actual,mujoco
ik=mc.MuJoCoMotionController(backend)
started=perf_counter_ns()
solved=ik._inverse_kinematics(target,np.array(_DOWNWARD),site)
elapsed=(perf_counter_ns()-started)/1e6
assert np.array_equal(q0,actual.qpos) and actual.time==0 and backend.total_physics_steps==0
result=None
if solved is not None:
    actual.qpos[:7]=solved
    mujoco.mj_fwdPosition(model,actual)
    error,angle=ik._pose_error(target,np.array(_DOWNWARD),site)
    result=dict(qpos=solved.tolist(),position_error_m=error,angle_error_deg=angle)
print(json.dumps(dict(role=role,frame_id=gate['frame_id'],encoder_fk_start_delta_m=fk_difference,
    target_m=target.tolist(),ik_ms=elapsed,result=result,integrations=0,dispatches=0),indent=2))
