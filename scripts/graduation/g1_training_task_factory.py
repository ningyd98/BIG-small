"""Consumer-side reconstruction of native V2 task types from an issued JSON recipe."""
import json
from dataclasses import dataclass, replace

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
    measurement_sha256: str | None = None
    execution_protocol_bytes: bytes | None = None

    @property
    def job_protocol_bytes(self):
        return self.protocol_bytes if self.execution_protocol_bytes is None else self.execution_protocol_bytes

    def for_measurement(self, expected_sha):
        from cloud_edge_robot_arm.research.training_measurement_contract import descriptor, measurement_digest
        if expected_sha != measurement_digest(descriptor(self.protocol_bytes)):
            raise ValueError("training measurement contract digest differs")
        return replace(self, measurement_sha256=expected_sha)

    def prepare_scene(self, job):
        """Resolve the registered scene without constructing or resetting a backend."""
        from cloud_edge_robot_arm.contracts import Pose
        from cloud_edge_robot_arm.simulation.models import PhysicalScenarioConfig

        self.verify_job(job)
        fixed = json.loads(self.protocol_bytes)["fixed"]
        x, y, z = fixed["reset_fixture_center_m"]
        return PhysicalScenarioConfig(scenario_id=fixed["scene_id"], seed=fixed["seed"],
            object_pose=Pose(x=x, y=y, z=z), object_yaw_rad=fixed["yaw_rad"],
            object_mass_kg=fixed["physical_object_mass_kg"])

    def verify_job(self, job):
        from scripts.graduation.g1_training_startup_transaction import target_from_prepared
        return target_from_prepared(self).worker_target(job)

    def borrow_owner(self, app, *, issuer_template, placement_registration):
        from scripts.graduation.g1_training_verified_owner import borrow_registered_owner
        return borrow_registered_owner(self, app, issuer_template=issuer_template,
                                      placement_registration=placement_registration)

    def verify_current_signing_source(self, app):
        from scripts.graduation.g1_training_signing_source import verify_native_source
        return verify_native_source(self, app)

    def compile_task(self,issued_at,deadline_at):
        parent = compile_registered_task(json.loads(self.protocol_bytes),issued_at,deadline_at)
        if self.measurement_sha256 is None:
            return parent
        from cloud_edge_robot_arm.research.training_measurement_contract import compile_measurement
        return compile_measurement(parent,self.protocol_bytes,self.measurement_sha256)


def from_training_startup(repo,**identity):
    from scripts.graduation.g1_training_startup_protocol import from_training_startup as verify_issuance
    verified=verify_issuance(repo,**identity)
    return PreparedTrainingTask(verified.protocol_bytes,verified.protocol_path,verified.handoff)
