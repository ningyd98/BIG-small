import json,sqlite3
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from scripts.graduation.g1_training_task_factory import from_training_startup
from scripts.graduation.g1_training_startup_transaction import prepare_training_target
from scripts.graduation.g1_training_borrowed_owner import _verify_resources
from scripts.graduation.g1_training_verified_owner import _RegisteredOwner
from cloud_edge_robot_arm.simulation_runtime.sqlite_repository import SQLiteSimulationJobRepository

root=Path.cwd()
private=root/'experiments/results/g1-training-unified-runtime-20261130'
idx=json.loads((private/'startup-protocols/train-supervised-fit/index.json').read_bytes())
def reject(call,reason):
    try: call()
    except (ValueError,RuntimeError) as exc: assert reason in str(exc),str(exc)
    else: raise AssertionError('expected refusal: '+reason)

rows=[]
with TemporaryDirectory(prefix='g1-test-identity-only-') as tmp:
    db=SQLiteSimulationJobRepository(Path(tmp)/'created-only.db')
    previous=None
    for r in idx['cases']:
        args=dict(generation=idx['runtime_build_sha256'],registration=idx['registration_sha256'],
            batch_sha=idx['batch_sha256'],label='train-supervised-fit',case=r['case'],protocol_sha=r['sha256'],
            index_sha='f073ff2124d0c0f0b116540d6c099a31b581720e468348f82caeff1555481125')
        p=from_training_startup(root,**args)
        t=prepare_training_target(root,**args)
        allocation=json.loads(p.handoff.allocation_bytes)
        job=db.create_job(run_id=t.run_id,batch_id='test-only-created',backend='MUJOCO',scenario_id=t.scene_id,
            control_mode='zero-action',seed=t.seed,manifest_id=t.protocol_sha256,reproducibility_hash=t.allocation_sha256,
            draft={},timeout_seconds=30,max_attempts=1,artifact_root=tmp,source_commit='test',source_tree_hash='test')
        assert p.verify_job(job)==t.worker_target(job)
        scene=p.prepare_scene(job)
        fixed=json.loads(p.protocol_bytes)['fixed']
        assert scene.scenario_id==t.scene_id and scene.seed==t.seed and scene.object_mass_kg==fixed['physical_object_mass_kg']
        assert [scene.object_pose.x,scene.object_pose.y,scene.object_pose.z]==fixed['reset_fixture_center_m']
        assert scene.object_yaw_rad==fixed['yaw_rad']
        marker=object()
        port=_RegisteredOwner(p,SimpleNamespace(job=job,current=lambda:marker))
        assert port.current() is marker
        for foreign in [replace(job,manifest_id=t.allocation_sha256),replace(job,reproducibility_hash=t.protocol_sha256),
                        replace(job,scenario_id='alien'),replace(job,seed=-1),replace(job,run_id='another')]:
            reject(lambda:p.verify_job(foreign),'identity differs')
            reject(lambda:_RegisteredOwner(p,SimpleNamespace(job=foreign,current=lambda:marker)).current(),'identity differs')
        if previous: reject(lambda:p.verify_job(previous),'identity differs')
        # Frozen port's actual identity check must advance to the independent live-lease check.
        synthetic=SimpleNamespace(worker=SimpleNamespace(repository=db,worker_id='none'),repository=db,job_id=job.job_id)
        reject(lambda:_verify_resources(synthetic,allocation['case'],t.allocation_sha256,
            SimpleNamespace(job_id='foreign'),job,allocation['geometry']),'foreign lease')
        reject(lambda:from_training_startup(root,**{**args,'generation':'0'*64}),'foreign startup generation')
        reject(lambda:from_training_startup(root,**{**args,'protocol_sha':idx['cases'][1 if r['slot']==1 else 0]['sha256']}),'cross-slot')
        assert not db.list_attempts(job.run_id) and not db.list_leases(job.run_id)
        rows.append(dict(case=r['case'],job_status=job.status.value,protocol=t.protocol_sha256,allocation=t.allocation_sha256,
                         fixed=[t.run_id,t.scene_id,t.seed,t.task_id,t.plan_id],borrowed_original_stop='foreign lease'))
        previous=job
    with sqlite3.connect(db.database_path.as_uri()+'?mode=ro',uri=True) as connection:
        assert connection.execute("SELECT COUNT(*) FROM simulation_jobs WHERE status='CREATED' AND attempt=0").fetchone()==(2,)
print(json.dumps(dict(rows=rows,leases=0,attempts=0,signed=0),sort_keys=True))
