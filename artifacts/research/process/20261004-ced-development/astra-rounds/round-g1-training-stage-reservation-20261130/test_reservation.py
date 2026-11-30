import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pytest
from bench import begin,Recorder
from cloud_edge_robot_arm.simulation.mujoco.training_slot_journal import read_slot_evidence

def journal(root):return root/('a'*64+'.jsonl')

def child(root):
    try:m=begin(root,'stage_reserve_v2')
    except FileExistsError:os._exit(43)
    m.enter_stage('settle');r=Recorder(m);r.step();m.take('capture');os._exit(51)

def test_parallel_crash_and_no_reopen(tmp_path):
    def go(_):return subprocess.run([sys.executable,'-B',__file__,str(tmp_path)]).returncode
    with ThreadPoolExecutor(4) as pool:assert sorted(pool.map(go,range(4)))==[43,43,43,51]
    receipt=read_slot_evidence(journal(tmp_path))
    assert receipt['reserved']['settle']['physics']==120 and not receipt['terminal']
    assert receipt['retained_requests']['capture']==1 and receipt['retained_returns']['capture']==0
    assert receipt['retained_returns']['physics']==1
    assert go(None)==43

@pytest.mark.parametrize('mode',['stage_reserve_v2','per_operation_v1'])
def test_nested_returns_and_failure(mode,tmp_path):
    m=begin(tmp_path,mode);m.enter_stage('settle');r=Recorder(m);r.capture()
    m.take('physics');m.stop('fixture pre-primitive failure')
    d=read_slot_evidence(journal(tmp_path))
    assert d['terminal'] and d['retained_requests']['physics']==1
    if mode=='stage_reserve_v2':
        assert d['retained_returns']==dict(reset=0,capture=1,physics=0,render=2)
        assert d['reserved']['settle']['render']==720
    else:assert d['retained_returns'] is None

def test_reserve_fsync_failure_never_calls_leaf(tmp_path,monkeypatch):
    m=begin(tmp_path,'stage_reserve_v2');m.enter_stage('settle')
    def fail(fd):raise OSError('fixture device flush failed')
    monkeypatch.setattr(os,'fsync',fail)
    with pytest.raises(OSError):Recorder(m).step()
    assert m.receipt()['used']['physics']==0 and not m.receipt()['reserved']
    assert read_slot_evidence(journal(tmp_path))['retained_requests']['physics']==0
    with pytest.raises(FileExistsError):begin(tmp_path,'stage_reserve_v2')

def test_partial_detail_after_reserve(tmp_path,monkeypatch):
    m=begin(tmp_path,'stage_reserve_v2');m.enter_stage('settle');r=Recorder(m);r.step()
    original=os.write
    monkeypatch.setattr(os,'write',lambda fd,b:original(fd,b[:4]))
    with pytest.raises(OSError):r.step()
    d=read_slot_evidence(journal(tmp_path))
    assert d['partial_tail'] and not d['terminal'] and d['retained_requests']['physics']==1
    assert d['reserved']['settle']['physics']==120

def test_no_borrow_or_refund(tmp_path):
    m=begin(tmp_path,'stage_reserve_v2');m.enter_stage('settle');r=Recorder(m)
    for _ in range(120):r.step()
    with pytest.raises(RuntimeError,match='exhausted'):r.step()
    d=read_slot_evidence(journal(tmp_path));assert d['terminal'] and list(d['reserved'])==['settle']
    assert d['retained_returns']['physics']==120

if __name__=='__main__':child(Path(sys.argv[1]))
