"""Run only isolated SQLite job transactions. No backend is constructed."""
import hashlib
import json
import sqlite3
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier

from cloud_edge_robot_arm.simulation_runtime.models import RuntimeJobStatus as Status
from cloud_edge_robot_arm.simulation_runtime.sqlite_repository import SQLiteSimulationJobRepository
from cloud_edge_robot_arm.simulation_runtime.worker import SimulationWorker
from scripts.graduation.g1_training_startup_transaction import prepare_training_target

root = Path.cwd()
folder = root / 'experiments/results/g1-training-unified-runtime-20261130/startup-protocols/train-supervised-fit'
index_bytes = (folder/'index.json').read_bytes()
index = json.loads(index_bytes)
digest = hashlib.sha256(index_bytes).hexdigest()
assert digest == 'f073ff2124d0c0f0b116540d6c099a31b581720e468348f82caeff1555481125'
targets = []
for row in index['cases']:
    parent = prepare_training_target(root, generation=index['runtime_build_sha256'],
        registration=index['registration_sha256'], batch_sha=index['batch_sha256'],
        label='train-supervised-fit',case=row['case'], index_sha=digest, protocol_sha=row['sha256'])
    test_digest = hashlib.sha256(('software-test:'+parent.protocol_sha256).encode()).hexdigest()
    targets.append(replace(parent, run_id='software-test:'+parent.run_id,
        scene_id='software-test:'+parent.scene_id, protocol_sha256=test_digest))

with TemporaryDirectory(prefix='g1-test-only-') as tmp:
    db = Path(tmp)/'test-only.sqlite'
    repo = SQLiteSimulationJobRepository(db)
    def queue(t):
        j=repo.create_job(run_id=t.run_id,batch_id='software-test',backend='MUJOCO',scenario_id=t.scene_id,
            control_mode='software-test',seed=t.seed,manifest_id='software-test',reproducibility_hash=t.protocol_sha256,
            draft={},timeout_seconds=10,max_attempts=1,artifact_root=tmp,source_commit='test',source_tree_hash='test')
        return transition(j,Status.CREATED,Status.QUEUED)

    def transition(j,previous,after):
        v=repo.update_status_cas(j.job_id,expected=previous,next_status=after,reason_code='software_test',
                                 worker_id='',lease_id='')
        assert v is not None
        return v

    a,b=targets
    jb,ja=queue(b),queue(a)
    with sqlite3.connect(db) as c:
        c.execute('UPDATE simulation_jobs SET priority=99 WHERE job_id=?',(jb.job_id,))
    def worker(name,ttl=30):
        return SimulationWorker(worker_id=name,backend='MUJOCO',repository=SQLiteSimulationJobRepository(db),
            artifact_root=Path(tmp),lease_ttl_seconds=ttl)
    try: a.worker_target(jb)
    except ValueError: pass
    else: raise AssertionError('cross-slot accepted')

    gate=Barrier(2)
    def race(i):
        w=worker('test-'+str(i))
        gate.wait()
        return w.acquire_pre_attempt_lease(**a.worker_target(ja))
    with ThreadPoolExecutor(2) as pool:
        leases=list(pool.map(race,range(2)))
    won,=[x for x in leases if x]
    assert won.job_id==ja.job_id and repo.get_job(jb.job_id).status==Status.QUEUED
    repo.heartbeat_lease(won.lease_id,lease_ttl_seconds=30)
    def close(l):
        repo.close_pre_attempt_lease(l.job_id,worker_id=l.worker_id,lease_id=l.lease_id)
    try:
        try: raise RuntimeError('intentional pre-attempt interruption')
        finally: close(won)
    except RuntimeError as ex: assert str(ex)=='intentional pre-attempt interruption'
    assert repo.get_job(ja.job_id).status==Status.INTERRUPTED
    transition(ja,Status.INTERRUPTED,Status.RECOVERY_PENDING)
    transition(ja,Status.RECOVERY_PENDING,Status.QUEUED)
    lease=worker('test-retry',1).acquire_pre_attempt_lease(**a.worker_target(ja))
    assert lease and lease.lease_id!=won.lease_id
    try: close(won)
    except ValueError: pass
    else: raise AssertionError('old owner closed retry')
    from cloud_edge_robot_arm.vision.worker_owner import read_visual_worker_lease
    try:
        read_visual_worker_lease(repo, job_id=ja.job_id,run_id=a.run_id,worker_id=lease.worker_id,lease_id=lease.lease_id)
    except ValueError as exc: assert "identity/status/lease source invalid" in str(exc)
    else: raise AssertionError("pre-attempt lease accepted for signing")
    time.sleep(1.1)
    try: repo.heartbeat_lease(lease.lease_id,lease_ttl_seconds=30)
    except RuntimeError as exc: assert 'expired' in str(exc)
    else: raise AssertionError('revived expired lease')
    assert repo.expire_leases()==[ja.job_id]
    close(lease)
    # Ordinary selector still takes the other queued job.
    ordinary=repo.acquire_lease(worker_id='test-ordinary',backend='MUJOCO',lease_ttl_seconds=30)
    assert ordinary.job_id==jb.job_id
    close(ordinary)
    transition(jb,Status.INTERRUPTED,Status.RECOVERY_PENDING)
    transition(jb,Status.RECOVERY_PENDING,Status.QUEUED)
    try:
        with b.lease_existing_job(worker('test-adapter'),jb.job_id) as adapter_lease:
            assert repo.get_job(jb.job_id).lease_id == adapter_lease.lease_id
            raise RuntimeError('adapter exception')
    except RuntimeError as exc: assert str(exc)=='adapter exception'
    readback=subprocess.check_output([sys.executable,'-I','-B',str(Path(__file__).with_name('readback.py')),str(db)])
    print(json.dumps(dict(software_only=True,verified_slots=[x['case'] for x in index['cases']],
        concurrent_winners=1,ordinary_selected_other=True,expired_retry=True,readback=json.loads(readback))))
