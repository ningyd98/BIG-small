"""Isolated worker-side allocation read; invoked by the owned handoff adapter."""
import hashlib
import json
import os
import sys
from pathlib import Path


def main():
    tree=Path.cwd().resolve()
    request=json.load(sys.stdin)
    assert sys.flags.isolated and sys.flags.no_site
    generation=tree.parent.name
    if tree.name!="runtime-source" or generation!=request["generation"]:
        raise ValueError("foreign worker runtime")
    if request["label"]!="train-supervised-fit" or request["case"] not in ("fit-a","fit-b"):
        raise ValueError("foreign training assignment")
    private=tree.parents[2]
    folder=private/"batches"/request["label"]
    real_paths=[private/"registration.json",folder/"allocation.json",folder/request["case"]/"allocation.json"]
    objects=[]
    for path,key in zip(real_paths,("registration","batch_sha","case_sha"),strict=True):
        data=path.read_bytes()
        if hashlib.sha256(data).hexdigest()!=request[key]:
            raise ValueError("worker-side source changed: "+key)
        objects.append(json.loads(data))
    owner,batch,allocation=objects
    slot,=[r for r in owner["slots"] if r["id"]==request["case"]]
    row,=[r for r in batch["cases"] if r["id"]==request["case"]]
    if (row["allocation_sha256"]!=request["case_sha"] or allocation["case"]["claim_scope"]!="training"
            or allocation["case"]["visual_seed"]!=slot["seed"] or row["slot"]!=slot["slot"]
            or batch["registration_sha256"]!=request["registration"]
            or allocation["runtime_build_sha256"]!=generation):
        raise ValueError("worker-side allocation identity differs")
    rounds=tree/"artifacts/research/process/20261004-ced-development/astra-rounds"
    site=Path(sys.executable).absolute().parent.parent/"lib/python3.12/site-packages"
    sys.path[:0]=[str(tree),str(tree/"src"),str(rounds/"round-g1-training-visual-reference-update-20261130"),
                  str(rounds/"round-g1-training-approach-dispatch-20261130"),str(tree/"training/site"),str(site)]
    os.environ["MUJOCO_GL"]="disable"
    import entry_v2
    from scripts.graduation import g1_complete_worker, g1_dual_asset
    from cloud_edge_robot_arm.research import native_collection_application
    from cloud_edge_robot_arm.edge.runtime import skill_executor
    from scripts.graduation.perception_io import pinned,sha
    lock=pinned(tree/"runtime-build.json",generation)
    for role,module in [("executor",skill_executor),("native_guard_owner",native_collection_application),
                        ("training_entry",entry_v2),("rgbd_worker",g1_complete_worker),("rig",g1_dual_asset)]:
        rel=allocation["runtime_source_roles"][role]
        path=Path(module.__file__).resolve()
        if (path!=tree/rel or sha(path)!=allocation["sources_sha256"][rel]
                or sha(path)!=lock["runtime_files_sha256"][rel]):
            raise ValueError("worker-side imported source differs: "+role)
    cal=pinned(tree/"training/calibration/manifest.json",request["calibration"])
    g1_dual_asset.validate_geometry(allocation["geometry"])
    if (allocation["calibration_sha256"]!=request["calibration"] or cal["primary_camera"]!=allocation["geometry"]["camera"]
            or cal["asset_sha256"]!=g1_dual_asset.ASSET_SHA):
        raise ValueError("worker-side calibrated rig differs")
    print(json.dumps(dict(case=request["case"],allocation_sha256=request["case_sha"],runtime=generation,
                          sensor_or_backend_created=False),sort_keys=True))


if __name__=="__main__":
    main()
