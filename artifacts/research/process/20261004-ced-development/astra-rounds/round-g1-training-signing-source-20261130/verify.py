import hashlib,json,time
from datetime import UTC,datetime,timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from cloud_edge_robot_arm.research.native_collection_grounding import build_collection_contract_v2
from cloud_edge_robot_arm.research.raw_episode_v3 import _camera_hash
from cloud_edge_robot_arm.research.sol_molmo_components import check_component_lease
from cloud_edge_robot_arm.simulation_runtime.models import RuntimeJobStatus as S
from cloud_edge_robot_arm.simulation_runtime.sqlite_repository import SQLiteSimulationJobRepository
from cloud_edge_robot_arm.simulation_runtime.worker import SimulationWorker
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from scripts.graduation.g1_training_task_factory import from_training_startup
from scripts.graduation.g1_training_software_attempt import prepare_software_target,software_attempt
from scripts.graduation.g1_training_signing_source import verify_camera_encoders

root=Path.cwd()
private=root/'experiments/results/g1-training-unified-runtime-20261130'
index=json.loads((private/'startup-protocols/train-supervised-fit/index.json').read_bytes())
results=[]
for row in index['cases']:
    identity=dict(generation=index['runtime_build_sha256'],registration=index['registration_sha256'],
        batch_sha=index['batch_sha256'],label='train-supervised-fit',case=row['case'],protocol_sha=row['sha256'],
        index_sha='f073ff2124d0c0f0b116540d6c099a31b581720e468348f82caeff1555481125')
    issued=from_training_startup(root,**identity)
    cal=issued.handoff.runtime_root/'training/calibration'
    manifest=json.loads((cal/'manifest.json').read_bytes())
    source=next(f for f in manifest['frames'] if f['role']=='table')
    raw=(cal/source['file']).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==source['sha256']
    archive=RGBDObservation.model_validate_json(raw)
    with TemporaryDirectory(prefix='g1-software-signing-') as tmp:
        t=prepare_software_target(root,**identity)
        repo=SQLiteSimulationJobRepository(Path(tmp)/'test.db')
        w=SimulationWorker(worker_id='test-worker',backend='MUJOCO',repository=repo,artifact_root=Path(tmp))
        job=repo.create_job(run_id=t.run_id,batch_id='g1-software-only',backend='MUJOCO',scenario_id=t.scene_id,
            control_mode='TEST_APPROACH_LEASE',seed=t.seed,manifest_id='test',reproducibility_hash=t.protocol_sha256,
            draft={},timeout_seconds=30,max_attempts=1,artifact_root=tmp,source_commit='test',source_tree_hash='test')
        repo.update_status_cas(job.job_id,expected=S.CREATED,next_status=S.QUEUED,reason_code='test',
                               worker_id='',lease_id='')
        with software_attempt(t,w,job.job_id) as (_,active):
            lease=check_component_lease(w,active,time.monotonic(),expected_attempt=1)
            doc=json.loads(issued.handoff.allocation_bytes)
            owner=dict(lease=lease,issued_at=lease.acquired_at,deadline_at=lease.acquired_at+timedelta(minutes=1),
                       task_id='software-test-task',plan_id='software-test-plan',role_sha256='1'*64)
            modified=archive.model_dump(mode='json')
            modified.update(captured_at=datetime.now(UTC),checksum_sha256='',episode_id='unrelated-software-episode')
            synthetic=RGBDObservation.model_validate(modified)
            errors=[]
            for obs,expected in [(archive,'current identity/acquisition/calibration/source time mismatch'),
                                 (synthetic,'complete compiler/policy source inventory required')]:
                try:
                    build_collection_contract_v2(assignment=doc['case'],current_owner=owner,geometry=doc['geometry'],
                        source_hashes={'software-test-only':'0'*64},observation=obs,
                        protocol_settings={'timeout_basis':'physics_steps'})
                except ValueError as exc:
                    assert str(exc)==expected,(str(exc),expected)
                    errors.append(str(exc))
                else: raise AssertionError('unexpected compiler return')
            try: issued.verify_current_signing_source(active)
            except RuntimeError as e: assert str(e)=='exact live collection application required'
            else: raise AssertionError('test job passed as live application')
        results.append(dict(case=row['case'],calibration_frame_sha256=source['sha256'],compiler_refusals=errors,
                            live_factory_refusal='exact live collection application required',signed=False))

# Pure signed-direction encoder and frame association controls on declared synthetic data.
camera=dict(sim_time_s=0.,qpos=[0.]*9,qvel=[0.]*9,ctrl=[0.]*9,act=[])
obs=SimpleNamespace(sim_time_s=0.,episode_id='test',checksum_sha256='a'*64,observation_id='test')
physics=SimpleNamespace(sim_time_s=0.,episode_id='test',joint_positions_rad=[0.]*7,joint_velocities_rad_s=[0.]*7,
                        finger_positions_m=[0.]*2,finger_velocities_m_s=[0.]*2)
frame=dict(camera_state_payload=camera,pass_state_hashes=[_camera_hash(camera)]*2,
           observation_payload=dict(checksum_sha256=obs.checksum_sha256,observation_id='test'))
assert verify_camera_encoders(frame,obs,physics)==_camera_hash(camera)
for field,value in [('finger_positions_m',[0.,.01]),('joint_velocities_rad_s',[.001]*7),('episode_id','foreign')]:
    altered=SimpleNamespace(**{**vars(physics),field:value})
    try: verify_camera_encoders(frame,obs,altered)
    except ValueError: pass
    else: raise AssertionError('foreign encoder or episode accepted')
print(json.dumps(dict(results=results,synthetic_encoder_controls=4,field_exposures=0),sort_keys=True))
