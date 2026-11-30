"""Paired real accounting on temporary local disk; operations are no-op Python leaves."""
from pathlib import Path
import json,sys,tempfile
from time import perf_counter_ns
from types import SimpleNamespace as NS
from cloud_edge_robot_arm.simulation.mujoco.training_slot_meter import TrainingSlotMeter,metered
from cloud_edge_robot_arm.simulation.mujoco.training_stage_budget import CEILINGS,RESOURCES
def begin(root,mode):
    limits={k:dict(zip(RESOURCES,v)) for k,v in CEILINGS.items()}
    total={k:sum(row[k] for row in limits.values()) for k in RESOURCES}
    protocol=dict(case='fit-b',allocation_sha256='a'*64,fixed={'run_id':'r'},runtime_build_sha256='c'*64,
                  training_resource_limits=total,training_stage_limits=limits,training_wall_seconds=120,
                  training_debit_mode=mode,training_resource_ledger_directory=str(root))
    job=NS(reproducibility_hash='a'*64,manifest_id='b'*64,run_id='r',job_id='j',lease_id='l',max_attempts=1)
    return TrainingSlotMeter.for_job(protocol,NS(protocol_sha256='b'*64,allocation_sha256='a'*64),
        {'registered_training_slot':'fit-b'},job,NS(worker_id='w'),('j','r','w','l',1,'fixture'),
        root/'builds'/('e'*64)/'runtime-source'/'asset',lambda:None,enforce_stages=True)

class Recorder:
    def __init__(self,m):self._training_slot_meter=m
    @metered('physics')
    def step(self):pass
    @metered('render')
    def draw(self):pass
    @metered('capture')
    def capture(self):self.draw();self.draw()

def benchmark(mode):
    with tempfile.TemporaryDirectory(prefix='.synthetic-timing-',dir='experiments/results') as d:
        root=Path(d).resolve();m=begin(root,mode);rec=Recorder(m)
        m.enter_stage('settle');m.enter_stage('bootstrap');m.enter_skill('MOVE_ABOVE');m.enter_skill('APPROACH')
        times=[];start=perf_counter_ns()
        for t in range(0,1752,8):
            a=perf_counter_ns();m.feedback(t,.015 if t==1744 else .020)
            for _ in range(8):rec.step();rec.capture()
            times.append((perf_counter_ns()-a)/1e6)
        m.stop('first window complete');elapsed=(perf_counter_ns()-start)/1e6
        return dict(whole_ms=elapsed,every_8_ms=times,p50_ms=sorted(times)[109],p99_ms=sorted(times)[216],
                    maximum_ms=max(times),receipt=m.receipt())
if __name__=='__main__':
    Path(sys.argv[2]).write_text(json.dumps(benchmark(sys.argv[1]),indent=2)+'\n')
