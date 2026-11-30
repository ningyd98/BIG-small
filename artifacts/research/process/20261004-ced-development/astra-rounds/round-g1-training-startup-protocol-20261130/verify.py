import copy,json,subprocess,sys,tempfile
from datetime import UTC,datetime,timedelta
from pathlib import Path
from scripts.graduation import g1_training_startup_protocol as startup
from scripts.graduation.g1_training_task_factory import from_training_startup
from cloud_edge_robot_arm.research.native_collection_application import NativeCollectionApplication

repo=Path.cwd()
here=Path(__file__).resolve().parent
label=startup.issue.LABEL
folder=startup._directory(repo)
index_sha=(here/'publish-0.stdout').read_text().strip()
index=startup.pinned(folder/'index.json',index_sha)
generation=index['runtime_build_sha256'];registration=index['registration_sha256'];batch_sha=index['batch_sha256']
def state(p):
    return {str(f.relative_to(p)):(f.stat().st_ino,f.stat().st_mtime_ns,startup.sha(f))
            for f in p.rglob('*') if f.is_file()}
before=state(folder)
batch_folder=repo/startup.issue.registry.PRIVATE/'batches'/label
parents=state(batch_folder)
assert sorted(parents)==['allocation.json','fit-a/allocation.json','fit-b/allocation.json']
plan,batch=startup._parents(repo,generation,registration,batch_sha,label)
base=dict(generation=generation,registration=registration,batch_sha=batch_sha,label=label,index_sha=index_sha)
def deny(fn):
    try:fn()
    except ValueError as e:return str(e).strip().splitlines()[-1]
    raise AssertionError("unexpected acceptance")
results=[];negative={}
assert startup.issue_protocols(repo,generation,registration,batch_sha,label)==index_sha
for r in index['cases']:
    c=r['case']
    prepared=from_training_startup(repo,**base,case=c,protocol_sha=r['sha256'])
    proto=json.loads(prepared.protocol_bytes)
    # Distinct placeholder dates verify a clock-independent body; no lease or signature is invented.
    compiled=[]
    for year in [2000,2001]:
        start=datetime(year,1,1,tzinfo=UTC)
        task=prepared.compile_task(start,start+timedelta(hours=1))
        task_fields=task.model_dump(mode='json')
        for k in ['timestamp','issued_at','valid_until']:task_fields.pop(k)
        compiled.append(task_fields)
        assert [s.skill.value for s in task.steps]==proto['role']['stages']
        assert task.task_id==proto['fixed']['task_id'] and all(s.retry_limit==0 for s in task.steps)
    assert compiled[0]==compiled[1]
    cli=[sys.executable,'-B','-m','scripts.graduation.g1_complete_trials','prepare-training-startup',
         '--generation',generation,'--registration-sha',registration,'--batch-sha',batch_sha,
         '--case',c,'--label',label,'--startup-index-sha',index_sha,'--protocol-sha',r['sha256']]
    actual=json.loads(subprocess.check_output(cli))
    assert actual['fixed']==proto['fixed'] and actual['backend']==proto['backend'] and not actual['live_application_created']
    teacher=deny(lambda:NativeCollectionApplication.from_startup(prepared.protocol_path.parent,
             assignment_id=c,output=prepared.protocol_path.parent/'unused'))
    assert teacher=='registered operational calibration protocol required'
    results.append(dict(case=c,protocol_sha256=r['sha256'],fixed=proto['fixed'],backend=proto['backend'],
        task_fields_sha256=startup.issue.digest(startup.issue.encoded(compiled[0])),role_sha256=proto['role_sha256'],
        original_teacher_factory=teacher))
r=index['cases'][0];common=base|dict(case=r['case'],protocol_sha=r['sha256'])
for n,fields in [('cross_slot',dict(case='fit-b')),('foreign_parent',dict(batch_sha='f'*64)),
                 ('foreign_runtime',dict(generation='f'*64)),('foreign_label',dict(label='evaluation'))]:
    negative[n]=deny(lambda:from_training_startup(repo,**(common|fields)))
# Modified files are never installed in the actual private registry.
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'protocol.json'
    original=json.loads((folder/r['protocol_file']).read_bytes())
    for n,edit in [('backend',lambda j:j['backend'].update({'class':'MuJoCoPhysicsBackend'})),
                   ('role',lambda j:j['role'].update(model_calls=1))]:
        bad=copy.deepcopy(original);edit(bad);path.write_bytes(startup.issue.encoded(bad))
        negative[n]=deny(lambda:startup._prepare(repo,plan,batch,batch['cases'][0],batch_sha,issued=path))
assert state(folder)==before and state(batch_folder)==parents
print(json.dumps(dict(index_sha256=index_sha,rows=results,negative=negative,retry_unchanged=True,
                      placeholder_clocks_only=True,claimed=False),indent=2,sort_keys=True))
