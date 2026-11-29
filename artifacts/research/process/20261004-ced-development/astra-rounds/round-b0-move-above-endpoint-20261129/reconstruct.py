"""Reconstruct the unissued native target, then evaluate its static physical reference."""
import hashlib
import json
from pathlib import Path

import mujoco
import numpy as np

from cloud_edge_robot_arm.contracts import RobotState
from cloud_edge_robot_arm.edge.evidence.conditions import OnlineEvidenceSnapshot
from cloud_edge_robot_arm.repositories.event_autonomy.visual_owner import original_from_payload
from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend
from cloud_edge_robot_arm.simulation.mujoco.motion_controller import MuJoCoMotionController
from cloud_edge_robot_arm.simulation.mujoco.skill_robot import _DOWNWARD
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from cloud_edge_robot_arm.vision.owner_registration import (
    DeterministicGroundingPolicy, GroundingFrameInputs, _resolved_parameters,
)
from cloud_edge_robot_arm.vision.top_grasp import resolve_top_grasp, _TCP_ABOVE_ESTIMATED_CENTER_M
from cloud_edge_robot_arm.vision.tracking import OpenCVTargetTracker

here = Path(__file__).resolve().parent
pins = json.loads((here/'plan.json').read_bytes())['input_sha256']
def get(suffix):
    paths = [Path(f) for f in pins if f.endswith(suffix)]
    assert len(paths)==1
    return paths[0]
for f,h in pins.items():
    assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h,f
d=json.loads(get('/runtime-boundary.json').read_bytes())
i=d['routes'][0]['source_record']['input']
orig=original_from_payload(i['original'])
obs=RGBDObservation.model_validate(i['online']['observation'])
robot=RobotState.model_validate(i['online']['robot_state'])
online=OnlineEvidenceSnapshot(**(i['online'] | dict(observation=obs,robot_state=robot)))
bound=json.loads(get('/bound-receipt.json').read_bytes())
assert [obs.observation_id,obs.checksum_sha256,orig.identity.episode_id]==bound['identity']
req=orig.requirements[i['step_id']]
step=req.original_step
assert step.skill.value=='MOVE_ABOVE' and i['grounding_receipt'] is None
seeds=json.loads(get('/rgb-seeds.json').read_bytes())
acq=resolve_top_grasp(obs,tuple(seeds['target']['pixel']),bound['support_z_m'])
t=OpenCVTargetTracker._inspect_frozen_geometry(obs, acq | dict(
    original_pixel_target=seeds['target']['pixel'],original_pixel_destination=seeds['destination']['pixel'],
    depth_error_bound_m=bound['bound_m']), {})
target=t.initial['center']
assert target==online.visual_facts['target_visible']['measured_values']['center']
region,why=t._geometry(obs,t.destination_color,target=False,occlusion_geometry=t.initial)
assert region is not None,why
offset=acq['resolved_top_grasp_tcp']['z']-t.initial['center'][2]
inputs=GroundingFrameInputs(obs.observation_id,obs.checksum_sha256,orig.identity.episode_id,
    obs.calibration_version,dict(zip('xyz',[*target[:2],target[2]+offset],strict=True)),
    dict(zip('xyz',region['center'],strict=True)),bound['support_z_m'],orig.source_hashes)
policy=DeterministicGroundingPolicy('rgbd-top-grasp-v1','worker-rgbd-top-grasp-v1',orig.source_hashes,
    min(.15,orig.contract.safety_constraints.max_tcp_velocity),.5,.10,
    max(.16,orig.contract.safety_constraints.minimum_safe_height))
params=_resolved_parameters(step,orig,online,inputs,policy)
goal=np.array([params['target_pose'][k] for k in 'xyz'])

# Open the earlier same-scene physical reference only after fixing the predicted target.
cap=get('/capture/receipt.json').parent
ref_meta=json.loads((cap/'step-0120/observation.json').read_bytes())
receipt=json.loads((cap/'receipt.json').read_bytes())
for f,h in receipt['files_sha256'].items():
    assert hashlib.sha256((cap/f).read_bytes()).hexdigest()==h
assert obs.scene_id==ref_meta['scene_id'] and obs.sim_time_s==ref_meta['sim_time_s']
assert obs.evidence()['rgb_sha256']==ref_meta['rgb_sha256'] and obs.evidence()['depth_sha256']==ref_meta['depth_sha256']
assert obs.valid_mask_bytes()==(cap/'step-0120/valid_mask.u8').read_bytes()
pose=json.loads((cap/'physical.jsonl').open().readline())
assert pose['step']==120 and pose['sim_time_s']==obs.sim_time_s
assert np.allclose(pose['tcp_position_m'],[getattr(robot.tcp_pose,k) for k in 'xyz'],rtol=0,atol=1.e-12)
axis=np.array(pose['object_rotation_row_major']).reshape(3,3)[:,2]
assert np.linalg.norm(axis-[0,0,1])<1.e-10 and ['table','object_geom'] in pose['contacts']
reference=np.array(pose['object_center_m'])+axis*_TCP_ABOVE_ESTIMATED_CENTER_M
reference[2]=max(policy.minimum_height_m,reference[2]+policy.clearance_m)
error=np.linalg.norm(goal-reference)
model=mujoco.MjModel.from_xml_path(str(get('/compiled.xml')))
data=mujoco.MjData(model)
data.qpos[:9]=pose['robot_qpos']
mujoco.mj_fwdPosition(model,data)
site=model.site('tcp').id
assert np.allclose(data.site_xpos[site],pose['tcp_position_m'],rtol=0,atol=1.e-12)
backend=MuJoCoPhysicsBackend()
backend._model,backend._data,backend._mujoco=model,data,mujoco
controller=MuJoCoMotionController(backend)
q0=data.qpos.copy()
q=controller._inverse_kinematics(goal,np.array(_DOWNWARD),site)
assert np.array_equal(data.qpos,q0) and data.time==0 and backend.total_physics_steps==0
ik=None
if q is not None:
    data.qpos[:7]=q
    mujoco.mj_fwdPosition(model,data)
    p_err,angle=controller._pose_error(goal,np.array(_DOWNWARD),site)
    delta=float(np.max(np.abs(q-q0[:7])))
    ik=dict(goal_qpos=q.tolist(),position_error_m=p_err,orientation_error_deg=angle,
            max_joint_delta_rad=delta,delta_over_command_speed_s=delta/(policy.tcp_velocity/.3))
print(json.dumps(dict(frame_id=obs.frame_id,grounding_input_digest=inputs.digest(),
    policy_digest=policy.digest(),params=params,static_reference_m=reference.tolist(),
    static_target_error_m=error,limits=dict(allowed_error_m=req.allowed_error_m,
    expected_duration_s=req.expected_duration_s,ordinary_ttl_s=req.ordinary_ttl_s,
    diagnostic_speed_budget_m_s=(req.allowed_error_m-error)/(req.expected_duration_s+req.ordinary_ttl_s)),
    ik=ik,production_publications=0,integrations=0),indent=2,allow_nan=False))
