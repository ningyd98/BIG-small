"""Cold-read the native frame bytes and reproduce every candidate background map."""
import json
from pathlib import Path

import numpy as np
from scripts.graduation.g1_complete_cv_calibrate import BAND, axial, checked_background, digest, plane_map
from scripts.graduation.g1_complete_cv_geometry import Model
from cloud_edge_robot_arm.simulation.config import SimulatorConfig
from cloud_edge_robot_arm.vision.observations import RGBDObservation

here=Path(__file__).resolve().parent
read=lambda path: json.loads(path.read_bytes())
plan=read(here/'plan.json')
out=Path(plan['out'])
cal=out/'calibration'
manifest=read(cal/'manifest.json')
asset=Path('assets/robots/franka_panda/scene_g1_development_dual_id7_minusx130_id8_plusx130_end_wings_v1.xml')
assert digest(asset)==manifest['asset_sha256']
assert 'depth_source' not in SimulatorConfig().model_dump()
assert SimulatorConfig(depth_source='color_buffer').model_dump(mode='json')['depth_source']=='color_buffer'
assert manifest['schema']=='g1.controlled-workspace.color-calibration.v1'
frames={}
for item in manifest['frames']:
    path=cal/item['file']
    assert digest(path)==item['sha256']
    frame=RGBDObservation.model_validate_json(path.read_bytes())
    assert frame.checksum_sha256==item['checksum'] and frame.frame_id==item['frame_id']
    frames.setdefault(item['role'],[]).append(frame)
for name,reg in manifest['maps'].items():
    group=frames[name]
    assert len(group)==5 and all(frame.calibration_version==reg['camera']['calibration_version'] for frame in group)
    expected,counts=checked_background([axial(frame) for frame in group],
        plane_map(group[0],Model(asset),name.startswith('panel')),BAND)
    file=cal/reg['depth_file']
    assert digest(file)==reg['depth_sha256'] and counts==reg['counts'] and np.array_equal(expected,np.load(file))
assert len(frames['positive'])==len(frames['foreign'])==1
entries=read(out/'entry.json')
for row in entries:
    path=out/row['file']
    assert digest(path)==row['sha256']
    frame=RGBDObservation.model_validate_json(path.read_bytes())
    assert row['calibration']==frame.calibration_version and float(axial(frame)[146,138])==row['pixel_m']
assert entries[1]['calibration']==manifest['primary_camera']['calibration_version']
print(json.dumps(dict(entries=entries,manifest_sha256=digest(cal/'manifest.json'),schema=manifest['schema'],
    source=manifest['depth_source'],roles={k:len(v) for k,v in frames.items()},maps=manifest['maps'],
    implemented_sha256={name:digest(Path(name)) for name in plan['inputs'] if not name.startswith('artifacts/')}),indent=2))
