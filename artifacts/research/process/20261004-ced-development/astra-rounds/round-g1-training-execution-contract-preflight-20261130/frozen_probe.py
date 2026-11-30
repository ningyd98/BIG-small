"""Read the published worker exactly as shipped, without a real job/attempt/backend initialization."""
import hashlib,json,os,sys,tempfile
from pathlib import Path
from types import SimpleNamespace as N
r=Path(__file__).resolve().parent
last=r.parent/"round-g1-training-external-optical-issuance-20261130"
b=json.loads((last/"build-final.json").read_bytes());idx=json.loads((last/"batch-final.json").read_bytes())
root=Path("experiments/results/g1-training-external-optical-issuance-20261130").resolve()
t=root/"builds"/b["generation"]/"runtime-source";rs=t/"artifacts/research/process/20261004-ced-development/astra-rounds"
sys.path[:0]=list(map(str,[t,t/"src",rs/"round-g1-training-visual-reference-update-20261130",rs/"round-g1-training-approach-dispatch-20261130",t/"training/site"]))
os.chdir(t)
from scripts.graduation.g1_training_candidate import prepare_candidate
from scripts.graduation.g1_training_startup_transaction import target_from_prepared
from scripts.graduation.g1_training_clearance_factory import clearance_sources
from cloud_edge_robot_arm.research.native_collection_application import NativeCollectionApplication
from cloud_edge_robot_arm.research.training_contract_digests import bind_commitments
from scripts.graduation.g1_dual_trials import RegisteredAssemblyBackend
from cloud_edge_robot_arm.simulation.mujoco.training_slot_meter import TrainingSlotMeter
import entry_v2
def stop(f):
    try:f()
    except (ValueError,RuntimeError,KeyError) as e:return str(e)
    raise AssertionError('unexpected acceptance')
out={}
for slot in ("fit-a","fit-b"):
    parent=prepare_candidate(t,b["derivation"],slot)
    child=prepare_candidate(t,b["derivation"],slot,optical_batch_sha256=idx["batch_sha256"])
    obj={}
    for name,x in (("issued_parent",parent),("external",child)):
        p=json.loads(x.protocol_bytes);a=json.loads(x.handoff.allocation_bytes);fixed=p["fixed"]
        job=N(job_id="software-fixture",run_id=fixed["run_id"],scenario_id=fixed["scene_id"],seed=fixed["seed"],backend="MUJOCO",
              manifest_id=hashlib.sha256(x.protocol_bytes).hexdigest(),reproducibility_hash=p["allocation_sha256"])
        recipe=dict(settings=dict(registered_training_slot=slot,registered_training_derivation=b["derivation"],registered_training_optical_batch=idx["batch_sha256"],model_path=a["geometry"]["asset_path"]),
                    role=p["role"],assignments=[a["case"]],geometry=a["geometry"],timeout_basis="physics_steps")
        with tempfile.TemporaryDirectory() as tmp:
            def select():return NativeCollectionApplication.select_startup_resources(job,recipe,application_id="isolated",output=Path(tmp))
            if name=="issued_parent":
                resources=select(); assert resources.backend._model is None
                obj[name]=dict(target=target_from_prepared(x).worker_target(job)["job_id"],release=stop(lambda:resources.require_execution_release(recipe)),
                               v2=stop(lambda:entry_v2.run_registered_approach(resources.backend,role="train",case=slot,episode_id=None,session=None,trace=None,read_exposure=None)))
            else:
                obj[name]=dict(target=stop(lambda:target_from_prepared(x)),verify_job=stop(lambda:x.verify_job(job)),
                               factory=stop(select),commitments=stop(lambda:bind_commitments(x.protocol_bytes,job.manifest_id,x.handoff.allocation_bytes,recipe)),
                               missing_meter_fields=[k for k in ("training_stage_limits","training_resource_limits","training_wall_seconds","training_debit_mode","training_resource_ledger_directory") if k not in p])
            assert list(Path(tmp).iterdir())==[]
    out[slot]=obj
print(json.dumps(out,indent=2))
