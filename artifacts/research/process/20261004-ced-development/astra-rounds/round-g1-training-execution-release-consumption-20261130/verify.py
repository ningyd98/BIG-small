"""Independent test authority, in-memory key, private test ledger; zero native calls."""
import copy
import multiprocessing as mp
import os
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cloud_edge_robot_arm.research import training_execution_release as rel
from cloud_edge_robot_arm.research.native_calibration_collection import canonical, digest, read_protocol
from cloud_edge_robot_arm.research.native_collection_resources import NativeResources
from cloud_edge_robot_arm.research.native_collection_application import NativeCollectionApplication as App
from cloud_edge_robot_arm.research.training_contract_digests import TrainingCommitments


def rejects(fn):
    try:
        fn()
    except (ValueError, FileExistsError, FileNotFoundError):
        return
    raise AssertionError("unexpected acceptance")


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    ledger = root / "ledger"
    ledger.mkdir(mode=0o700)
    key = Ed25519PrivateKey.generate()
    recipes = {}
    cfg = dict(domain="bigsmall/g1/development-training",starts_unix=int(time.time())-10,
               expires_unix=int(time.time())+300,slots={})
    for slot in ("fit-a","fit-b"):
        request = digest(["test-only",slot])
        recipe = dict(schema_version=rel.SCHEMA,role={"test":True},assignments=[{"slot":slot}],
                      budget=18,settings=dict(registered_training_slot=slot,released_assignment=slot,
                                              registered_training_execution_request=request))
        cfg["slots"][slot] = dict(request_sha256=request,recipe_sha256=digest(recipe),
                                  protocol_directory=str(root / slot),consumption_directory=str(ledger))
        recipes[slot] = recipe

    def seal(config, signer=key):
        payload = canonical(config)
        (root/"approved.json").write_bytes(payload)
        (root/"approved.sig").write_bytes(signer.sign(payload))

    seal(cfg)
    rejects(lambda:rel.issue(recipes["fit-a"]))
    with patch.object(rel,"_OPERATOR_PUBLIC_KEY",key.public_key().public_bytes_raw()), patch.object(rel,"_AUTHORITY",root):
        for recipe in recipes.values():
            path = rel.issue(recipe)
            assert read_protocol(path)==recipe
        a=recipes["fit-a"]
        rejects(lambda:rel.issue(dict(a,budget=19)))
        altered=copy.deepcopy(a)
        altered["settings"]["registered_training_slot"]="fit-b"
        rejects(lambda:rel.verify(altered))
        rejects(lambda:rel.verify(a,root/"copy"))
        for changed in (dict(cfg,expires_unix=0),dict(cfg,domain="foreign")):
            seal(changed)
            rejects(lambda:read_protocol(root/"fit-a"))
        seal(cfg,Ed25519PrivateKey.generate())
        rejects(lambda:read_protocol(root/"fit-a"))
        seal(cfg)

        def run_slot(slot):
            recipe=recipes[slot]
            # Replace native tree lookup only. Exercise the genuine role and release check.
            fields=TrainingCommitments(recipe["settings"]["registered_training_execution_request"],"test","test","test",digest(recipe["role"]),digest(recipe["assignments"][0]))
            def preflight(candidate,output):
                NativeResources(None,None,None,"test","test",{"training_resource_ledger_directory":str(ledger)},fields).require_execution_release(candidate)
            create = App._create
            def record(directory,assignment,output,registration):
                app = create(directory,assignment,output,registration)
                assert app.worker.repository is app.repository and (output/"runtime.db").is_file()
                NativeResources(None,None,None,"test","test",{"training_resource_ledger_directory":str(ledger)},fields,output).require_execution_release(registration)
                # Simulate a hard crash after the lowest non-device check.
                os._exit(42)
            with patch("scripts.graduation.g1_training_execution_contract.preflight_before_claim",preflight), patch.object(App,"_create",side_effect=record):
                try:App.from_startup(root/slot,assignment_id=slot,output=root/(slot+"-out"))
                except FileExistsError:os._exit(3)
                os._exit(7)
        for slot in recipes:
            procs=[mp.get_context("fork").Process(target=run_slot,args=(slot,)) for _ in range(3)]
            for p in procs:p.start()
            for p in procs:p.join(15)
            assert sorted(p.exitcode for p in procs)==[3,3,42]
            rejects(lambda:rel.consume(recipes[slot],root/"restart"))
            rejects(lambda:rel.verify_consumed(recipes[slot],root/"wrong-worker"))
print("PASS both slots: 1 consumed and 2 contenders refused per slot; crash replay, wrong output, scope, expiry, altered terms, unknown key, copied directory, unapproved production refused")
