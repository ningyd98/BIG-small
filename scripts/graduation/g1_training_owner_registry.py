"""Non-consuming owner registration for the two reused, supervised training placements."""
import hashlib
import json
import math
import os
import tempfile
from pathlib import Path

from scripts.graduation.g1_complete_trials import require, select_slots
from scripts.graduation.g1_formal_runtime import check_tree
from scripts.graduation.perception_io import pinned, sha

ROUNDS = Path("artifacts/research/process/20261004-ced-development/astra-rounds")
PLAN = ROUNDS / "round-g1-training-owner-registration-20261130/plan.json"
PLAN_SHA = "6aa77bd0e6edffe57a506c55dbb9c126354500f81464433465eb2a97550481f6"
PRIVATE = Path("experiments/results/g1-training-unified-runtime-20261130")
DRAFT = ROUNDS / "round-g1-training-optical-preregistration-20261130/preregistration.json"
ORIGINAL = ROUNDS / "round-g1-skill-handoff-20261125/handoff-physics-preregistration.json"
INVENTORY = ROUNDS / "round-g1-training-unified-runtime-20261130/runtime-inventory.json"
LABEL = "train-supervised-fit"
ORDER = ("fit-a", "fit-b")


def _canonical(record):
    return (json.dumps(record, ensure_ascii=False, sort_keys=True, allow_nan=False, indent=2)
            + "\n").encode()


def _slots(draft, original):
    cases = draft["cases"]
    require(tuple(c["case"] for c in cases) == ORDER, "missing, duplicate or unordered training case")
    slots = []
    for ordinal, case in enumerate(cases, 1):
        name = case["case"]
        historical = original["fresh_poses"][name]
        require(case["scope"] == original["roles"][name] == "train", "wrong training role")
        require(case["visual_seed"] == historical["seed"] and
                case["reset_fixture_center_m"] == historical["object_center_m"] and
                case["yaw_rad"] == math.radians(historical["yaw_deg"]), "historical placement differs")
        slots.append(dict(id=name, slot=ordinal, scope="training", seed=case["visual_seed"],
                          reset_fixture_center_m=case["reset_fixture_center_m"], yaw_rad=case["yaw_rad"],
                          view=case["view"], arm=case["arm"], physical_object_mass_kg=case["mass_kg"],
                          supervised_endpoint_m=case["endpoint_m"]))
    require(len({s["seed"] for s in slots}) == len(slots), "duplicate training seed")
    return slots


def _registration(repo, generation):
    plan = pinned(repo / PLAN, PLAN_SHA)
    hashes = plan["inputs"]
    require(generation == hashes[str(INVENTORY)], "unregistered training generation")
    private = repo / PRIVATE
    tree = private / "builds" / generation / "runtime-source"
    lock = pinned(tree / "runtime-build.json", generation)
    require(lock["schema"] == "g1.training.prepare-only-runtime.v1" and
            lock["dispatch_ready"] is False and lock["issued_allocation"] is None, "foreign runtime scope")
    inventory = lock["runtime_files_sha256"]
    check_tree(tree, inventory)
    draft = pinned(tree / DRAFT, hashes[str(DRAFT)])
    original = pinned(repo / ORIGINAL, hashes[str(ORIGINAL)])
    cal = tree / "training/calibration/manifest.json"
    calibration = pinned(cal, draft["calibration_manifest_sha256"])
    geo = draft["geometry"]
    require(calibration["primary_camera"] == geo["camera"] and
            sha(tree / geo["asset_path"]) == calibration["asset_sha256"] ==
            geo["development_dual"]["scene_asset_sha256"], "registered camera or assembly differs")
    slots = _slots(draft, original)
    return dict(schema="g1.training.owner-registration.v1", training_label=LABEL,
                registration_plan_sha256=PLAN_SHA, runtime_build_sha256=generation,
                original_registration_sha256=hashes[str(ORIGINAL)], preregistration_sha256=hashes[str(DRAFT)],
                calibration_sha256=sha(cal), asset_sha256=calibration["asset_sha256"],
                camera_sha256=geo["development_dual"]["camera_sha256"], marker_family=geo["marker_family"],
                slots=slots, historical_training_reuse=True)


def _publish(path, payload):
    """Publish complete bytes once; an equal retry must never replace the original inode."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".registration-", delete=False) as tmp:
        staged = Path(tmp.name)
        try:
            tmp.write(payload)
            tmp.flush()
            os.fsync(tmp.fileno())
            try:
                os.link(staged, path)
            except FileExistsError:
                require(not path.is_symlink() and path.read_bytes() == payload,
                        "existing training registration differs")
            directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
        finally:
            staged.unlink(missing_ok=True)


def register_owner(repo, generation):
    payload = _canonical(_registration(repo, generation))
    _publish(repo / PRIVATE / "registration.json", payload)
    return hashlib.sha256(payload).hexdigest()


def read_registered_slot(repo, *, generation, registration_sha256, label, case_id):
    """Authoritative owner lookup for future training preparation, without reserving a slot."""
    require(label == LABEL and case_id in ORDER, "unregistered training label or case")
    expected = _canonical(_registration(repo, generation))
    path = repo / PRIVATE / "registration.json"
    require(not path.is_symlink(), "foreign registration path")
    payload = path.read_bytes()
    require(hashlib.sha256(payload).hexdigest() == registration_sha256 and payload == expected,
            "unverified training owner registration")
    registration = json.loads(payload)
    rows = select_slots(registration, label)
    return next(row for row in rows if row["id"] == case_id)
