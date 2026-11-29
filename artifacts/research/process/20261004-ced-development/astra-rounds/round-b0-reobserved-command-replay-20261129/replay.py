"""Re-evaluate the archived route using original frame clocks and exact owner inputs."""
from dataclasses import replace
from datetime import datetime
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

from cloud_edge_robot_arm.contracts import RobotState
from cloud_edge_robot_arm.contracts.models import ExecutionCheckpoint
from cloud_edge_robot_arm.edge.evidence.conditions import OnlineEvidenceSnapshot
from cloud_edge_robot_arm.edge.evidence.validator import validate_evidence
from cloud_edge_robot_arm.repositories.event_autonomy.visual_owner import original_from_payload
from cloud_edge_robot_arm.vision.action_evidence import native_action_contract
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from cloud_edge_robot_arm.vision.owner_registration import (
    DeterministicGroundingPolicy, GroundingFrameInputs, _resolved_parameters, bind_step_grounding,
)
from cloud_edge_robot_arm.vision.top_grasp import resolve_top_grasp
from cloud_edge_robot_arm.vision.tracking import OpenCVTargetTracker

here = Path(__file__).resolve().parent
pins = json.loads((here/"plan.json").read_bytes())["inputs"]
for filename, expected in pins.items():
    assert hashlib.sha256(Path(filename).read_bytes()).hexdigest() == expected, filename

def read(suffix):
    name, = [p for p in pins if p.endswith("/" + suffix)]
    return json.loads(Path(name).read_bytes())

gates = [r["source_record"] for r in read("clock.json")["routes"]]
obs1, obs2 = [RGBDObservation.model_validate(r["input"]["online"]["observation"]) for r in gates]
times = [datetime.fromisoformat(r["created_at"]) for r in gates]
i = gates[1]["input"]
orig = original_from_payload(i["original"])
req = orig.requirements[i["step_id"]]
step = req.original_step
proof = read("frame.public.json")
assert (obs2.episode_id, obs2.observation_id, obs2.checksum_sha256, obs2.calibration_version) == (
    proof["episode"],proof["frame"],proof["checksum"],proof["calibration"])
assert gates[1]["reasons"] == ["identity_or_sensor_unknown"] and i["grounding_receipt"] is None
seed = read("rgb-seeds.json")
support = read("bound-receipt.json")["support_z_m"]
ground = resolve_top_grasp(obs1,tuple(seed["target"]["pixel"]),support)
ground.update(original_pixel_target=seed["target"]["pixel"], original_pixel_destination=seed["destination"]["pixel"],
              depth_error_bound_m=proof["axial_limit_m"])
with patch("cloud_edge_robot_arm.vision.tracking.datetime") as clock:
    clock.now.return_value = times[0]
    tracker = OpenCVTargetTracker(obs1,ground)
    for record,obs,when in zip(gates,(obs1,obs2),times,strict=True):
        clock.now.return_value = when
        robot = RobotState.model_validate(record["input"]["online"]["robot_state"])
        facts = tracker.facts(obs,robot)
        assert facts["target_visible"]["value"] is True and facts["target_visible"]["identity_confirmed"]
        assert facts["target_reachable"]["value"] is True
online = OnlineEvidenceSnapshot(**(i["online"] | dict(observation=obs2,robot_state=robot,visual_facts=facts)))
target, _ = tracker._geometry(obs2,tracker.target_color,target=True)
region, _ = tracker._geometry(obs2,tracker.destination_color,target=False,occlusion_geometry=target)
offset = ground["resolved_top_grasp_tcp"]["z"] - tracker.initial["center"][2]
x,y,z = target["center"]
inputs = GroundingFrameInputs(obs2.observation_id,obs2.checksum_sha256,obs2.episode_id,obs2.calibration_version,
                              dict(x=x,y=y,z=z+offset),dict(zip("xyz",region["center"],strict=True)),support,orig.source_hashes)
policy = DeterministicGroundingPolicy("rgbd-top-grasp-v1","worker-rgbd-top-grasp-v1",orig.source_hashes,
    min(.15,orig.contract.safety_constraints.max_tcp_velocity),.5,.1,max(.16,orig.contract.safety_constraints.minimum_safe_height))
params = _resolved_parameters(step,orig,online,inputs,policy)
assert params == read("endpoint.public.json")["params"]
grounded = step.model_copy(update=dict(parameters=params,preconditions=[],success_conditions=[]),deep=True)
pub = i["publication"]
args = dict(original_step_id=step.step_id,grounded_step=grounded,online=online,
            source_checkpoint=ExecutionCheckpoint.model_validate(pub["checkpoint"]),current_identity=orig.identity,
            owner_revision=pub["owner_revision"],state_generation=pub["state_generation"]+1,grounding_inputs=inputs,
            grounding_policy=policy,now=times[1])
binding = bind_step_grounding(orig,**args)
assert binding.grounded_step == grounded and binding.observation_checksum_sha256 == proof["checksum"]
controls = {}
for name,override,reason in [
    ("other_frame",dict(grounding_inputs=replace(inputs,observation_id=obs1.observation_id)),"frame/checksum"),
    ("wrong_checksum",dict(grounding_inputs=replace(inputs,observation_checksum_sha256="0"*64)),"frame/checksum"),
    ("wrong_checkpoint",dict(online=replace(online,context_hash="0"*64)),"checkpoint/version"),
    ("altered_speed",dict(grounded_step=grounded.model_copy(update=dict(parameters=params|dict(tcp_velocity=.14)))),"deterministic parameters"),
    ("exact_expiry",dict(now=binding.valid_until),"deadline expired"),
]:
    try:
        bind_step_grounding(orig,**(args|override))
    except ValueError as exc:
        assert reason in str(exc),name
        controls[name]=str(exc)
    else:
        raise AssertionError(name)
contract=native_action_contract(online,orig.contract,step)
verdict=validate_evidence(contract,times[1],online.context_hash,obs2.calibration_version,online_evidence=online)
assert verdict.reasons == ("calibrated_error_or_motion_bound_missing",)
print(json.dumps(dict(source_binding_hash=binding.digest(),scope=binding.binding_scope,frame=obs2.observation_id,
    params=params,route_age_s=(times[1]-obs2.captured_at).total_seconds(),
    remaining_binding_s=(binding.valid_until-times[1]).total_seconds(),owner_revision=binding.owner_revision,
    state_generation=binding.state_generation,original_reasons=gates[1]["reasons"],replayed_reasons=verdict.reasons,
    controls=controls,production_publications=0,formal=0),indent=2))
