"""Load the two local collection modules over the issued import tree; construct no application."""
import hashlib,importlib.util,json,os,sys
from dataclasses import replace,dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

root=Path(sys.argv[1]).resolve()
tree=Path.cwd().resolve()
sys.path[:0]=[str(tree),str(tree/'src'),str(tree/'training/site'),
              str(Path(sys.executable).absolute().parent.parent/'lib/python3.12/site-packages')]
os.environ['MUJOCO_GL']='disable'
for name in ['training_contract_digests','native_collection_resources','native_collection_application']:
    qual='cloud_edge_robot_arm.research.'+name
    spec=importlib.util.spec_from_file_location(qual,root/'src/cloud_edge_robot_arm/research'/f'{name}.py')
    mod=importlib.util.module_from_spec(spec); sys.modules[qual]=mod; spec.loader.exec_module(mod)
app=mod.NativeCollectionApplication
from scripts.graduation import g1_dual_trials
from scripts.graduation.dynamic_vision import digest as original_training_digest
from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend
@dataclass(frozen=True)
class TestJob:
    job_id:str
    run_id:str
    scenario_id:str
    seed:int
    backend:str
    manifest_id:str
    reproducibility_hash:str
private=tree.parents[2]
d=private/'startup-protocols/train-supervised-fit'
index=json.loads((d/'index.json').read_bytes())
rows=[]
with TemporaryDirectory() as tmp:
    dest=Path(tmp)
    ordinary=TestJob('test-job','test-run','unused',123,'MUJOCO','','')
    default=app.select_startup_resources(ordinary,{'settings':{'model_path':'assets/robots/franka_panda/scene.xml'}},
                                         application_id='app',output=dest)
    assert type(default.backend) is MuJoCoPhysicsBackend and default.scenario.scenario_id=='S01_NORMAL_STATIC'
    assert (default.task_id,default.plan_id,default.config.seed)==('test-job','collection-app',123)
    for row in index['cases']:
        p=json.loads((d/row['protocol_file']).read_bytes());f=p['fixed'];slot=row['case']
        a=json.loads((private/'batches/train-supervised-fit'/slot/'allocation.json').read_bytes())
        job=TestJob('software-test-'+slot,f['run_id'],f['scene_id'],f['seed'],'MUJOCO',row['sha256'],p['allocation_sha256'])
        settings={'registered_training_slot':slot,'model_path':a['geometry']['asset_path']}
        recipe=dict(settings=settings,role=p['role'],geometry=a['geometry'],assignments=[a['case']],timeout_basis='physics_steps')
        def select(j=job,rec=recipe):
            return app.select_startup_resources(j,rec,application_id='test-unused',output=dest)
        value=select()
        assert type(value.backend) is g1_dual_trials.RegisteredAssemblyBackend and value.backend._model is None
        assert value.backend._data is None and value.backend.registered_mass==f['physical_object_mass_kg']
        assert value.scenario.scenario_id==job.scenario_id and value.scenario.seed==job.seed
        assert value.scenario.object_yaw_rad==f['yaw_rad'] and value.scenario.object_mass_kg==value.backend.registered_mass
        pose=value.scenario.object_pose
        assert [pose.x,pose.y,pose.z]==f['reset_fixture_center_m']
        assert (value.task_id,value.plan_id)==(f['task_id'],f['plan_id'])
        assert hashlib.sha256(Path(value.config.model_path).read_bytes()).hexdigest()==p['backend']['asset_sha256']
        assert (value.config.camera_width,value.config.camera_height)==(320,240)
        assert original_training_digest(a['case'])==p['proposal_sha256'] and original_training_digest(p['role'])==p['role_sha256']
        native=[mod.digest(a['case']),mod.digest(p['role'])]
        issued=[p['proposal_sha256'],p['role_sha256']]
        assert native!=issued
        c=value.commitments
        assert (c.issued_assignment,c.issued_role)==tuple(issued)
        assert (c.native_assignment,c.native_role)==tuple(native)
        assert value.compiler_role(recipe)==native[1]
        from types import SimpleNamespace
        from cloud_edge_robot_arm.research.training_contract_digests import decode_parent
        c.check_original(SimpleNamespace(role_bundle_hash=c.native_role,proposal_hash=c.native_assignment))
        def require_refusal(call,reason):
            try: call()
            except ValueError as exc: assert reason in str(exc),str(exc)
            else: raise AssertionError('missing refusal '+reason)
        require_refusal(lambda:c.check_original(SimpleNamespace(role_bundle_hash=c.issued_role,proposal_hash=c.native_assignment)),'commitments differ')
        require_refusal(lambda:value.require_execution_release(recipe),'prepare-only')
        require_refusal(lambda:c.check_original(SimpleNamespace(role_bundle_hash=c.native_assignment,proposal_hash=c.native_role)),'commitments differ')
        require_refusal(lambda:value.compiler_role({**recipe,'assignments':tuple(recipe['assignments'])}),'exact JSON values')
        # Python equality considers False and 0 equal, unlike the registered serializers.
        typed={**recipe,'role':{**recipe['role'],'model_calls':False}}
        assert typed['role']==recipe['role']
        require_refusal(lambda:select(job,typed),'fields differ')
        dup=b'{"role":{"model_calls":0,"model_calls":0}}'
        require_refusal(lambda:decode_parent(dup,hashlib.sha256(dup).hexdigest()),'duplicate key')
        from datetime import UTC,datetime,timedelta
        from cloud_edge_robot_arm.research.native_collection_grounding import build_collection_contract_v2
        from cloud_edge_robot_arm.vision.worker_owner import compile_worker_original_plan_v2
        from cloud_edge_robot_arm.vision.observations import RGBDObservation
        cal=tree/'training/calibration'
        frame=next(x for x in json.loads((cal/'manifest.json').read_bytes())['frames'] if x['role']=='table')
        data=(cal/frame['file']).read_bytes()
        assert hashlib.sha256(data).hexdigest()==frame['sha256']
        observation=RGBDObservation.model_validate_json(data)
        # Only intercept original argument formation. No lease observation, signature or live app.
        class ProbeStop(Exception): pass
        seen=[]
        def intercept(frame,event,arg):
            if event=='call' and frame.f_code is compile_worker_original_plan_v2.__code__:
                seen.append([frame.f_locals['proposal_hash'],frame.f_locals['role_bundle_hash']])
                raise ProbeStop
            return intercept
        now=datetime.now(UTC)
        owner=dict(task_id=f['task_id'],plan_id=f['plan_id'],role_sha256=value.compiler_role(recipe),
                   issued_at=now,deadline_at=now+timedelta(seconds=60),lease=SimpleNamespace(identity=lambda **_:None))
        sys.settrace(intercept)
        try:
            build_collection_contract_v2(assignment=a['case'],current_owner=owner,geometry=a['geometry'],
                source_hashes={},observation=observation,protocol_settings={'timeout_basis':'physics_steps'})
        except ProbeStop: pass
        finally: sys.settrace(None)
        assert seen==[native]

        for bad,rec in [(replace(job,manifest_id=p['allocation_sha256']),recipe),(job,{**recipe,'settings':{**settings,'registered_training_slot':'fit-b' if slot=='fit-a' else 'fit-a'}}),
                        (job,{**recipe,'settings':{**settings,'model_path':'foreign'}}),(job,{**recipe,'role':{}}),
                        (job,{'settings':{}})]:
            try: select(bad,rec)
            except ValueError: pass
            else: raise AssertionError('foreign job/recipe accepted')
        rows.append(dict(slot=slot,backend=type(value.backend).__name__,task=value.task_id,plan=value.plan_id,
                         scene=value.scenario.scenario_id,native_digests=native,issued_digests=issued,compiler_kwargs=seen[0],execution_stop="prepare-only"))
    assert not list(dest.iterdir())
print(json.dumps(dict(rows=rows,default=type(default.backend).__name__,physical_operations=0),sort_keys=True))
