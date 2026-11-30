"""Recording-only verification; model FK uses no simulation step."""
import argparse
import gzip
import hashlib
import json
import sys
import time
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'round-g1-training-approach-dispatch-20261130'
sys.path.append(str(OLD))
from verify import Recorder, TrainingTrace, VisualServoSession
from entry_v2 import run_registered_approach
import causal_reference
import mujoco
import numpy as np


class RecordingBackend(Recorder):
    @property
    def next_command_sequence(self):
        return self.command_records[-1]['command_seq']+1


def run(case,mode):
    r=RecordingBackend(case,'ok')
    trace=TrainingTrace()
    event={}
    baseline=np.array((.447,0,.045000000000000005) if case=='fit-a' else (.4435,.005,.047))
    tag= 'recording-only'
    def sample(previous):
        tick=r.tick
        event.update(episode_id=r._episode_id,physics_step=r.total_physics_steps,
                     sim_time_s=r.get_sim_time(),frame_id=f'{tag}-{tick}',
                     checksum_sha256=hashlib.sha256(f'{tag}-{tick}'.encode()).hexdigest())
        delta=np.zeros(3)
        if mode=='stale' and tick==8:
            event['physics_step']-=1
        if mode=='jump' and tick>=8:
            delta[0]=.012
        if mode in ('update','two','late_compute') and tick>=8:
            delta[0]=.001
        if mode=='two' and tick>=40:
            delta[1]=-.001
        if (mode=='late_target' and tick>=2016) or (mode=='limit' and tick>=2000):
            delta[0]=.007
        return replace(previous,position=previous.position.model_copy(update=dict(zip('xyz',baseline+delta))))
    sess=VisualServoSession(sample)
    original=causal_reference.endpoint_ik
    def solve(*args):
        if mode=='late_compute':
            time.sleep(.11)
        return original(*args)
    with patch.object(causal_reference,'endpoint_ik',solve):
        result=run_registered_approach(r,role='train',case=case,episode_id=r._episode_id,
                                       session=sess,trace=trace,read_exposure=lambda:dict(event))
    commands=[(c['physics_step']-r.start,c['applied_target_positions_rad'])
              for c in trace.commands if c['type']=='joint_target']
    success=mode in ('zero','update','two')
    assert result.success==success,(mode,trace.terminal)
    if success:
        assert not r.holds
    else:
        assert r.holds==[r.tick] and commands[-1][0]<r.tick
        assert r.tick==({'late_target':2016,'limit':2000}.get(mode,8))
    assert not trace.evidence_errors
    stable_reason=sess.terminal_reason.split(' (')[0]
    return dict(case=case,mode=mode,source='synthetic',commands=commands,holds=r.holds,
                tick=r.tick,target=trace.feedback[-1].get('target'),reason=stable_reason,
                final_q=trace.states[-1]['joint_positions_rad'],
                samples=[(x['physics_step']-r.start,x['outcome']) for x in trace.feedback],
                max_latency_s=max((s['sample_and_ik_s'] for s in sess.records),default=0),
                original_terminal_reason=sess.terminal_reason)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    with patch.object(mujoco,'mj_step',side_effect=AssertionError),patch.object(mujoco,'mj_resetData',side_effect=AssertionError),patch.object(mujoco,'Renderer',side_effect=AssertionError):
        results=[run(case,mode) for case in ['fit-a','fit-b'] for mode in ['zero','update']]
        results += [run('fit-a',m) for m in ['two','stale','jump','limit','late_target','late_compute']]
    with args.output.open('xb') as f:
        f.write(gzip.compress(json.dumps(results,separators=(',',':')).encode(),mtime=0))
