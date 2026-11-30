"""Publish and resolve immutable allocations in the non-consuming training namespace."""
import ctypes
import errno
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

from scripts.graduation import g1_training_owner_registry as registry
from scripts.graduation.g1_complete_trials import construct_case, require
from scripts.graduation.perception_io import pinned, sha

PLAN = registry.ROUNDS / "round-g1-training-owner-issue-20261130/plan.json"
PLAN_SHA = "ccd8fe5303ec566fb3e93228e96c9c55c2d0b35b9f98b9c395788e356764be4b"
LABEL = registry.LABEL
ROUNDS = registry.ROUNDS
SOURCE_PATHS = {
    "executor": "src/cloud_edge_robot_arm/edge/runtime/skill_executor.py",
    "native_guard_owner": "src/cloud_edge_robot_arm/research/native_collection_application.py",
    "native_guard_boundary": "src/cloud_edge_robot_arm/simulation/mujoco/backend.py",
    "visual_servo": "src/cloud_edge_robot_arm/simulation/mujoco/visual_servo.py",
    "skill_robot": "src/cloud_edge_robot_arm/simulation/mujoco/skill_robot.py",
    "rgbd_worker": "scripts/graduation/g1_complete_worker.py",
    "rgbd_clearance": "scripts/graduation/g1_complete_cv_clearance.py",
    "rig": "scripts/graduation/g1_dual_asset.py",
    "training_entry": str(ROUNDS / "round-g1-training-visual-reference-update-20261130/entry_v2.py"),
}


