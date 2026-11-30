"""Compile the two local, pinned non-executing job contracts, without a worker or backend."""
import hashlib,json,sys
from datetime import datetime,timezone,timedelta
from pathlib import Path
from scripts.graduation.g1_training_task_factory import compile_registered_task
from cloud_edge_robot_arm.vision.native_completion_horizon import registered_teacher_horizon_v2
r=Path(__file__).resolve().parent
tree=Path('experiments/results/g1-training-single-runtime-20261130/builds/511b159c390e5592383ee56575ae6c8e8841934f6c488c6654464275046d215b/runtime-source')
p=tree/'training/issuance/startup-protocols/train-supervised-fit';index=p/'index.json'
assert hashlib.sha256(index.read_bytes()).hexdigest()=='f073ff2124d0c0f0b116540d6c099a31b581720e468348f82caeff1555481125'
out=[];now=datetime(2026,11,30,tzinfo=timezone.utc)
for row in json.loads(index.read_bytes())['cases']:
    raw=(p/row['protocol_file']).read_bytes();assert hashlib.sha256(raw).hexdigest()==row['sha256']
    contract=compile_registered_task(json.loads(raw),now,now+timedelta(seconds=120))
    actions=[]
    for step in contract.steps[:2]:
        h=registered_teacher_horizon_v2(step.skill.value,step.timeout_ms)
        actions.append(dict(skill=step.skill.value,timeout_ms=step.timeout_ms,total_steps=h.total_steps))
    out.append(dict(slot=row['case'],sha256=row['sha256'],actions=actions))
print(json.dumps(out,indent=2))
