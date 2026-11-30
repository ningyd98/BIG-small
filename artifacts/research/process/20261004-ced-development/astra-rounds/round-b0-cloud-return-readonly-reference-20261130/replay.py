"""Evaluate the hash-pinned pure prepare fragment, without importing a live worker."""
import ast
import copy
import hashlib
import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

from cloud_edge_robot_arm.contracts import Pose, RobotState
from cloud_edge_robot_arm.edge.evidence.conditions import OnlineEvidenceSnapshot
from cloud_edge_robot_arm.repositories.event_autonomy.visual_owner import original_from_payload
from cloud_edge_robot_arm.research.freeze_evidence import _registered_observation
from cloud_edge_robot_arm.vision.owner_registration import (
    DeterministicGroundingPolicy, GroundingFrameInputs, _resolved_parameters,
)
from cloud_edge_robot_arm.vision.tracking import OpenCVTargetTracker

HERE = Path(__file__).resolve().parent
case = Path("cache/research/raw/20261129-b0-static-bound-cloud-return-01/B")
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
for path, expected in json.loads((HERE / "plan.json").read_bytes())["inputs_sha256"].items():
    assert sha(Path(path)) == expected
(dbpath,) = (case / "worker-runtime").glob("*/events.sqlite")
before = sha(dbpath)
with sqlite3.connect(dbpath.resolve().as_uri() + "?mode=ro&immutable=1", uri=True) as db:
    def rows(table):
        return [json.loads(r[0]) for r in db.execute("select payload_json from " + table)]
    owners = rows("visual_owner_publications")
    (boot,) = rows("visual_bootstraps")
    (original_row,) = rows("visual_original_plans")
    (route,) = rows("visual_verification_routes")
boundary = json.loads((case / "runtime-boundary.json").read_bytes())
assert boundary["routes"][0]["source_record"] == route
source = route["input"]
gate = boundary["gates"][0]
original = original_from_payload(original_row)
frame = _registered_observation(case / "frames/001")
evidence = boot["draft"]["observation_evidence"]
tracker = OpenCVTargetTracker._inspect_frozen_geometry(frame, evidence, {})
current = source["publication"]
clock = datetime.fromisoformat(route["created_at"])
assert current in owners and original_row == source["original"]
assert frame.model_dump(mode="json") == source["online"]["observation"] == boot["observation"]
tree = ast.parse(Path("src/cloud_edge_robot_arm/vision/execution.py").read_bytes())
prep = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "prepare_worker_step")
# Reuse the actual statements from first contour resolution up to, excluding, certificate construction.
def first_target(statement):
    return ast.unparse(statement.targets[0]) if isinstance(statement, ast.Assign) else ""
begin = next(i for i, s in enumerate(prep.body) if first_target(s) == "(target_geometry, _)")
end = next(i for i, s in enumerate(prep.body) if first_target(s) == "binding")
fragment = compile(ast.Module(body=prep.body[begin:end], type_ignores=[]), "<pinned prepare fragment>", "exec")
def project(pub, obs, step_id, when):
    if pub != current or pub["identity"] != original_row["identity"]:
        raise ValueError("owner")
    if obs.checksum_sha256 != gate["observation_hash"] or obs.observation_id != gate["observation_id"]:
        raise ValueError("frame")
    if step_id != source["step_id"] or step_id != pub["checkpoint"]["current_step_id"]:
        raise ValueError("step")
    reason = tracker._binding_reason_at(obs, when)
    if reason:
        raise ValueError(reason)
    assert original.contract.model_dump(mode="json") == source["execution_contract"]
    assert pub["checkpoint"]["checkpoint_hash"] == source["online"]["context_hash"] == route["source_context_hash"]
    assert gate["context_hash"] == route["native_context_hash"]
    assert pub["checkpoint"]["robot_state"] == source["online"]["robot_state"]
    assert gate["role_bundle_hash"] == original.role_bundle_hash == evidence["role_bundle_hash"]
    snapshot = SimpleNamespace(checkpoint=SimpleNamespace(checkpoint_hash=route["source_context_hash"]))
    local = dict(self=SimpleNamespace(observation=obs, tracker=tracker), tracker=tracker,
                 evidence=evidence, original=original, publication=snapshot,
                 state=RobotState.model_validate(source["online"]["robot_state"]),
                 facts=source["online"]["visual_facts"], step=original.contract.steps[0])
    exec(fragment, globals(), local)
    return local["grounded"].parameters
params = project(current, frame, source["step_id"], clock)
controls = {}
for name, args in {
    "owner": (next(o for o in owners if o != current), frame, source["step_id"], clock),
    "frame": (current, frame.model_copy(update={"observation_id":"other"}), source["step_id"], clock),
    "step": (current, frame, "step-02", clock),
    "expired": (current, frame, source["step_id"], frame.captured_at + timedelta(seconds=6)),
}.items():
    try:
        project(*args)
    except ValueError as error:
        controls[name] = str(error)
    else:
        raise AssertionError(name)
assert controls == {"owner":"owner","frame":"frame","step":"step","expired":"capture_time_not_fresh"}
assert sha(dbpath) == before and gate["status"] == "UNKNOWN" and not boundary["commands"]
print(json.dumps({"scope":"OFFLINE_SOURCE_ROUTE_PROJECTION", "parameters":params,
    "native_gate_evaluated_at_recorded":"evaluated_at" in gate,
    "native_gate_robot_state_recorded":"robot_state" in gate,
    "route_minus_capture_s":(clock-frame.captured_at).total_seconds(),
    "owner_revision":current["owner_revision"],"state_generation":current["state_generation"],
    "original_gate_status":gate["status"],"database_sha256_before_and_after":before,
    "negative_controls":controls},indent=2))
