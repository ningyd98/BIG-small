import hashlib,importlib.util,json,os,sys
from pathlib import Path
from types import SimpleNamespace as S
tree=Path.cwd().resolve()
site=Path(sys.executable).absolute().parent.parent/'lib/python3.12/site-packages'
sys.path[:0]=[str(tree),str(tree/'src'),str(tree/'training/site'),str(site)]
os.environ['MUJOCO_GL']='disable'
spec=importlib.util.spec_from_file_location('owner_adapter',sys.argv[1])
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
req=json.load(sys.stdin);case=req['case']
batch=tree.parents[2]/'batches/train-supervised-fit'
f=batch/case/'allocation.json';blob=f.read_bytes()
assert hashlib.sha256(blob).hexdigest()==req['allocation_sha256']
doc=json.loads(blob);c=doc['case']
handoff=S(allocation_bytes=blob,allocation_path=f,runtime_root=tree)
sources=dict(issuer_template=Path(sys.argv[2]),placement_registration=Path(sys.argv[3]))
ctx=m.resolve_task_context(handoff,**sources)
def refusal(fn):
    try:fn()
    except (ValueError,TypeError,FileNotFoundError,RuntimeError) as e:return f'{type(e).__name__}:{e}'
    raise AssertionError('unexpected acceptance')
startup=refusal(lambda:m.collection.NativeCollectionApplication.from_startup(batch,assignment_id=case,output=batch/case/'instance'))
assert startup=='ValueError:regular source file without lexical symlinks required' and not (batch/'protocol.json').exists()
app=object.__new__(m.collection.NativeCollectionApplication)
live_red=refusal(lambda:m.borrow_visual_owner(handoff,app,**sources).__enter__())
assert 'exact live collection application required' in live_red
# Structural fixture: no MuJoCo model/data, no job DB, no private native registry insertion.
repo=S();worker=S(repository=repo,worker_id='synthetic-worker')
job=S(job_id='synthetic-job',run_id=c['run_id'],seed=c['visual_seed'],reproducibility_hash=req['allocation_sha256'],lease_id='synthetic-lease')
backend=object.__new__(m.g1_dual_trials.RegisteredAssemblyBackend)
backend.view='nominal';backend._config=S(camera_width=320,camera_height=240,domain_randomization=False,model_path=tree/doc['geometry']['asset_path'])
backend._episode_id='synthetic-episode';backend._scenario=S(scenario_id=c['scene_id'],seed=c['visual_seed'])
robot=object.__new__(m.MuJoCoSkillRobot);robot._backend=backend
executor=object.__new__(m.SkillExecutor);executor._robot=robot
live=S(job_id=job.job_id,repository=repo,worker=worker,backend=backend,robot=robot,executor=executor,worker_origin=(None,1))
lease=S(job_id=job.job_id,worker_id=worker.worker_id,run_id=job.run_id,lease_id=job.lease_id,attempt=1)
def check():m._verify_resources(live,c,req['allocation_sha256'],lease,job,doc['geometry'])
check()
controls={}
for name,obj,key,bad in [('lease',lease,'lease_id','foreign'),('view',backend,'view','translated'),
                         ('resolution',backend._config,'camera_width',640),('executor',executor,'_robot',object()),('repo',worker,'repository',object())]:
    old=getattr(obj,key);setattr(obj,key,bad)
    controls[name]=refusal(check)
    setattr(obj,key,old)
check()
v=object.__new__(m.BorrowedVisionOwner);v._live=live;v._app=None
assert v.executor is executor and v.robot is robot and v.backend is backend and v.worker is worker and v.repo is repo
controls['transition']=refusal(lambda:v.transition('x','y'))
v.close();v.close()
controls['closed_handle']=refusal(lambda:v.robot)
assert live.worker is worker and live.executor is executor and live.backend is backend
print(json.dumps(dict(case=case,context=ctx,native_startup=startup,borrow_refusal=live_red,
                      synthetic_controls=controls),sort_keys=True))
