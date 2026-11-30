import json,subprocess,sys,tempfile
from pathlib import Path
from scripts.graduation import g1_training_owner_issue as issue

here=Path(__file__).resolve().parent
repo=Path.cwd()
private=repo/issue.registry.PRIVATE
folder=private/'batches'/issue.LABEL
reg=issue.sha(private/'registration.json')
batch_sha=(here/'issue-1.stdout').read_text().strip()
batch=issue.pinned(folder/'allocation.json',batch_sha)
generation=batch['runtime_build_sha256']
cal=batch['calibration_sha256']
base=[sys.executable,'-B','-m','scripts.graduation.g1_complete_trials']
def call(mode,case=None,case_sha=None,ok=True,**parameters):
    args=dict(generation=generation,registration_sha=reg,label=issue.LABEL,calibration_sha=cal)
    if case is not None:args.update(case=case,case_sha=case_sha,batch_sha=batch_sha)
    args.update(parameters)
    cmd=base+[mode]
    for key,val in args.items():cmd+=['--'+key.replace('_','-'),val]
    p=subprocess.run(cmd,capture_output=True,text=True)
    assert (p.returncode==0)==ok,p.stderr
    return p.stdout.strip() if ok else p.stderr.splitlines()[-1]
def state():
    return {str(p.relative_to(folder)):(p.stat().st_ino,p.stat().st_mtime_ns,issue.sha(p))
            for p in folder.rglob('*') if p.is_file()}
before=state()
assert set(before)=={'allocation.json','fit-a/allocation.json','fit-b/allocation.json'}
assert call('issue-training-owner')==batch_sha and state()==before
reads=[]
for row in batch['cases']:
    reads.append(json.loads(call('prepare-training-worker',row['id'],row['allocation_sha256'])))
a,b=batch['cases']
negative={}
for name,args in [('cross_slot',dict(case_sha=b['allocation_sha256'])),('role',dict(label='evaluation')),
                  ('generation',dict(generation='0'*64)),('calibration',dict(calibration_sha='f'*64)),
                  ('batch',dict(batch_sha='f'*64))]:
    fields=dict(case='fit-a',case_sha=a['allocation_sha256']);fields.update(args)
    negative[name]=call('prepare-training-worker',ok=False,**fields)
with tempfile.TemporaryDirectory() as tmp:
    f=Path(tmp)/'batch'
    files={name:(folder/name).read_bytes() for name in before}
    issue._publish(f,files)
    altered=dict(files)
    doc=json.loads(altered['fit-a/allocation.json'])
    doc['sources_sha256'][issue.SOURCE_PATHS['native_guard_owner']]='0'*64
    altered['fit-a/allocation.json']=issue.encoded(doc)
    for name,fn in [('foreign_guard_source',lambda:issue._same_files(f,altered)),
                    ('conflicting_issue',lambda:issue._publish(f,altered))]:
        try:fn()
        except ValueError as exc:negative[name]=str(exc)
        else:raise AssertionError(name)
    issue._same_files(f,files)
assert state()==before
assert sorted(p.name for p in (private/'batches').iterdir())==[issue.LABEL]
print(json.dumps(dict(batch_sha256=batch_sha,reads=reads,negative=negative,
                      retry_preserved_inodes_mtimes=True,files=sorted(before)),sort_keys=True,indent=2))
