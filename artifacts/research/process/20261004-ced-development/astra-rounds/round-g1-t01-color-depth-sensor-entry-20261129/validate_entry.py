"""Verify the public capture entry, sensor noise and calibrated frame bytes."""
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import mujoco
import numpy as np
from scripts.graduation.g1_complete_cv_calibrate import axial, collect
from scripts.graduation.g1_visibility_trials import device

from cloud_edge_robot_arm.simulation.config import DepthSource
from cloud_edge_robot_arm.simulation.mujoco import camera
from cloud_edge_robot_arm.vision.observations import observation_from_sensor_frame

here=Path(__file__).resolve().parent
read=lambda path: json.loads(path.read_bytes())
sha=lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
plan=read(here/'plan.json')
prev=Path(plan['previous'])
for file,digest in plan['inputs'].items():
    if file.startswith('artifacts/'):
        assert sha(Path(file))==digest
assert Path(camera.__file__).resolve()==Path('src/cloud_edge_robot_arm/simulation/mujoco/camera.py').resolve()
source=read(prev/'plan.json')
control=read(prev/'result.public.json')
raw=Path(source['out'])
assert sha(raw/'seal.json')==control['seal_sha256']
registry=read(raw/'seal.json')
v=Path(source['visible'])
vp=read(v/'plan.json')
pose_file=Path(vp['output'])/'poses.json'
assert sha(pose_file)==read(v/'result.public.json')['cpu']['poses.json']
pose,=[p for p in read(pose_file) if p['step']==1784]
asset=Path('assets/robots/franka_panda/scene_g1_development_dual_id7_minusx130_id8_plusx130_end_wings_v1.xml')
assert sha(asset)==vp['inputs'][str(asset)]
out=Path(plan['out'])
out.mkdir()
lock=Path('experiments/results/g1-visibility-pose-repair-20261124')
results=[]
with device(lock):
    for label,mode in [('absent',DepthSource.DEDICATED),('absent',DepthSource.COLOR_BUFFER),('thin',DepthSource.COLOR_BUFFER)]:
        xml=ET.parse(asset).getroot()
        if label=='thin':
            x,y,_=control['top_xyz_m']
            body=ET.SubElement(xml.find('worldbody'),'body',name='probe_support')
            ET.SubElement(body,'geom',name='probe',type='box',size='.00025 .00025 .025',
                          pos=f'{x} {y} 0.025',rgba='0.4 0.4 0.4 1')
        model=mujoco.MjModel.from_xml_string(ET.tostring(xml,encoding='unicode'))
        data=mujoco.MjData(model)
        arm=pose['robot']
        data.qpos[:9]=arm['camera_joint_positions_rad']+arm['camera_finger_positions_m']
        data.qpos[9:12]=pose['physical']['object_geom_position_m']
        mujoco.mju_mat2Quat(data.qpos[12:16],np.array(pose['physical']['object_geom_rotation_row_major']).ravel())
        data.time=pose['time_s']
        mujoco.mj_forward(model,data)
        cam=camera.MuJoCoRGBDCamera(mujoco,model,width=320,height=240,depth_source=mode)
        try:
            sensor=cam.capture(data,rng=np.random.default_rng(85137001),noise_std_m=.001,
                               scene_id='sensor-entry',episode_id=label)
        finally:
            cam.close()
        file=raw/f'{label}.npz'
        assert sha(file)==registry[file.name]
        with np.load(file) as z:
            expected=z['color' if mode==DepthSource.COLOR_BUFFER else 'direct'].copy()
            assert sensor.rgb==z['rgb'].tobytes()
        valid=np.isfinite(expected)&(expected>0)&(expected<10)
        expected[valid]+=np.random.default_rng(85137001).normal(0,.001,size=int(valid.sum()))
        expected[~valid]=0
        frame=observation_from_sensor_frame(sensor,source='mujoco_camera',png_compress_level=1)
        assert np.array_equal(expected,axial(frame)) and sensor.valid_mask==valid.astype(np.uint8).tobytes()
        assert sensor.sim_time_s==pose['time_s'] and frame.calibration_version==sensor.calibration_version
        file=out/f'{label}-{mode}.json'
        file.write_text(frame.model_dump_json())
        results.append(dict(label=label,mode=mode,file=file.name,sha256=sha(file),calibration=sensor.calibration_version,
                            valid=int(valid.sum()),pixel_m=float(expected[146,138])))
assert results[0]['calibration']!=results[1]['calibration']==results[2]['calibration']
(out/'entry.json').write_text(json.dumps(results,indent=2)+'\n')
manifest=collect(asset,out/'calibration',lock,depth_source=DepthSource.COLOR_BUFFER)
print(manifest)
