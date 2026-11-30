"""Temporary sibling on the local research filesystem, never an actual issued slot."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns
import json,os,sys
from cloud_edge_robot_arm.simulation.mujoco.training_slot_journal import TrainingSlotJournal
base=Path('experiments/results')
with TemporaryDirectory(prefix='.temporary-debit-probe-',dir=base) as tmp:
    path=Path(tmp).resolve();j=TrainingSlotJournal.begin(path,{'allocation_sha256':'1'*64,'scope':'synthetic'}, {})
    assert path.stat().st_dev==base.stat().st_dev
    times=[]
    for i in range(256):
        start=perf_counter_ns();j.append('debit',kind='physics',used=i+1,phase='approach')
        times.append((perf_counter_ns()-start)/1e6)
    j.close()
Path(sys.argv[1]).write_text(json.dumps(dict(scope='temporary local append+fsync, milliseconds',
  n=len(times),p50=sorted(times)[127],p90=sorted(times)[230],p99=sorted(times)[253],maximum=max(times),
  raw_ms=times),indent=2)+'\n')
