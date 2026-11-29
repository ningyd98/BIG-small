"""Replay the first refusal and challenge the recovered background with a solid prism."""
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import mujoco
import numpy as np
from scripts.graduation.g1_complete_cv_calibrate import axial,digest
from scripts.graduation.g1_complete_cv_clearance import LocalClearance
from scripts.graduation.g1_visibility_trials import device
from scripts.graduation.g1_visibility_vision import measure_frame
from cloud_edge_robot_arm.simulation.config import DepthSource
from cloud_edge_robot_arm.simulation.mujoco.camera import MuJoCoRGBDCamera
from cloud_edge_robot_arm.simulation.mujoco.skill_robot import _DOWNWARD
from cloud_edge_robot_arm.vision.observations import RGBDObservation,observation_from_sensor_frame

here=Path(__file__).resolve().parent
read=lambda p:json.loads(p.read_bytes())
plan=read(here/'plan.json')
out=Path(plan['out'])
new=out/'calibration'
old=Path(plan['calibration'])
case=Path(plan['case'])
raw=case/'instance'
alloc=read(case/'allocation.json')
geom=alloc['geometry']
asset=Path(geom['asset_path'])
assert digest(asset)==alloc['asset_sha256']
receipt=read(raw/'receipt.json')
assert digest(raw/'acquisition-seal.json')==receipt['capture_sha256']
acq=read(raw/'acquisition-seal.json')
assert digest(raw/'pixel-index.json')==acq['index_sha256']
lc=read(raw/'local-clearance-seal.json')
assert digest(raw/'local-clearance.json')==lc['local_clearance_sha256'] and lc['acquisition_seal_sha256']==receipt['capture_sha256']
rows=read(raw/'local-clearance.json')['rows']
index={f['frame_id']:f for f in read(raw/'pixel-index.json')['frames']}
results={}
def gate(key,cal,frame,robot,skill,target,phase):
    checker=LocalClearance(geom,asset,cal,isolated_scene=True,calibration_sha256=digest(cal/'manifest.json'),depth_source=DepthSource.COLOR_BUFFER)
    try:
        results[key]=checker.check(frame,measure_frame(frame,geom),robot,skill,target,_DOWNWARD,phase=phase)
    finally:
        checker.close()
with device(Path('experiments/results/g1-visibility-pose-repair-20261124')):
    for role in ('positive','foreign'):
        f=RGBDObservation.model_validate_json((new/f'{role}-0.rgbd.json').read_bytes())
        gate(role,new,f,read(new/f'{role}.robot.json'),'MOVE_ABOVE',[.45,0,.16],'PRE')
    for row in rows[-2:]:
        item=index[row['frame_id']]
        path=raw/item['file']
        assert digest(path)==item['file_sha256']
        f=RGBDObservation.model_validate_json(path.read_bytes())
        for name,cal in [('before',old),('after',new)]:
            gate(f'{name}-{row["physics_step"]}',cal,f,row['robot'],row['skill'],row['target_xyz'],row['phase'])
    root=ET.parse(asset).getroot()
    # A 20 mm wide opaque post on the table. Its top centre projects to the refused pixel.
    fx,fy,cx,cy=geom['camera']['intrinsics']
    x=.35+(146-cx)*1.35/fx
    y=-(72-cy)*1.35/fy
    body=ET.SubElement(root.find('worldbody'),'body',name='static_challenge')
    ET.SubElement(body,'geom',name='test_post',type='box',pos=f'{x} {y} .025',size='.01 .01 .025',rgba='.4 .4 .4 1')
    model=mujoco.MjModel.from_xml_string(ET.tostring(root,encoding='unicode'))
    data=mujoco.MjData(model)
    robot=read(new/'positive.robot.json')
    data.qpos[:7]=robot['joint_positions_rad']
    data.qpos[7:9]=robot['finger_positions_m']
    mujoco.mj_forward(model,data)
    cam=MuJoCoRGBDCamera(mujoco,model,width=320,height=240,depth_source=DepthSource.COLOR_BUFFER)
    try:
        sensor=cam.capture(data,rng=np.random.default_rng(85137001),noise_std_m=.001,scene_id='G1_REGION_CONTROL',episode_id='post')
    finally:
        cam.close()
    f=observation_from_sensor_frame(sensor,source='mujoco_camera',png_compress_level=1)
    (out/'post.json').write_text(f.model_dump_json())
    robot.update(frame_id=f.frame_id,checksum_sha256=f.checksum_sha256,sim_time_s=f.sim_time_s)
    gate('post',new,f,robot,'MOVE_ABOVE',[.45,0,.16],'PRE')
result=dict(outcomes=results,post_depth_m=float(axial(f)[72,146]),post_sha256=digest(out/'post.json'),
            manifest_sha256=digest(new/'manifest.json'),map_changes=read(out/'map-changes.json'),witness=read(out/'witness.json'))
(out/'result.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
print([(k,v['status'],v['reason']) for k,v in results.items()])
