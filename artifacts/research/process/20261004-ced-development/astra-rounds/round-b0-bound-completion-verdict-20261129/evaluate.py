"""Conditional, side-effect-free numerical replay of the exact recorded native route."""
import hashlib
import json
import math
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from cloud_edge_robot_arm.repositories.event_autonomy import visual_verification as verification
from cloud_edge_robot_arm.repositories.event_autonomy.visual_owner import original_from_payload
from cloud_edge_robot_arm.vision.top_grasp import _TCP_ABOVE_ESTIMATED_CENTER_M

here = Path(__file__).resolve().parent
pins = json.loads((here / "plan.json").read_bytes())["inputs"]
for name, digest in pins.items():
    assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == digest, name

def path(name):
    result, = [Path(key) for key in pins if key.endswith("/" + name)]
    return result

def read(name):
    return json.loads(path(name).read_bytes())

route = read("clock.json")["routes"][1]["source_record"]
p = route["input"]
request = verification.VisualVerificationRouteInput.from_payload(p)
owner = original_from_payload(p["original"])
req = owner.requirements[p["step_id"]]
now = datetime.fromisoformat(route["created_at"])
assert p["phase"] == "CLOUD_RETURN" and p["publication"]["grounding"] is None
assert p["grounding_receipt"] is None and p["step_id"] == "step-01"
source = read("result.public.json")
candidate = read("candidate.json")
optical = read("frame.public.json")
windows = read("windows.public.json")
reference = read("delayed.public.json")["overall"]
capture = read("source-frame.json")
assert capture["observation"] == p["online"]["observation"]
assert capture["pass_state_hashes"] == [optical["pass_state"]] * 3
assert optical["wrong_instances"] == optical["wrong_top_face"] == 0
assert source["optical_and_camera_state_equal"] and source["binding_hash"] == candidate["binding_hash"]
archive = path("branches.jsonl")
assert hashlib.sha256(archive.read_bytes()).hexdigest() == windows["branches_sha256"]
rows = list(map(json.loads, archive.read_bytes().splitlines()))
assert len(rows) == windows["branches"] == 1201
start = rows[source["branch_delay"]]
assert start["delay"] == read("reobserve.json")["end_step"] - 120
assert start["start_sha256"] == candidate["before"] == candidate["after"] == source["state_hash"]
params = read("endpoint.public.json")["params"]
assert params == candidate["step"]["parameters"] and candidate["step"]["timeout_ms"] == req.original_step.timeout_ms == p["original"]["requirements"][p["step_id"]]["timeout_ms"] == 5000
assert params["target_pose"] == dict(zip("xyz",optical["target_pose"],strict=True))
assert req.allowed_error_m == .01 and req.expected_duration_s == req.ordinary_ttl_s == 5
obs = request.online().observation
assert obs.checksum_sha256 == candidate["inputs"]["observation_checksum_sha256"]
assert obs.episode_id == candidate["inputs"]["episode_id"] == owner.identity.episode_id
assert obs.calibration_version == candidate["inputs"]["calibration_version"] == optical["calibration"]
assert candidate["source_step"] == req.original_step.model_dump(mode="json")
geometric = optical["conditional_target_bound_m"] + max(row["position_error_m"] for row in rows)
assert geometric == windows["optical_plus_terminal_error_m"]
# At discrete RK4 endpoints a positive weighted average of stage angular velocities
# has norm at most the largest stage norm. The commanded vertical clamp is nonexpansive.
motion = math.nextafter(reference["max_dense_extension_center_speed_m_s"] +
                        abs(_TCP_ABOVE_ESTIMATED_CENTER_M) * reference["max_stage_angular_speed_rad_s"], math.inf)
created, expires = map(datetime.fromisoformat,(candidate["created"],candidate["expires"]))
assert obs.captured_at <= created <= now < expires
native = verification.native_action_contract
validator = verification.validate_evidence

def evaluate(frame, state, command, when, error):
    eligible = (frame == candidate["inputs"]["observation_id"] == obs.observation_id and
                state == start["start_sha256"] and command == params and created <= when < expires)
    checked = []
    def evidence(online, contract, step):
        action = native(online, contract, step)
        assert online.observation.observation_id == obs.observation_id
        assert step == req.original_step and contract == owner.contract
        if eligible:
            return replace(action,evidence=replace(action.evidence,geometric_error_bound_m=error,motion_bound_m_s=motion))
        return action
    def record(*args,**kwargs):
        result = validator(*args,**kwargs)
        checked.append(result)
        return result
    with patch.object(verification,"native_action_contract",evidence), patch.object(verification,"validate_evidence",record):
        _, reasons = verification._phase_verdicts(request,owner,when)
    verdict, = checked
    assert list(verdict.reasons) == reasons
    return dict(bound_sources_joined=eligible,status=verdict.status,reasons=reasons,
                bound_m=verdict.bound_at_completion_m)

baseline = verification._phase_verdicts(request,owner,now)[1]
assert baseline == route["reasons"] == ["calibrated_error_or_motion_bound_missing"]
good = dict(frame=obs.observation_id,state=start["start_sha256"],command=params,when=now,error=geometric)
result = evaluate(**good)
age = (now - obs.captured_at).total_seconds()
assert result["status"] == "VALID" and result["bound_m"] == geometric + motion*(age+req.expected_duration_s)
controls = {k:evaluate(**(good|change)) for k,change in {
    "initial_frame":{"frame":read("clock.json")["issued"][0][0]},
    "adjacent_state":{"state":rows[start["delay"]+1]["start_sha256"]},
    "changed_speed":{"command":params|{"tcp_velocity":.14}},
    "missing_geometry":{"error":None},"over_budget":{"error":.01},"binding_expiry":{"when":expires}
}.items()}
assert all(v["status"] != "VALID" for v in controls.values())
print(json.dumps(dict(recorded_gate=baseline,conditional=result,age_s=age,horizon_s=req.expected_duration_s,
    target_geometry_m=optical["conditional_target_bound_m"],max_terminal_servo_m=geometric-optical["conditional_target_bound_m"],
    motion_m_s=motion,margin_m=req.allowed_error_m-result["bound_m"],
    full_ttl_budget_m=geometric+motion*(req.ordinary_ttl_s+req.expected_duration_s),
    controls=controls,publications=0,formal=0),indent=2))
