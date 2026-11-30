"""Pre-RESET compilation of a training measurement request. This module never grants a release."""
import hashlib
import json
from pathlib import Path

from scripts.graduation.dynamic_vision import digest as issued_digest
from scripts.graduation.g1_training_candidate import prepare_candidate
from scripts.graduation.g1_training_external_prepare import encode
from cloud_edge_robot_arm.research.training_contract_digests import bind_commitments
from cloud_edge_robot_arm.simulation.mujoco.training_stage_budget import CEILINGS, RESOURCES, TrainingStageBudget


def sha(data):
    return hashlib.sha256(data).hexdigest()


def stage_limits():
    limits = {stage: dict(zip(RESOURCES, row, strict=True)) for stage, row in CEILINGS.items()}
    total = {key:sum(row[key] for row in limits.values()) for key in RESOURCES}
    TrainingStageBudget(limits,total,120)
    return limits,total


def request_for_slot(tree, derivation, batch, slot):
    """Verify both issued layers and derive a separate unsigned, fixed execution proposal."""
    tree = Path(tree).resolve()
    parent = prepare_candidate(tree,derivation,slot)
    prepared = prepare_candidate(tree,derivation,slot,optical_batch_sha256=batch)
    prior, prior_alloc = map(json.loads,(parent.protocol_bytes,parent.handoff.allocation_bytes))
    optical, a = map(json.loads,(prepared.protocol_bytes,prepared.handoff.allocation_bytes))
    bind_commitments(parent.protocol_bytes,sha(parent.protocol_bytes),parent.handoff.allocation_bytes,
                     dict(role=prior["role"],assignments=[prior_alloc["case"]]))
    if (a["case"] != {**prior_alloc["case"], "attempts":0}
            or optical["proposal_sha256"] != issued_digest(prior_alloc["case"])
            or optical["parent_allocation_sha256"] != sha(parent.handoff.allocation_bytes)
            or optical["parent_protocol_sha256"] != sha(parent.protocol_bytes)
            or a["runtime_build_sha256"] != tree.parent.name or a["attempts_authorized"] != 0
            or a["dispatch_ready"] is not False):
        raise ValueError("training preparation parent or derived slot differs")
    stages,totals=stage_limits()
    recipe=dict(role=optical["role"],assignments=[a["case"]],geometry=a["geometry"],timeout_basis="physics_steps")
    protocol = {**optical, "schema":"g1.training.measurement-execution-request.v1",
                "optical_protocol_sha256":sha(prepared.protocol_bytes),"batch_sha256":batch,
                "issued_parent_batch_sha256":optical["batch_sha256"],
                "optical_measurement_sha256":prepared.measurement_sha256,
                "proposal_sha256":issued_digest(a["case"]),
                "requested_attempts":1,"requested_end":"first_near_15mm_plus_eight_or_first_refusal",
                "training_stage_limits":stages, "training_resource_limits":totals,
                "training_wall_seconds":120,"training_debit_mode":"stage_reserve_v2",
                "training_resource_ledger_directory":str(tree.parents[2]/"execution-ledger"/batch),
                "action_limits":{"MOVE_ABOVE":{"physics":960,"wall_ms":8000},
                                 "APPROACH":{"physics_including_window":1920,"wall_ms":8000,"reference_ms":10000}}}
    data=encode(protocol)
    commitments=bind_commitments(data,sha(data),prepared.handoff.allocation_bytes,recipe)
    return prepared,protocol,commitments,recipe


def batch_request(tree,derivation,batch):
    docs=[]
    for slot in ("fit-a","fit-b"):
        _,protocol,commitments,_=request_for_slot(tree,derivation,batch,slot)
        docs.append(dict(slot=slot,request_sha256=commitments.protocol_sha256,
                         allocation_sha256=commitments.allocation_sha256,measurement_sha256=protocol["optical_measurement_sha256"]))
    return dict(schema="g1.training.two-slot-request.v1",generation=Path(tree).resolve().parent.name,
                derivation=derivation,optical_batch=batch,slots=docs,requested_attempts=2,
                granted_attempts=0,dispatch_ready=False)


def verify_requested_scope(request, independently_approved_sha256):
    """Compare bytes with a separately supplied operator decision. Does not issue a job or permit."""
    if not independently_approved_sha256 or sha(encode(request)) != independently_approved_sha256:
        raise ValueError("no matching independently approved request digest")
    return independently_approved_sha256

def prospective_job(tree, settings):
    """Return proposed fixed job fields; never allocate an ID, lease, database or attempt."""
    from types import SimpleNamespace
    prepared, protocol, commitments, recipe = request_for_slot(
        tree,settings["registered_training_derivation"],settings["registered_training_optical_batch"],
        settings["registered_training_slot"])
    if commitments.protocol_sha256 != settings["registered_training_execution_request"]:
        raise ValueError("prospective job request digest differs")
    fixed = protocol["fixed"]
    job = SimpleNamespace(run_id=fixed["run_id"], scenario_id=fixed["scene_id"], seed=fixed["seed"],
                          backend="MUJOCO", manifest_id=commitments.protocol_sha256,
                          reproducibility_hash=commitments.allocation_sha256)
    from scripts.graduation.g1_training_task_factory import PreparedTrainingTask
    linked = PreparedTrainingTask(prepared.protocol_bytes, prepared.protocol_path, prepared.handoff,
                                  prepared.measurement_sha256, encode(protocol))
    return job, linked, recipe


def preflight_before_claim(recipe, output):
    """Use the original resource release decision before any database, claim or clock is opened."""
    from scripts.graduation import g1_dual_trials
    from cloud_edge_robot_arm.research.native_collection_resources import select_native_resources
    settings = recipe["settings"]
    if "registered_training_execution_request" not in settings:
        return None
    tree = Path(g1_dual_trials.__file__).resolve().parents[2]
    job, _, _ = prospective_job(tree,settings)
    resources = select_native_resources(job,recipe,application_id="pre-claim",output=output)
    resources.require_execution_release(recipe)
    return job
