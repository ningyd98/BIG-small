"""Exercise real startup to QUEUED only in a disposable copy with a test-only authority."""
import json,os,shutil,sys,tempfile,time
from pathlib import Path
from unittest.mock import patch
r=Path(__file__).resolve().parent
private=Path("experiments/results/g1-training-execution-schema-worker-20261130").resolve()
build=json.loads((r/"build.json").read_bytes())
batch=json.loads((r/"batch.json").read_bytes())["batch_sha256"]
with tempfile.TemporaryDirectory(dir=private.parent) as tmp:
    tmp=Path(tmp)
    for name in ("builds","derivations","optical-preparations"):
        shutil.copytree(private/name,tmp/name,copy_function=os.link)
    tree=tmp/"builds"/build["generation"]/"runtime-source"
    sys.path[:0]=[str(tree),str(tree/"src"),str(tree/"training/site")]
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.bindings import _rust
    from cloud_edge_robot_arm.research import native_calibration_collection as nc, training_execution_release as rel
    from cloud_edge_robot_arm.research.native_collection_application import NativeCollectionApplication as App
    from scripts.graduation.g1_training_execution_contract import request_for_slot
    from cloud_edge_robot_arm.research.training_measurement_contract import descriptor
    assert Path(_rust.__file__).is_relative_to(tree)
    assert rel._OPERATOR_PUBLIC_KEY is None and rel.SCHEMA in nc.REGISTERED_V2_STEP_SCHEMAS
    assert nc.PHYSICS_WINDOW_SCHEMAS=={nc.REGISTERED_TEACHER_V10_SCHEMA,rel.SCHEMA}
    assert nc.REGISTERED_TEACHER_SCHEMA not in nc.PHYSICS_WINDOW_SCHEMAS
    authority=tmp/"authority";authority.mkdir()
    key=Ed25519PrivateKey.generate()
    rows={};recipes={}
    parent_settings=nc._registered_collection_protocol_v2()["settings"]
    generic_sources=nc.source_inventory()
    for slot in ("fit-a","fit-b"):
        task,p,c,recipe=request_for_slot(tree,build["derivation"],batch,slot)
        ledger=Path(p["training_resource_ledger_directory"])
        ledger.mkdir(parents=True,mode=0o700,exist_ok=True)
        settings=dict(registered_training_slot=slot,released_assignment=slot,registered_training_derivation=build["derivation"],
                      registered_training_optical_batch=batch,registered_training_execution_request=c.protocol_sha256,
                      model_path=p["backend"]["asset_path"] if "asset_path" in p["backend"] else recipe["geometry"]["asset_path"],
                      rss_bytes=parent_settings["rss_bytes"],free_disk_min_bytes=parent_settings["free_disk_min_bytes"],task_timeout_s=120,training_measurement_sha256=task.measurement_sha256)
        recipes[slot]=dict(recipe,physical_budget=p["training_resource_limits"]["physics"],source_hashes=generic_sources,actions=nc.action_horizons(use_v2=True)[:2],schema_version=rel.SCHEMA,source_generation=build["generation"],settings=settings)
        rows[slot]=dict(recipe_sha256=nc.digest(recipes[slot]),request_sha256=c.protocol_sha256,
                        protocol_directory=str(tmp/"issued"/slot),consumption_directory=str(ledger))
        stages=descriptor(task.protocol_bytes)["stages"]
        assert [s["physics_limit"] for s in stages]==[960,1920] and all(s["outer_ms"]==8000 for s in stages)
    cfg=dict(domain="bigsmall/g1/development-training",starts_unix=int(time.time())-30,expires_unix=int(time.time())+600,slots=rows)
    payload=nc.canonical(cfg)
    (authority/"approved.json").write_bytes(payload);(authority/"approved.sig").write_bytes(key.sign(payload))
    try:rel.issue(recipes["fit-a"])
    except ValueError as error:assert "no registered" in str(error)
    else:raise AssertionError("production accepted fixture")
    with patch.object(rel,"_OPERATOR_PUBLIC_KEY",key.public_key().public_bytes_raw()),patch.object(rel,"_AUTHORITY",authority):
        for slot,recipe in recipes.items():
            directory=rel.issue(recipe)
            assert nc.canonical(nc.read_protocol(directory))==nc.canonical(recipe)
            app=App.from_startup(directory,assignment_id=slot,output=tmp/"outputs"/slot)
            job=app.prepare_once()
            assert job.status.value=="QUEUED" and job.max_attempts==1 and job.timeout_seconds==120
            assert job.manifest_id==rows[slot]["request_sha256"]
            from scripts.graduation.g1_dual_trials import RegisteredAssemblyBackend
            from cloud_edge_robot_arm.research.native_collection_application import _live
            live=_live(app)
            with patch.object(RegisteredAssemblyBackend,"initialize",side_effect=AssertionError("recording stop: no device")) as native:
                try:app.execute_once()
                except Exception:pass
                attempted=native.called
            assert attempted and live.failures[0]["phase"]=="backend_initialization"
            assert live.entered, "did not reach real worker"
            print(slot,"device call intercepted",attempted,"first worker error",live.failures[0]["phase"],live.failures[0]["error"][:170],flush=True)
            print(slot,job.status.value,"two actions, 120s, same-tree crypto, isolated SQLite; no device initialization")
