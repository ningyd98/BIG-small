"""CLI for inspecting a prepared execution request or comparing an independently approved digest."""
import argparse,json,sys,tempfile
from pathlib import Path
from types import SimpleNamespace as N
ap=argparse.ArgumentParser()
ap.add_argument('--build',type=Path,required=True);ap.add_argument('--batch',type=Path,required=True)
ap.add_argument('--private-root',type=Path,required=True);ap.add_argument('--confirmed-request-sha256')
args=ap.parse_args()
build=json.loads(args.build.read_bytes());batch=json.loads(args.batch.read_bytes())["batch_sha256"]
tree=args.private_root.resolve()/"builds"/build["generation"]/"runtime-source"
sys.path[:0]=[str(tree),str(tree/"src"),str(tree/"training/site")]
from scripts.graduation.g1_training_execution_contract import batch_request,request_for_slot,sha,verify_requested_scope,prospective_job,preflight_before_claim
from scripts.graduation.g1_training_external_prepare import encode
from cloud_edge_robot_arm.research.native_collection_application import NativeCollectionApplication
from scripts.graduation.g1_dual_trials import RegisteredAssemblyBackend
from scripts.graduation.g1_training_live_session import verified_v2_robot
from unittest.mock import patch
from cloud_edge_robot_arm.research import native_collection_application as native_app
from scripts.graduation.g1_training_startup_transaction import TrainingStartupTarget
def reject(fn):
    try:fn()
    except (ValueError,RuntimeError) as e:return str(e)
    raise AssertionError('expected refusal')
out={};request=batch_request(tree,build['derivation'],batch)
if args.confirmed_request_sha256:verify_requested_scope(request,args.confirmed_request_sha256)
for slot in ("fit-a","fit-b"):
    prepared,p,c,recipe=request_for_slot(tree,build["derivation"],batch,slot)
    a=json.loads(prepared.handoff.allocation_bytes);f=p["fixed"]
    job=N(job_id="software-only-"+slot,manifest_id=c.protocol_sha256,reproducibility_hash=c.allocation_sha256,
          run_id=f["run_id"],scenario_id=f["scene_id"],seed=f["seed"],backend="MUJOCO")
    target=TrainingStartupTarget(f["run_id"],f["scene_id"],f["seed"],c.protocol_sha256,f["task_id"],f["plan_id"],c.allocation_sha256)
    assert target.worker_target(job)["job_id"]==job.job_id
    recipe["settings"]=dict(registered_training_slot=slot,registered_training_derivation=build["derivation"],
                            registered_training_optical_batch=batch,registered_training_execution_request=c.protocol_sha256,model_path=a["geometry"]["asset_path"])
    with tempfile.TemporaryDirectory() as tmp:
        def select(j=job,r=recipe):return NativeCollectionApplication.select_startup_resources(j,r,application_id="software-only",output=Path(tmp))
        prospective,linked,_=prospective_job(tree,recipe["settings"])
        assert linked.verify_job(job)["job_id"]==job.job_id and linked.measurement_sha256==prepared.measurement_sha256
        from datetime import datetime,UTC,timedelta
        now=datetime(2026,11,30,tzinfo=UTC)
        assert linked.compile_task(now,now+timedelta(seconds=120))==prepared.compile_task(now,now+timedelta(seconds=120))
        before_claim=reject(lambda:preflight_before_claim(recipe,Path(tmp)))
        res=select()
        assert type(res.backend) is RegisteredAssemblyBackend and res.backend._model is None
        assert c==res.commitments and res.compiler_role(recipe)==c.native_role and res.training_protocol==p
        stale=N(**{**vars(job),"manifest_id":sha(prepared.protocol_bytes)})
        foreign={**recipe,"assignments":[{**a["case"],"attempts":1}]}
        errors=dict(before_claim=before_claim,release=reject(lambda:res.require_execution_release(recipe)),stale_job=reject(lambda:select(stale)),
                    changed_case=reject(lambda:select(job,foreign)),missing_approval=reject(lambda:verify_requested_scope(request,None)),
                    changed_approval=reject(lambda:verify_requested_scope(request,'0'*64)))
        errors["native_v2_unowned"]=reject(lambda:verified_v2_robot(res.backend,"train",slot,None,None,None))
        base=Path(tmp)
        # First check the production constructor even when a trusted recipe-reader fixture supplied this case.
        with patch.object(native_app,"read_protocol",return_value={**recipe,"settings":{**recipe["settings"],"released_assignment":slot}}):
            errors["startup_before_directory"]=reject(lambda:NativeCollectionApplication.from_startup(base,assignment_id=slot,output=base/"unused"))
        assert not list(base.iterdir())
        # Feed the real unsigned request to the actual ordinary release reader.
        (base/"protocol.json").write_bytes(encode(p))
        try: NativeCollectionApplication.from_startup(base,assignment_id=slot,output=base/"unused")
        except (KeyError,ValueError,FileNotFoundError) as exc:errors["ordinary_publisher"]=str(exc)
        else:raise AssertionError("unsigned request accepted")
        assert {item.name for item in base.iterdir()}=={"protocol.json"}
    out[slot]=dict(proposal=p,resource_type=type(res.backend).__name__,initialized=False,errors=errors,
                   ledger_exists=Path(p["training_resource_ledger_directory"]).exists())
print(json.dumps(dict(request=request,request_sha256=sha(encode(request)),slots=out),indent=2,sort_keys=True))
