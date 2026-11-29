"""Measure native MOVE_ABOVE dynamics on an isolated, locked development backend."""
import fcntl
import hashlib
import json
import sys
from pathlib import Path
from unittest.mock import patch

from separation import enclosures, gaps as enclosure_gaps

import mujoco
import numpy as np
from OpenGL.GL import GL_RENDERER, glGetString
from cloud_edge_robot_arm.contracts import Pose
from cloud_edge_robot_arm.simulation.mujoco.skill_robot import MuJoCoSkillRobot

here=Path(__file__).resolve().parent
plan=json.loads((here/'plan.json').read_bytes())
pins=plan['input_sha256']
def get(suffix):
    return next(Path(f) for f in pins if f.endswith(suffix))
for f,h in pins.items():
    assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h,f
sys.path.insert(0,str(get('/support_window.py').parent))
import support_window as support

xml=get('/compiled.xml').read_text()
reg=support.read(get('/registration.json'))
scene=support.SceneSpec.model_validate(reg['scene'])
config=support.simulator(scene.seed)
compiled,scenario=support.compile_pilot_scene(scene,config)
assert compiled==xml and support.scenario_json(scenario)==reg['scenario']
cap=get('/capture/receipt.json').parent
receipt=support.read(cap/'receipt.json')
for f,h in receipt['files_sha256'].items():
    assert support.sha(cap/f)==h,f
control={r['step']:r for r in map(json.loads,(cap/'physical.jsonl').read_bytes().splitlines())}
endpoint=support.read(get('/endpoint.public.json'))
params=endpoint['params']
d=support.read(get('/runtime-boundary.json'))
step=d['routes'][0]['source_record']['input']['execution_contract']['steps'][0]
assert step['skill']=='MOVE_ABOVE' and endpoint['frame_id']==d['observation']['frame_id']
previous={row['step']:row for row in map(json.loads, Path('cache/research/raw/20261129-b0-move-above-dynamics-01/physical.jsonl').read_bytes().splitlines())}
amendment=support.read(here/'comparison-amendment.json')
assert support.sha(here/'plan.json')==amendment['plan_sha256']
assert support.sha(here/'measure-first.py')==amendment['original_driver_sha256']
assert support.sha(Path(plan['private_output'])/'first-failure.json')==amendment['original_failure_sha256']
out=Path(amendment['private_output'])
native_camera=support.MuJoCoRGBDCamera._capture
backend=support.MuJoCoPhysicsBackend()
frames=[]
def capture(cam,data,**kwargs):
    assert len(frames)<3
    frames.append(backend.total_physics_steps)
    return native_camera(cam,data,**kwargs)

with support.LOCK.open('rb') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    out.mkdir(exist_ok=False)
    backend.initialize(config,model_xml=xml)
    backend._sensor_noise_std_m=0.0
    try:
        with patch.object(support.MuJoCoRGBDCamera,'_capture',capture):
            backend.reset(scenario)
            backend.step(120)
            raw=backend.get_sensor_frame()
            old=cap/'step-0120'
            obs=support.observation_from_sensor_frame(raw,source='mujoco_camera')
            old_obs=support.read(old/'observation.json')
            assert obs.evidence()['depth_sha256']==old_obs['depth_sha256']
            assert obs.evidence()['rgb_sha256']==old_obs['rgb_sha256']
            assert raw.valid_mask==(old/'valid_mask.u8').read_bytes()
            assert raw.calibration_version==old_obs['calibration_version'] and glGetString(GL_RENDERER).decode()==receipt['renderer']
            p0=backend.current_physics_observation()
            ref=control[120]
            for key in ('robot_qpos','ctrl','tcp_position_m','object_center_m','object_rotation_row_major','object_velocity','contacts','sim_time_s'):
                assert np.array_equal(support.sample_state(p0,backend)[key],ref[key]),key
            robot=MuJoCoSkillRobot(backend)
            model=backend._model
            indices=[i for i in range(model.ngeom) if model.geom(i).name not in ('table','object_geom','target_region_geom')]
            with (out/'physical.jsonl').open('x') as journal:
                def record(p):
                    row=support.sample_state(p,backend)
                    gaps=[float(mujoco.mj_geomDistance(model,backend._data,i,model.geom('object_geom').id,2.,None)) for i in indices]
                    row.update(min_robot_gap_m=min(gaps),closest_geom=model.geom(indices[int(np.argmin(gaps))]).name)
                    if p.physics_step <= 737:
                        original=previous[p.physics_step]
                        encoded=json.loads(json.dumps(row,allow_nan=False))
                        different=[key for key,value in encoded.items() if key!='monotonic_ns' and value!=original[key]]
                        assert not different,(p.physics_step,different)
                    obj=enclosures(model,backend._data,model.geom('object_geom').id)
                    bounds=np.array([enclosure_gaps(enclosures(model,backend._data,i),obj) for i in indices])
                    row.update(geom_names=[model.geom(i).name for i in indices],native_gap_m=gaps,
                               box_gap_m=bounds[:,0].tolist(),primitive_gap_m=bounds[:,1].tolist())
                    journal.write(json.dumps(row)+'\n')
                    if (p.physics_step>1320 or p.estop_engaged or robot.get_state().collision_detected
                        or not p.contact_pairs or any(set(pair)!={'object_geom','table'} for pair in p.contact_pairs)
                        or not np.all(np.isfinite(gaps)) or not np.all(np.isfinite(bounds)) or bounds.min()<=0):
                        raise RuntimeError(f'physical boundary at step {p.physics_step}')
                record(p0)
                with backend.sensor_capture_on_demand(),backend.observe_physics_steps(record):
                    result=robot.move_above('object',resolved_target=Pose.model_validate(params['target_pose']),
                        tcp_velocity=params['tcp_velocity'],acceleration=params['acceleration'],timeout_ms=step['timeout_ms'])
                    support.write(out/'skill.json',result.model_dump(mode='json'))
                    returned=backend.total_physics_steps
                    if returned<1320:
                        backend.step(1320-returned)
            assert frames==[0,120,1320]
            support.write(out/'receipt.json',dict(return_step=returned,final_step=backend.total_physics_steps,
                exposures=frames,commands=backend.command_records,trace_sha256=support.sha(out/'physical.jsonl'),
                skill_sha256=support.sha(out/'skill.json'),driver_sha256=support.sha(Path(__file__))))
    except BaseException as err:
        support.write(out/'first-failure.json',dict(error=repr(err),step=backend.total_physics_steps,exposures=frames))
        raise
    finally:
        backend.shutdown()