def encoded(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def _materials(repo, generation, registration, label, calibration):
    require(label == LABEL, "unregistered training label")
    plan = pinned(repo / PLAN, PLAN_SHA)
    require(registration == plan["inputs"][str(registry.PRIVATE/"registration.json")], "wrong owner digest")
    slots = [registry.read_registered_slot(repo, generation=generation, registration_sha256=registration,
             label=label, case_id=name) for name in registry.ORDER]
    private = repo / registry.PRIVATE
    tree = private / "builds" / generation / "runtime-source"
    lock = pinned(tree/"runtime-build.json", generation)
    owner = pinned(private/"registration.json", registration)
    draft = pinned(tree/registry.DRAFT, owner["preregistration_sha256"])
    cal = tree/"training/calibration"
    require(calibration == owner["calibration_sha256"] == sha(cal/"manifest.json"), "wrong training calibration")
    geo = draft["geometry"]
    asset = SimpleNamespace(FAMILY=geo["marker_family"], ASSET_PATH=geo["asset_path"],
                            ASSET_SHA=owner["asset_sha256"], BODY_MASS_KG=slots[0]["physical_object_mass_kg"])
    inventory = lock["runtime_files_sha256"]
    sources = {k:inventory[k] for k in SOURCE_PATHS.values()}
    template = {"case":{"physics_dt_s":"1/240","hardware_actions":0}}
    common = dict(scope="training", registration_sha256=registration, runtime_build_sha256=generation,
                  calibration_sha256=calibration, calibration_directory="training/calibration",
                  plan_sha256=PLAN_SHA, runtime_source_roles=SOURCE_PATHS,
                  runtime_source_inventory_sha256=generation)
    files = {}
    rows = []
    for slot in slots:
        require(slot["physical_object_mass_kg"]==asset.BODY_MASS_KG, "inconsistent registered assembly")
        row, allocation = construct_case(template,slot,slot=slot["slot"],release=label,asset=asset,
            common=common,baseline=plan["baseline"],geometry=geo,full=sources,
            component_digest=digest(json.dumps(sources,sort_keys=True,separators=(",",":")).encode()),
            template_digest=digest(encoded(template)))
        allocation["schema"]="g1.training.owner-case.v1"
        path = slot["id"]+"/allocation.json"
        files[path] = encoded(allocation)
        rows.append(dict(row,allocation_file=path,allocation_sha256=digest(files[path])))
    batch = dict(common,schema="g1.training.owner-batch.v1", label=label,cases=rows,
                 attempts_per_slot=1,hardware_actions=0,formal_claims=0)
    files["allocation.json"]=encoded(batch)
    return tree,files


def _fsync_dir(path):
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _same_files(folder,files):
    require(folder.is_dir() and not folder.is_symlink(), "foreign training batch directory")
    for name,expected in files.items():
        p=folder/name
        require(not p.parent.is_symlink() and not p.is_symlink() and p.is_file()
                and p.read_bytes()==expected, "conflicting training allocation: "+name)


def _publish(folder,files):
    folder.parent.mkdir(parents=True,exist_ok=True)
    rename=ctypes.CDLL(None,use_errno=True).renameat2
    with tempfile.TemporaryDirectory(prefix=".issue-",dir=folder.parent) as tmp:
        stage=Path(tmp)/"batch"
        stage.mkdir()
        for name,data in files.items():
            p=stage/name
            p.parent.mkdir(exist_ok=True)
            with p.open("xb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            _fsync_dir(p.parent)
        _fsync_dir(stage)
        if rename(-100,os.fsencode(stage),-100,os.fsencode(folder),1)!=0:  # Linux RENAME_NOREPLACE
            code=ctypes.get_errno()
            if code!=errno.EEXIST:
                raise OSError(code,os.strerror(code))
            _same_files(folder,files)
        _fsync_dir(folder.parent)


def issue_training(repo, generation, registration, label, calibration):
    _,files=_materials(repo,generation,registration,label,calibration)
    folder=repo/registry.PRIVATE/"batches"/label
    _publish(folder,files)
    _same_files(folder,files)
    return digest(files["allocation.json"])


@dataclass(frozen=True)
class PreparedTrainingHandoff:
    runtime_root: Path
    allocation_path: Path
    allocation_bytes: bytes
    batch_sha256: str
    registration_sha256: str

    def receipt(self):
        doc=json.loads(self.allocation_bytes)
        return dict(case=doc["case"]["id"],slot=doc["case"]["slot"],seed=doc["case"]["visual_seed"],
                    scene_id=doc["case"]["scene_id"],generation=doc["runtime_build_sha256"],
                    calibration_sha256=doc["calibration_sha256"],allocation_sha256=digest(self.allocation_bytes),
                    batch_sha256=self.batch_sha256,registration_sha256=self.registration_sha256,
                    source_roles=doc["runtime_source_roles"],installed_execution_guard=None,
                    reset_episode=None,exposure=None,attempt_reserved=False)


def prepare_worker(repo, *, generation, registration, label, calibration, batch_sha, case_id, case_sha):
    """Resolve only authentic owned bytes. No lease, claim, backend, or frame is created."""
    require(case_id in registry.ORDER,"foreign worker slot")
    tree,files=_materials(repo,generation,registration,label,calibration)
    folder=repo/registry.PRIVATE/"batches"/label
    _same_files(folder,files)
    batch=pinned(folder/"allocation.json",batch_sha)
    row,=[r for r in batch["cases"] if r["id"]==case_id]
    require(row["allocation_sha256"]==case_sha, "wrong worker allocation identity")
    path=folder/row["allocation_file"]
    payload=path.read_bytes()
    require(digest(payload)==case_sha and payload==files[row["allocation_file"]],"allocation changed during handoff")
    require(not any((folder/case_id/p).exists() for p in ("attempt.json","instance")),
            "slot has an attempt or instance; non-consuming handoff closed")
    request=dict(generation=generation,registration=registration,label=label,calibration=calibration,
                 batch_sha=batch_sha,case=case_id,case_sha=case_sha)
    verifier=Path(__file__).with_name("g1_training_worker_preflight.py").resolve()
    worker=subprocess.run([sys.executable,"-I","-S","-B",str(verifier)],cwd=tree,input=json.dumps(request),
                          text=True,capture_output=True)
    if worker.returncode!=0:
        raise ValueError("isolated worker preflight failed: "+worker.stderr.strip())
    require(json.loads(worker.stdout)==dict(case=case_id,allocation_sha256=case_sha,runtime=generation,
                                             sensor_or_backend_created=False),"wrong worker receipt")
    return PreparedTrainingHandoff(tree,path,payload,batch_sha,registration)
