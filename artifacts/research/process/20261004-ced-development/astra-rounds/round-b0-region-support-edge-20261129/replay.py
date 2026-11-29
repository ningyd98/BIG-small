"""Read original optical bytes through the repaired tracker under acquisition time."""
import hashlib
import json
from pathlib import Path
from datetime import datetime
from unittest.mock import patch

from cloud_edge_robot_arm.research.freeze_evidence import _registered_observation
from cloud_edge_robot_arm.vision.tracking import OpenCVTargetTracker

here = Path(__file__).resolve().parent
plan = json.loads((here/'plan.json').read_bytes())
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

receipt_file = next(Path(f) for f in plan['inputs'] if f.endswith('capture/receipt.json'))
seed_file = receipt_file.parent.parent/'rgb-seeds.json'
for f in (receipt_file,seed_file):
    assert sha(f)==plan['inputs'][str(f)]
seeds = json.loads(seed_file.read_bytes())
ground = dict(original_pixel_target=seeds['target']['pixel'],
              original_pixel_destination=seeds['destination']['pixel'],
              top_grasp_support_height_m=0.0, depth_error_bound_m=0.0001)
receipt = json.loads(receipt_file.read_bytes())
rows = []
sequence_tracker = None
class CaptureClock(datetime):
    @classmethod
    def now(cls, tz=None):
        return obs.captured_at

for item in receipt['frames']:
    folder = receipt_file.parent/item['folder']
    for name in ('observation.json','rgb.png','valid_mask.u8','depth.f32'):
        assert sha(folder/name)==receipt['files_sha256'][f"{item['folder']}/{name}"]
    obs = _registered_observation(folder)
    assert obs.frame_id==item['frame_id'] and obs.checksum_sha256==item['checksum_sha256']
    assert obs.valid_mask_bytes()==(folder/'valid_mask.u8').read_bytes()
    assert obs.calibration_version=='cd829a8ce0d7de5d' and obs.sim_time_s==item['sim_time_s']
    t = OpenCVTargetTracker._inspect_frozen_geometry(obs,ground,{})
    with patch('cloud_edge_robot_arm.vision.tracking.datetime', CaptureClock):
        if sequence_tracker is None:
            sequence_tracker = OpenCVTargetTracker(obs, ground)
        facts = sequence_tracker.facts(obs)
    rows.append(dict(offline_facts={key:fact['value'] for key,fact in facts.items()},step=item['step'],frame_id=obs.frame_id,
                     object_top=t.initial['top_pixels'],region_top=t.destination['top_pixels'],
                     region_outer=t.destination['visible_pixels'],
                     region_interval_m=t.destination['top_plane_height_interval_m']))
print(json.dumps({'tracker_sha256':sha(Path('src/cloud_edge_robot_arm/vision/tracking.py')),'rows':rows},indent=2))
