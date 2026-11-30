"""Read existing development parents; compile child contracts but never sign or dispatch."""
from datetime import UTC,datetime,timedelta
import hashlib,json,sys
from pathlib import Path
from scripts.graduation.g1_training_task_factory import PreparedTrainingTask
from cloud_edge_robot_arm.research.training_measurement_contract import descriptor,measurement_digest
r=Path(__file__).resolve().parent
tree=Path('experiments/results/g1-training-single-runtime-20261130/builds/511b159c390e5592383ee56575ae6c8e8841934f6c488c6654464275046d215b/runtime-source/training/issuance/startup-protocols/train-supervised-fit')
index=tree/'index.json'
assert hashlib.sha256(index.read_bytes()).hexdigest()=='f073ff2124d0c0f0b116540d6c099a31b581720e468348f82caeff1555481125'
def contracts():
    now=datetime(2026,11,30,tzinfo=UTC)
    for row in json.loads(index.read_bytes())['cases']:
        p=tree/row['protocol_file'];raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==row['sha256']
        prepared=PreparedTrainingTask(raw,p,None)
        rules=descriptor(raw);digest=measurement_digest(rules)
        selected=prepared.for_measurement(digest)
        parent=prepared.compile_task(now,now+timedelta(seconds=120))
        child=selected.compile_task(now,now+timedelta(seconds=120))
        assert len(parent.steps)==8 and len(child.steps)==2 and child.safety_constraints==parent.safety_constraints
        assert child.failure_policy==parent.failure_policy and all(s.retry_limit==0 for s in child.steps)
        yield row, rules, digest, selected, child
if __name__=='__main__':
    Path(sys.argv[1]).write_text(json.dumps([dict(slot=v[0]['case'],sha256=v[2],contract=v[1]) for v in contracts()],sort_keys=True,indent=2)+'\n')
