"""Private temporary evidence, recording leaf only; never open an actual job or renderer."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace as NS
import pytest
from cloud_edge_robot_arm.simulation.mujoco.training_slot_meter import TrainingSlotMeter, metered

def begin(root, mismatched=None):
    job=NS(reproducibility_hash='a'*64,manifest_id='b'*64,run_id='r',job_id='job',
           max_attempts=1,lease_id='lease')
    protocol=dict(case='fit-a',fixed={'run_id':'r'},allocation_sha256='a'*64,
                  runtime_build_sha256='c'*64,training_resource_limits=dict(reset=1,physics=2,capture=3,render=4),
                  training_resource_ledger_directory=str(root))
    if mismatched:setattr(job,*mismatched)
    return TrainingSlotMeter.for_job(protocol,NS(protocol_sha256='b'*64,allocation_sha256='a'*64),
                                     {'registered_training_slot':'fit-a','registered_training_derivation':'d'*64},
                                     job,NS(worker_id='worker'),('job','r','worker','lease',1,'clock'),
                                     root/'builds'/('e'*64)/'runtime-source'/'asset',lambda: None)

def reader(root):
    return [json.loads(line) for line in (root/('a'*64+'.jsonl')).read_text().splitlines()]

def child(root,mode):
    try:m=begin(root)
    except FileExistsError:os._exit(43)
    class Recorder:
        _training_slot_meter=m
        @metered('physics')
        def call(self):
            if mode=='failure':raise OSError('recording leaf failed')
            with (root/'calls').open('a') as f:f.write('one\n')
    if mode=='after_debit':
        m.take('physics')
        os._exit(51)
    if mode=='failure':
        try:Recorder().call()
        except OSError:os._exit(52)
    if mode=='fork':
        pid=os.fork()
        if pid==0:
            try:Recorder().call()
            except RuntimeError:os._exit(53)
            os._exit(1)
        assert os.waitstatus_to_exitcode(os.waitpid(pid,0)[1])==53
    Recorder().call();m.stop('fixture done')
    try:Recorder().call()
    except RuntimeError:os._exit(0)
    os._exit(1)

def process(root,mode):
    return subprocess.run([sys.executable,'-B',__file__,str(root),mode],check=False).returncode

@pytest.mark.parametrize('mode,code,events',[('after_debit',51,['start','debit']),('failure',52,['start','debit','stop'])])
def test_exit_and_restart(tmp_path,mode,code,events):
    assert process(tmp_path,mode)==code and process(tmp_path,'ordinary')==43
    rows=reader(tmp_path);assert [x['event'] for x in rows]==events and rows[1]['used']==1
    assert not (tmp_path/'calls').exists()

def test_concurrent_claim_and_inherited_writer(tmp_path):
    with ThreadPoolExecutor(4) as pool:
        codes=list(pool.map(lambda _:process(tmp_path,'fork'),range(4)))
    assert sorted(codes)==[0,43,43,43]
    assert (tmp_path/'calls').read_text()=='one\n'
    assert [x['seq'] for x in reader(tmp_path)]==[0,1,2]

@pytest.mark.parametrize('mismatch',[('lease_id','wrong'),('manifest_id','wrong'),('run_id','wrong'),('job_id','wrong'),('max_attempts',2)])
def test_wrong_identity_no_claim(tmp_path,mismatch):
    with pytest.raises(ValueError):begin(tmp_path,mismatch)
    assert not list(tmp_path.iterdir())

def test_partial_record_never_reopens(tmp_path):
    assert process(tmp_path,'after_debit')==51
    f=tmp_path/('a'*64+'.jsonl')
    with f.open('ab') as stream:stream.write(b'{"seq":')
    assert process(tmp_path,'ordinary')==43 and f.read_bytes().endswith(b'{"seq":')

def test_unconfirmed_fsync_blocks_primitive_and_preserves_stop(tmp_path,monkeypatch):
    m=begin(tmp_path);calls=[]
    def broken(fd):raise OSError('fixture flush')
    monkeypatch.setattr(os,'fsync',broken)
    class Recorder:
        _training_slot_meter=m
        @metered('physics')
        def run(self):calls.append(True)
    with pytest.raises(OSError):Recorder().run()
    assert not calls and m.stop_reason=='training debit not confirmed' and m.receipt()['journal_error']
    with pytest.raises(RuntimeError):Recorder().run()

if __name__=='__main__':child(Path(sys.argv[1]),sys.argv[2])

def test_two_owner_instances_never_reissue_used_allocation(tmp_path):
    first=begin(tmp_path)
    with pytest.raises(FileExistsError):begin(tmp_path)
    first.take('capture');first.stop('first refusal');first.stop('later cleanup')
    rows=reader(tmp_path)
    assert [r['event'] for r in rows]==['start','debit','stop']
    assert rows[0]['identity']['lease']=='lease'
    assert rows[-1]['reason']=='first refusal' and rows[-1]['used']['capture']==1
    with pytest.raises(FileExistsError):begin(tmp_path)
