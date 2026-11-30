"""Allocate only the explicitly authorized second prefix, preserving the first."""
from pathlib import Path
import hashlib
import json
import shutil

HERE=Path(__file__).resolve().parent
REPO=Path.cwd()
FIRST=REPO/'experiments/results/g1-b03-q-normal-prefix-20261130'
RELEASE='g1-b03-q-normal-prefix-second-20261130'
NEW=FIRST.parent/RELEASE
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    return json.loads(p.read_bytes())
def write(p,d):
    with p.open('x') as f:
        f.write(json.dumps(d,sort_keys=True,indent=2)+'\n')
    return sha(p)

def main():
    plan=read(HERE/'plan.json')
    for n,h in plan['input_sha256'].items():
        assert sha(REPO/n)==h,n
    old=read(HERE.parent/'round-g1-b03-q-normal-prefix-20261130/registration.public.json')
    first_id=read(FIRST/'batch/b03-q/instance/receipt.json')['claim_sha256']
    assert first_id==sha(FIRST/'batch/b03-q/attempt.json')
    token=old['runtime_build_sha256']
    tree=FIRST/'builds'/token/'runtime-source'
    assert tree.parent.name==sha(tree/'runtime-build.json')==token
    batch=read(FIRST/'batch/allocation.json')
    alloc=read(FIRST/'batch/b03-q/allocation.json')
    folder=NEW/'batch/b03-q'
    folder.mkdir(parents=True,exist_ok=False)
    shutil.copyfile(FIRST/'batch/source-inventory.json',folder.parent/'source-inventory.json')
    case=alloc['case']
    case.update(release=RELEASE,scene_id=RELEASE+'/b03-q',visual_id=RELEASE+'/b03-q',
                run_id=RELEASE+':b03-q',task_id=RELEASE+':b03-q:task',plan_id=RELEASE+':b03-q:plan')
    plan_token=sha(HERE/'plan.json')
    alloc.update(plan_sha256=plan_token)
    alloc_h=write(folder/'allocation.json',alloc)
    row=dict(case,allocation_file='b03-q/allocation.json',allocation_sha256=alloc_h)
    batch.update(plan_sha256=plan_token,release=RELEASE,cases=[row])
    batch_h=write(folder.parent/'allocation.json',batch)
    write(HERE/'registration.public.json',dict(old,allocation_sha256=alloc_h,batch_sha256=batch_h,
         plan_sha256=plan_token,first_claim_sha256=first_id,cumulative_slot=2,
         allocation_program_sha256=sha(Path(__file__)),binding_adapter_sha256=sha(HERE/'binding.py')))

if __name__=='__main__': main()
