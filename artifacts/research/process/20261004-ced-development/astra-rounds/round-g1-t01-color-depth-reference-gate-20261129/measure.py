"""Run registered static controls and evaluate the renderer of a carried payload."""
import hashlib
import json
from pathlib import Path

import numpy as np
from scripts.graduation.g1_complete_cv_carried_surface import CarriedSurface
from scripts.graduation.g1_complete_cv_clearance import LocalClearance, RobotDepthReference
from scripts.graduation.g1_visibility_trials import device
from scripts.graduation.g1_visibility_vision import measure_frame
from cloud_edge_robot_arm.simulation.config import DepthSource
from cloud_edge_robot_arm.simulation.mujoco.skill_robot import _DOWNWARD
from cloud_edge_robot_arm.vision.observations import RGBDObservation

def read(path):
    return json.loads(path.read_bytes())

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

here=Path(__file__).resolve().parent
plan=read(here/'plan.json')
for path,digest in plan['inputs'].items():
    if path.startswith(('experiments/','artifacts/')):
        assert sha(Path(path))==digest
cal=Path(plan['calibration'])
manifest=read(cal/'manifest.json')
allocation=read(Path(plan['allocation']))
geometry=allocation['geometry'].copy()
old_camera=geometry['camera']
geometry['camera']=manifest['primary_camera']
assert {k:v for k,v in old_camera.items() if k!='calibration_version'}=={
    k:v for k,v in geometry['camera'].items() if k!='calibration_version'}
assert old_camera['calibration_version']!=geometry['camera']['calibration_version']
asset=Path(geometry['asset_path'])
assert sha(asset)==allocation['asset_sha256']==manifest['asset_sha256']
args=dict(calibration_sha256=sha(cal/'manifest.json'),isolated_scene=True)
out=Path(plan['out'])
out.mkdir()
try:
    LocalClearance(geometry,asset,cal,**args)
except ValueError as exc:
    mixed=str(exc)
else:
    raise AssertionError('dedicated consumer accepted candidate calibration')
assert mixed=='incorrect asset or camera registration'
records={}
with device(Path('experiments/results/g1-visibility-pose-repair-20261124')):
    for role in ('positive','foreign'):
        row,=[r for r in manifest['frames'] if r['role']==role]
        path=cal/row['file']
        assert sha(path)==row['sha256']
        frame=RGBDObservation.model_validate_json(path.read_bytes())
        robot=read(cal/f'{role}.robot.json')
        checker=LocalClearance(geometry,asset,cal,depth_source=DepthSource.COLOR_BUFFER,**args)
        marker=measure_frame(frame,geometry)
        def check(f):
            return checker.check(f,marker,robot,'MOVE_ABOVE',[.45,0,.16],_DOWNWARD,phase='PRE')
        try:
            records[role]=check(frame)
            if role=='positive':
                records['repeat']=check(frame)
                fields=frame.model_dump()
                fields.update(checksum_sha256='',calibration_version=old_camera['calibration_version'])
                records['wrong_source_frame']=check(RGBDObservation.model_validate(fields))
        finally:
            checker.close()
    poses=read(Path('experiments/results/g1-t01-full-lift-visible-returns-20261129/poses.json'))
    pose,=[p for p in poses if p['step']==1784]
    arm=pose['robot']
    joint=arm['camera_joint_positions_rad']
    finger=arm['camera_finger_positions_m']
    carried=CarriedSurface(asset,depth_source=DepthSource.COLOR_BUFFER)
    reference=RobotDepthReference(asset,320,240,depth_source=DepthSource.COLOR_BUFFER)
    try:
        rgb,depth=carried.project(pose['physical']['object_geom_position_m'],
            np.array(pose['physical']['object_geom_rotation_row_major']).reshape(3,3),joint,finger)
        arm_depth=reference.project(joint,finger)
        with np.load('experiments/results/g1-t01-color-depth-controls-20261129/absent.npz') as z:
            match=dict(rgb_equal=int(np.all(rgb==z['rgb'],axis=2).sum()),depth_equal=int((depth==z['color']).sum()),
                depth_max_abs_diff_m=float(np.max(np.abs(depth-z['color']))),center_m=float(depth[120,187]),
                archived_center_m=float(z['color'][120,187]),robot_only_center_m=float(arm_depth[120,187]))
        np.savez_compressed(out/'references.npz',rgb=rgb,depth=depth,robot_only=arm_depth)
    finally:
        carried.close()
        reference.close()
result=dict(mixed_source=mixed,controls=records,reference=match,reference_sha256=sha(out/'references.npz'),
    calibration_sha256=args['calibration_sha256'],implementation={k:sha(Path(k)) for k in plan['inputs'] if k.startswith(('scripts/','src/'))})
(out/'result.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
