"""Independently inspect the same runtime and the ordinary recipe factory."""
import sys,json
from pathlib import Path
r=Path(__file__).resolve().parent
build=json.loads((r/"build.json").read_bytes())
tree=Path("experiments/results/g1-training-execution-schema-worker-20261130/builds").resolve()/build["generation"]/"runtime-source"
sys.path[:0]=[str(tree),str(tree/"src"),str(tree/"training/site")]
from cloud_edge_robot_arm.research import native_calibration_collection as nc
from cloud_edge_robot_arm.research.native_collection_resources import select_native_resources
from scripts.graduation.g1_training_execution_contract import prospective_job,request_for_slot
batch=json.loads((r/"batch.json").read_bytes())["batch_sha256"]
for slot in ("fit-a","fit-b"):
    task,p,c,base=request_for_slot(tree,build["derivation"],batch,slot)
    settings=dict(task_timeout_s=120,registered_training_slot=slot,registered_training_derivation=build["derivation"],
                  registered_training_optical_batch=batch,registered_training_execution_request=c.protocol_sha256,
                  model_path=base["geometry"]["asset_path"],training_measurement_sha256=task.measurement_sha256)
    job,_,_=prospective_job(tree,settings)
    recipe=dict(base,settings=settings,actions=nc.action_horizons(use_v2=True)[:2],schema_version=nc.TRAINING_MEASUREMENT_SCHEMA)
    for field,changed in (("deadline",dict(recipe,settings=dict(settings,task_timeout_s=121))),
                          ("grasp",dict(recipe,actions=nc.action_horizons(use_v2=True)[:3])),
                          ("measurement",dict(recipe,settings=dict(settings,training_measurement_sha256="0"*64)))):
        try:select_native_resources(job,changed,application_id="pre-claim",output=Path("."))
        except ValueError as exc:assert "training measurement actions" in str(exc);print(slot,field,str(exc))
        else:raise AssertionError(field)
try:
    template=nc._registered_collection_protocol_v2()
except (ValueError,FileNotFoundError) as exc:
    print("ordinary eight-action template:",str(exc).replace(str(tree),"runtime-source"))
else:
    print("ordinary template:",template["settings"]["model_path"],template["settings"]["task_timeout_s"])
