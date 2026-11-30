"""A queued software-only decoy must stay untouched when only the manifest differs."""
import tempfile
from pathlib import Path
from cloud_edge_robot_arm.simulation_runtime.models import RuntimeJobStatus as S
from cloud_edge_robot_arm.simulation_runtime.sqlite_repository import SQLiteSimulationJobRepository
from cloud_edge_robot_arm.simulation_runtime.worker import SimulationWorker
with tempfile.TemporaryDirectory() as tmp:
    db=SQLiteSimulationJobRepository(Path(tmp)/'only-test.db')
    j=db.create_job(run_id='software-test:decoy',batch_id='software-test',backend='MOCK',
        scenario_id='software-test',control_mode='software-test',seed=1,manifest_id='protocol-A',
        reproducibility_hash='allocation-A',draft={},timeout_seconds=30,max_attempts=1,
        artifact_root=tmp,source_commit='test',source_tree_hash='test')
    assert db.update_status_cas(j.job_id,expected=S.CREATED,next_status=S.QUEUED,reason_code='test',
                                worker_id='',lease_id='')
    worker=SimulationWorker(worker_id='test',backend='MOCK',repository=db,artifact_root=Path(tmp))
    assert worker.acquire_pre_attempt_lease(job_id=j.job_id,run_id=j.run_id,reproducibility_hash='allocation-A',
                                           manifest_id='foreign') is None
    assert db.get_job(j.job_id).status==S.QUEUED and not db.list_leases(j.run_id)
    print('QUEUED, 0 leases, 0 attempts')
