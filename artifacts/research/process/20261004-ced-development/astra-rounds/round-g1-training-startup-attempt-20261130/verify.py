import json,sqlite3,subprocess,sys,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier

from cloud_edge_robot_arm.research.sol_molmo_components import check_component_lease,ComponentStopped
from cloud_edge_robot_arm.simulation_runtime.models import RuntimeJobStatus as S
from cloud_edge_robot_arm.simulation_runtime.sqlite_repository import SQLiteSimulationJobRepository
from cloud_edge_robot_arm.simulation_runtime.worker import SimulationWorker
from scripts.graduation.g1_training_software_attempt import prepare_software_target,software_attempt

root=Path.cwd()
idx=json.loads((root/'experiments/results/g1-training-unified-runtime-20261130/startup-protocols/train-supervised-fit/index.json').read_bytes())
targets=[prepare_software_target(root,generation=idx['runtime_build_sha256'],registration=idx['registration_sha256'],
    batch_sha=idx['batch_sha256'],label='train-supervised-fit',case=r['case'],protocol_sha=r['sha256'],
    index_sha='f073ff2124d0c0f0b116540d6c099a31b581720e468348f82caeff1555481125') for r in idx['cases']]
with TemporaryDirectory(prefix='g1-attempt-software-only-') as tmp:
    db=Path(tmp)/'test.sqlite'
    repo=SQLiteSimulationJobRepository(db)
    def create(t):
        j=repo.create_job(run_id=t.run_id,batch_id='g1-software-only',backend='MUJOCO',scenario_id=t.scene_id,
            control_mode='TEST_APPROACH_LEASE',seed=t.seed,manifest_id='test-only',reproducibility_hash=t.protocol_sha256,
            draft={},timeout_seconds=30,max_attempts=1,artifact_root=tmp,source_commit='test',source_tree_hash='test')
        return repo.update_status_cas(j.job_id,expected=S.CREATED,next_status=S.QUEUED,
                                     reason_code='test',worker_id='',lease_id='')
    def worker(i):
        return SimulationWorker(worker_id='test-'+str(i),backend='MUJOCO',repository=SQLiteSimulationJobRepository(db),
                                artifact_root=Path(tmp),lease_ttl_seconds=2)
    a,b=targets
    ja,jb=create(a),create(b)
    w=worker(1)
    with sqlite3.connect(db) as c:
        c.execute("""CREATE TRIGGER interrupt_begin BEFORE UPDATE OF status ON simulation_jobs
                     WHEN NEW.status='RUNNING' BEGIN SELECT RAISE(ABORT,'injected software interruption'); END""")
    try:
        with software_attempt(a,w,ja.job_id): raise AssertionError('unreachable')
    except sqlite3.IntegrityError as e: assert 'injected software interruption' in str(e)
    assert not repo.list_attempts(a.run_id) and repo.get_job(ja.job_id).attempt==0
    with sqlite3.connect(db) as c: c.execute('DROP TRIGGER interrupt_begin')
    for old,new in ((S.INTERRUPTED,S.RECOVERY_PENDING),(S.RECOVERY_PENDING,S.QUEUED)):
        assert repo.update_status_cas(ja.job_id,expected=old,next_status=new,reason_code='test recovery',worker_id='',lease_id='')
    l=w.acquire_pre_attempt_lease(**a.worker_target(ja))
    def open_attempt(repository):
        return repository.open_software_attempt(ja.job_id,run_id=a.run_id,protocol_digest=a.protocol_sha256,
                                                  worker_id=w.worker_id,lease_id=l.lease_id)
    # Both are mutations of isolated test data only. Verify refusal before an attempt exists.
    for field, valid in [('control_mode','TEST_APPROACH_LEASE'),('batch_id','g1-software-only')]:
        with sqlite3.connect(db) as c:
            c.execute(f'UPDATE simulation_jobs SET {field}=? WHERE job_id=?',('foreign',ja.job_id))
        try: open_attempt(repo)
        except ValueError as error: assert 'role, scope, identity or state' in str(error)
        else: raise AssertionError('foreign job role/scope accepted')
        assert not repo.list_attempts(a.run_id)
        with sqlite3.connect(db) as c:
            c.execute(f'UPDATE simulation_jobs SET {field}=? WHERE job_id=?',(valid,ja.job_id))
    barrier=Barrier(2)
    def race(i):
        repository=SQLiteSimulationJobRepository(db)
        barrier.wait()
        try: return open_attempt(repository).attempt
        except ValueError as e:
            assert 'role, scope, identity or state' in str(e)
            return 0
    with ThreadPoolExecutor(2) as pool: assert sorted(pool.map(race,[0,1]))==[0,1]
    active=repo.get_job(ja.job_id)
    def check(w,job,n):
        return check_component_lease(w,job,time.monotonic(),expected_attempt=n)
    assert check(w,active,1).lease_id==l.lease_id
    try: check(w,active,2)
    except ComponentStopped: pass
    else: raise AssertionError('wrong attempt accepted')
    time.sleep(2.1)
    try: check(w,active,1)
    except ComponentStopped: pass
    else: raise AssertionError('expired accepted')
    assert repo.expire_leases()==[ja.job_id]
    for _ in range(2): repo.close_software_attempt(ja.job_id,worker_id=w.worker_id,lease_id=l.lease_id)
    try:
        with software_attempt(b,w,jb.job_id) as (att,job):
            assert check(w,job,1).attempt==1
            raise RuntimeError('synthetic downstream interruption')
    except RuntimeError as e: assert str(e)=='synthetic downstream interruption'
    try: check(w,job,1)
    except RuntimeError: pass
    else: raise AssertionError('closed accepted')
    try:
        with software_attempt(b,w,jb.job_id): raise AssertionError('retry consumed twice')
    except ValueError as e: assert 'unavailable' in str(e)
    output=subprocess.check_output([sys.executable,'-I','-B',str(Path(__file__).with_name('readback.py')),str(db)])
    print(output.decode().strip())
