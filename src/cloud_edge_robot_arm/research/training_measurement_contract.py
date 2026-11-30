"""Deterministic development measurement contract, derived from an immutable parent."""
from dataclasses import dataclass, asdict
import hashlib
import json

from cloud_edge_robot_arm.contracts import TaskContract


def descriptor(parent_bytes):
    parent = json.loads(parent_bytes)
    names = [s["skill"] for s in parent["contract_fields"]["steps"]]
    if parent["case"] not in ("fit-a","fit-b") or names != [
        "MOVE_ABOVE","APPROACH","GRASP","LIFT","MOVE_TO_REGION","PLACE","RELEASE","RETREAT"
    ] or any(s["timeout_ms"] != 8000 for s in parent["contract_fields"]["steps"][:2]):
        raise ValueError("foreign training measurement parent")
    rules = dict(schema="training.approach-measurement.v1",slot=parent["case"],
                parent_protocol_sha256=hashlib.sha256(parent_bytes).hexdigest(),
                allocation_sha256=parent["allocation_sha256"],task_id=parent["fixed"]["task_id"],
                stages=[dict(skill="MOVE_ABOVE",controller_ms=8000,outer_ms=8000,
                             physics_limit=960,finish="controller_return"),
                        dict(skill="APPROACH",controller_ms=10000,outer_ms=8000,
                             physics_limit=1920,finish="first_near_feedback_plus_eight")],
                near_m=.015,window_steps=8,dispatch_ready=False,
                terminal_evidence="same_episode_nine_rows_requires_independent_readback")
    fields = parent["contract_fields"].copy()
    fields.update(user_instruction="Measure the first near-target eight-step training window.",
                  completion_criteria=["robot_in_safe_pose"],
                  steps=[{**step, "metadata": {"training_measurement": rule}}
                         for step,rule in zip(fields["steps"][:2],rules["stages"],strict=True)])
    rules["child_contract_fields"] = fields
    return rules


def measurement_digest(value):
    encoded=json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
    return hashlib.sha256(encoded).hexdigest()


def compile_measurement(parent, parent_bytes, expected):
    rules=descriptor(parent_bytes)
    if measurement_digest(rules)!=expected or rules["task_id"]!=parent.task_id:
        raise ValueError("training measurement contract digest or identity differs")
    fields=parent.model_dump(mode="python")
    fields.update(rules["child_contract_fields"])
    fields["metadata"] = {**(fields.get("metadata") or {}),"measurement_sha256":expected}

    return TaskContract.model_validate(fields)


@dataclass(frozen=True)
class MeasurementReturn:
    measurement_sha256: str
    original_plan_sha256: str
    executed_step_sha256: str
    step_id: str
    skill: str
    dispatch_step: int
    controller_return_step: int
    terminal_step: int
    terminal_acquisition_id: str
    complete: bool = True
    reasons: tuple = ()
    schema_version: str = "training.measurement.return.v1"


def execute_measurement_step(*, live, contract, step, binding, check_active):
    """Keep the original recorder/SkillExecutor dispatch; never pad an acquisition."""
    from cloud_edge_robot_arm.simulation.mujoco.native_horizon import _sha
    app, prepared = live.robot._training_approach_context
    expected = prepared.measurement_sha256
    if not expected or expected != (contract.metadata or {}).get("measurement_sha256"):
        raise ValueError("measurement execution identity differs")
    rules=descriptor(prepared.protocol_bytes)
    if measurement_digest(rules)!=expected or not 0 <= live.next_index < 2:
        raise ValueError("foreign measurement parent or action index")
    rule=rules["stages"][live.next_index]
    if rule["skill"]!=step.skill.value or step.timeout_ms!=rule["outer_ms"]:
        raise ValueError("measurement action scope differs")
    meter=live.backend._training_slot_meter
    if meter.slot!=rules["slot"] or meter._measurement_timeout is None:
        raise ValueError("measurement slot or action deadline missing")
    check_active()
    meter.check()
    start=live.backend.total_physics_steps
    recorder, backend = live.recorder, live.backend
    if (recorder.backend is not backend or recorder.executor is not live.executor
            or live.executor._robot is not live.robot or live.robot._backend is not backend
            or recorder._original is not live.original or backend._execution_guard is None
            or backend._execution_guard_closed or not backend._step_capture_active
            or backend._config.physics_dt_s != 1 / 240):
        raise RuntimeError("same guarded recorder, executor and registered sampling grid required")
    owned = live.registered_execution
    if (owned["pre_capture"] != recorder.current_capture()
            or owned["dispatch_step"] != start or owned["binding_sha256"] != binding.digest()
            or owned["index"] != live.next_index or owned["original_sha256"] != live.original.digest()):
        raise RuntimeError("original measurement PRE span differs")
    result=live.recorder.execute_attempt(contract=contract,step=step,attempt=1,grounding=binding)
    meter.check()
    check_active()
    end=live.backend.total_physics_steps
    if (not result.success or result.action_result is None or
        (result.task_id,result.step_id,result.skill,result.attempt)!=(contract.task_id,step.step_id,rule["skill"],1)
        or not 0 <= end-start <= rule["physics_limit"]):
        raise RuntimeError("measurement controller refused, mismatched or exceeded its limit")
    if step.skill.value=="APPROACH":
        meter.reject("bounded APPROACH returned without terminal window disposition")
    before=tuple(live.recorder.allocated_acquisition_ids)
    live.recorder.capture()
    check_active()
    meter.check()
    after=tuple(live.recorder.allocated_acquisition_ids)
    if after[:-1]!=before or len(after)!=len(before)+1 or live.backend.total_physics_steps!=end:
        raise RuntimeError("measurement POST capture changed the return boundary")
    receipt=MeasurementReturn(expected,live.original.digest(),_sha(step.model_dump(mode="json")),
                              step.step_id,step.skill.value,start,end,end,after[-1])
    live.recorder._write_original("training-move-above-return.json",asdict(receipt))
    return receipt
