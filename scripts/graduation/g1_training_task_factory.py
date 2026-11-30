"""Consumer-side reconstruction of native V2 task types from an issued JSON recipe."""
import json
from dataclasses import dataclass

from pydantic_core import to_jsonable_python

from cloud_edge_robot_arm.contracts import TaskContract
from cloud_edge_robot_arm.research.native_calibration_collection import action_horizons
from cloud_edge_robot_arm.research.native_collection_task_parameters import collection_task_parameters_v2


def compile_registered_task(protocol, issued_at, deadline_at):
    fields=collection_task_parameters_v2(action_horizons(use_v2=True),use_physics_timeout=True)
    if to_jsonable_python(fields)!=protocol["contract_fields"]:
        raise ValueError("runtime V2 horizon differs from issued startup protocol")
    return TaskContract(task_id=protocol["fixed"]["task_id"],timestamp=issued_at,
                        issued_at=issued_at,valid_until=deadline_at,**fields)


@dataclass(frozen=True)
class PreparedTrainingTask:
    protocol_bytes: bytes
    protocol_path: object
    handoff: object

    def verify_current_signing_source(self, app):
        from scripts.graduation.g1_training_signing_source import verify_native_source
        return verify_native_source(self, app)

    def compile_task(self,issued_at,deadline_at):
        return compile_registered_task(json.loads(self.protocol_bytes),issued_at,deadline_at)


def from_training_startup(repo,**identity):
    from scripts.graduation.g1_training_startup_protocol import from_training_startup as verify_issuance
    verified=verify_issuance(repo,**identity)
    return PreparedTrainingTask(verified.protocol_bytes,verified.protocol_path,verified.handoff)
