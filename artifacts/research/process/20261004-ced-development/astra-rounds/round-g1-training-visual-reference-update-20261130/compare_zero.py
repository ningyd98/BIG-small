"""Run the original frozen entry on identical synthetic feedback and compare every sent target."""
import gzip,json,sys
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'round-g1-training-approach-dispatch-20261130'))
from verify import Recorder, TrainingTrace, VisualServoSession, run_registered_approach
rows=json.loads(gzip.decompress((here/'final-recording.json.gz').read_bytes()))
for row in rows:
    if row['mode']!='zero':
        continue
    r=Recorder(row['case'],'ok')
    session=VisualServoSession(r.sample)
    result=run_registered_approach(r,role='train',case=row['case'],episode_id=r._episode_id,
                                   session=session,trace=TrainingTrace())
    assert result.success and [list(c) for c in r.commands]==row['commands'] and r.tick==row['tick']
    print(row['case'],len(r.commands),r.tick,'all emitted command bytes numerically identical')
