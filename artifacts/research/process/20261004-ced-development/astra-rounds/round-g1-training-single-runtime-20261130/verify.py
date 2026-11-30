"""Cold import only from the derived runtime and its packaged Python dependencies."""
import hashlib,importlib,json,os,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from datetime import datetime,UTC,timedelta

tree=Path.cwd().resolve()
receipt=sys.argv[1]
rounds=tree/'artifacts/research/process/20261004-ced-development/astra-rounds'
site=Path(sys.executable).absolute().parent.parent/'lib/python3.12/site-packages'
sys.path[:0]=[str(tree),str(tree/'src'),str(rounds/'round-g1-training-visual-reference-update-20261130'),
              str(rounds/'round-g1-training-approach-dispatch-20261130'),str(tree/'training/site'),str(site)]
os.environ['MUJOCO_GL']='disable'
from scripts.graduation.g1_training_candidate import prepare_candidate,PARENT
from scripts.graduation.g1_training_borrowed_owner import resolve_task_context
from scripts.graduation.g1_training_verified_owner import verify_owner_runtime
from cloud_edge_robot_arm.research.native_collection_application import NativeCollectionApplication
from scripts.graduation.g1_dual_trials import RegisteredAssemblyBackend
from scripts.graduation.g1_formal_runtime import check_tree
lock=json.loads((tree/'runtime-build.json').read_bytes())
assert hashlib.sha256((tree/'runtime-build.json').read_bytes()).hexdigest()==tree.parent.name
check_tree(tree,lock['runtime_files_sha256'])
mods={}
names=['entry_v2','training_trace','causal_reference','scripts.graduation.g1_training_live_session',
       'scripts.graduation.g1_training_signing_source','scripts.graduation.g1_training_verified_owner',
       'scripts.graduation.g1_training_borrowed_owner','scripts.graduation.g1_training_task_factory',
       'scripts.graduation.g1_training_startup_transaction','scripts.graduation.g1_training_candidate',
       'scripts.graduation.g1_training_owner_issue','scripts.graduation.g1_complete_worker',
       'scripts.graduation.g1_complete_cv_clearance','scripts.graduation.g1_dual_trials',
       'cloud_edge_robot_arm.research.native_collection_application','cloud_edge_robot_arm.research.native_collection_resources',
       'cloud_edge_robot_arm.research.native_collection_grounding','cloud_edge_robot_arm.research.training_contract_digests',
       'cloud_edge_robot_arm.simulation_runtime.worker','cloud_edge_robot_arm.simulation_runtime.sqlite_repository',
       'cloud_edge_robot_arm.simulation.mujoco.visual_servo','cloud_edge_robot_arm.simulation.mujoco.backend',
       'cloud_edge_robot_arm.simulation.mujoco.skill_robot','cloud_edge_robot_arm.edge.runtime.skill_executor']
for name in names:
    module=importlib.import_module(name)
    p=Path(module.__file__).resolve()
    rel=p.relative_to(tree).as_posix()
    h=hashlib.sha256(p.read_bytes()).hexdigest();assert h==lock['runtime_files_sha256'][rel]
    mods[name]=dict(file=rel,sha256=h)
rows=[]
src=tree/'training/issuance'
for slot in ('fit-a','fit-b'):
    prepared=prepare_candidate(tree,receipt,slot)
    detail=prepared.handoff.receipt()
    assert detail["generation"]==tree.parent.name and detail["issuance_parent_generation"]==PARENT
    assert detail["derivation_sha256"]==receipt and detail["dispatch_ready"] is False
    verify_owner_runtime(prepared)
    context=resolve_task_context(prepared.handoff,issuer_template=src/'intent-template.json',
                                 placement_registration=src/'placement.json')
    p=json.loads(prepared.protocol_bytes);a=json.loads(prepared.handoff.allocation_bytes);f=p['fixed']
    assert p['runtime_build_sha256']==PARENT!=tree.parent.name and prepared.handoff.runtime_root==tree
    job=SimpleNamespace(job_id='software-fixture',run_id=f['run_id'],scenario_id=f['scene_id'],seed=f['seed'],
        backend='MUJOCO',manifest_id=hashlib.sha256(prepared.protocol_bytes).hexdigest(),reproducibility_hash=p['allocation_sha256'])
    prepared.verify_job(job)
    now=datetime.now(UTC)
    assert prepared.compile_task(now,now+timedelta(seconds=30)).task_id==context['task_id']
    recipe=dict(settings=dict(registered_training_slot=slot,registered_training_derivation=receipt,model_path=a['geometry']['asset_path']),
                role=p['role'],assignments=[a['case']],geometry=a['geometry'],timeout_basis='physics_steps')
    with TemporaryDirectory() as tmp:
        resources=NativeCollectionApplication.select_startup_resources(job,recipe,application_id='unused',output=Path(tmp))
        assert type(resources.backend) is RegisteredAssemblyBackend and resources.backend._model is None
        assert resources.task_id==context['task_id'] and resources.plan_id==context['plan_id']
        assert resources.commitments.native_role==resources.compiler_role(recipe)
        try:resources.require_execution_release(recipe)
        except ValueError as exc:assert 'prepare-only' in str(exc)
        else:raise AssertionError('unexpected release')
        try:prepared.verify_current_signing_source(None)
        except RuntimeError as exc:assert 'exact live collection application' in str(exc)
        else:raise AssertionError('missing owner accepted')
        try:
            with prepared.borrow_owner(None,issuer_template=src/'intent-template.json',placement_registration=src/'placement.json'):
                raise AssertionError('missing owner accepted')
        except RuntimeError as exc:assert 'exact live collection application' in str(exc)
        assert not list(Path(tmp).iterdir())
    rows.append(dict(slot=slot,owner_sources_verified=True,scope='PREPARE_ONLY',asset=a['asset_sha256'],
        role=context['role_digest'],fixed_task=resources.task_id))
try:prepare_candidate(tree,PARENT,'fit-a')
except (FileNotFoundError, ValueError):pass
else:raise AssertionError('parent digest accepted for derivation')
for name,module in list(sys.modules.items()):
    if name.startswith(('cloud_edge_robot_arm.','scripts.graduation.')) and getattr(module,'__file__',None):
        assert Path(module.__file__).resolve().is_relative_to(tree),name
print(json.dumps(dict(candidate=tree.parent.name,parent=PARENT,derivation=receipt,modules=mods,rows=rows,
                      jobs=0,claims=0,physics=0),sort_keys=True))
