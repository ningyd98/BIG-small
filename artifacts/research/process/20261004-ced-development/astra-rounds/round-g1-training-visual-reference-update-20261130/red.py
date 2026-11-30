import json,sys
from pathlib import Path
old=Path(__file__).resolve().parent.parent/'round-g1-training-approach-dispatch-20261130'
sys.path.insert(0,str(old))
from verify import Recorder,TrainingTrace,VisualServoSession,run_registered_approach
from dataclasses import replace
r=Recorder('fit-a','ok');t=TrainingTrace()
def sample(target):
    return target if r.tick!=8 else replace(target,position=target.position.model_copy(update={'x':target.position.x+.001}))
s=VisualServoSession(sample)
a=run_registered_approach(r,role='train',case='fit-a',episode_id=r._episode_id,session=s,trace=t)
assert not a.success and r.tick==8 and r.holds==[8] and 'endpoint changed' in s.terminal_reason
print(json.dumps(dict(synthetic=True,reason=s.terminal_reason,commands=[v[0] for v in r.commands],holds=r.holds)))
