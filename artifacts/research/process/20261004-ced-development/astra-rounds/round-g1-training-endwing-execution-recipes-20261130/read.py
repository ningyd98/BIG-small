import json,sys
from pathlib import Path
r=Path(__file__).resolve().parent
root=Path("experiments/results/g1-training-endwing-execution-recipes-20261130").resolve()
build=json.loads((r/"build.json").read_bytes());batch=json.loads((r/"batch.json").read_bytes())["batch_sha256"]
tree=root/"builds"/build["generation"]/"runtime-source"
sys.path[:0]=[str(tree),str(tree/"src"),str(tree/"training/site")]
from scripts.graduation.g1_training_endwing_recipe import compile_recipe
from cloud_edge_robot_arm.research import native_calibration_collection as nc
from cloud_edge_robot_arm.research.native_collection_application import _check_protocol_sources
from cloud_edge_robot_arm.research.native_collection_resources import select_native_resources
from scripts.graduation.g1_training_execution_contract import prospective_job
for slot in ("fit-a","fit-b"):
    recipe=compile_recipe(tree,build["derivation"],batch,slot)
    data=nc.canonical(recipe)
    file=r/(slot+".json")
    if sys.argv[1]=="emit":
        with file.open("xb") as out:out.write(data)
    else:assert file.read_bytes()==data
    _check_protocol_sources(recipe)
    job,_,_=prospective_job(tree,recipe["settings"])
    resource=select_native_resources(job,recipe,application_id="pre-claim",output=root)
    assert resource.backend._model is None
    other="fit-b" if slot=="fit-a" else "fit-a"
    swapped=compile_recipe(tree,build["derivation"],batch,other)
    try:select_native_resources(job,swapped,application_id="pre-claim",output=root)
    except ValueError:pass
    else:raise AssertionError("crossed slot job")
    for field,value in (("marker_family","side_y_plus_id7_75mm_r593"),("source_hashes",{}),
                        ("calibration_sha256","0"*64),("assignments",[]),("settings",dict(recipe["settings"],task_timeout_s=1800)),("release_reference",{})):
        try:select_native_resources(job,dict(recipe,**{field:value}),application_id="pre-claim",output=root)
        except ValueError:pass
        else:raise AssertionError(field)
    print(slot,nc.digest(recipe),recipe["marker_family"],len(recipe["source_hashes"]),flush=True)
