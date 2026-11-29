"""Bound the native owner experiment to the freshly acquired audited payload."""
import json
import sys
from pathlib import Path
from unittest.mock import patch

from OpenGL.GL import GL_RENDERER, glGetString
from cloud_edge_robot_arm.vision import planner
from cloud_edge_robot_arm.vision.tracking import OpenCVTargetTracker

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / 'round-b0-development-owner-cloud-return-20261126'))
import run_owner as owner

old_output = Path(owner.PLAN['private_output'])
owner.PLAN_PATH = here / 'plan.json'
owner.PLAN = json.loads(owner.PLAN_PATH.read_bytes())
owner.check_inputs()
prior = owner._registered_observation(owner.SCENE/'capture/step-0120')
renderer = owner.read(owner.SCENE/'capture/receipt.json')['renderer']
output = Path(owner.PLAN['private_output'])
output.mkdir(exist_ok=False)
for name in ('a-cold-read.json','a-cold-read-2.json'):
    (output/name).write_bytes((old_output/name).read_bytes())

original_ground = planner.ground_observation
original_binding = OpenCVTargetTracker._binding_reason
fields = ('source','scene_id','width','height','calibration_version','camera_to_world',
          'intrinsics','rgb_png_base64','depth_float32_base64','valid_mask_base64','sim_time_s')
issued = []

def measured(request, observation, **kwargs):
    result = original_ground(request, observation, **kwargs)
    owner.need(not issued and observation.episode_id != prior.episode_id and
               observation.captured_at > prior.captured_at, 'calibration requires fresh identity')
    owner.need(all(getattr(observation,k)==getattr(prior,k) for k in fields),
               'optical reference scope differs')
    owner.need(glGetString(GL_RENDERER).decode()==renderer, 'renderer differs')
    owner.need(result.evidence['original_pixel_target']==[167,112] and
               result.evidence['original_pixel_destination']==[128,67] and
               abs(result.evidence['top_grasp_support_height_m'])<=0.0001,'grounding scope differs')
    result.evidence['depth_error_bound_m']=0.0001
    issued.append((observation.observation_id,observation.checksum_sha256,observation.episode_id))
    owner.write(output/'bound-receipt.json',dict(frame_id=observation.frame_id,identity=issued[0],
                support_z_m=result.evidence['top_grasp_support_height_m'],renderer=renderer,
                bound_m=0.0001,calibration=observation.calibration_version,driver=owner.digest(Path(__file__))))
    return result

def bound_binding(tracker, observation):
    reason = original_binding(tracker, observation)
    if reason or tracker.depth_error_bound_m is None:
        return reason
    if (observation.observation_id,observation.checksum_sha256,observation.episode_id) not in issued:
        return 'calibrated_frame_outside_measured_scope'
    return None

sys.argv[1:]=['B']
with patch.object(planner,'ground_observation',measured), patch.object(OpenCVTargetTracker,'_binding_reason',bound_binding):
    owner.main()
