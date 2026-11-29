"""Join the owned observation, live binding, pass state and complete branch start."""
from datetime import datetime
import hashlib
import sqlite3
import json
from pathlib import Path

here = Path(__file__).resolve().parent
def read(path):
    return json.loads(path.read_bytes())
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

plan = read(here / "plan.json")
pins = plan["source_sha256"] | plan["evidence_sha256"]
for key, expected in pins.items():
    assert sha(Path(key)) == expected, key

def pinned(suffix):
    p, = [Path(key) for key in pins if key.endswith(suffix)]
    return p

out = Path(plan["private_output"])
raw = out / "raw_episode_v3"
files = [out/"clock.json", out/"candidate.json", out/"reobserve.json", raw/"raw-records.json", raw/"raw-consistency.json"]
clock, candidate, fresh, records, consistency = map(read, files)
assert consistency["status"] == "COMPLETE" and not consistency["reasons"]
assert not records["actions"] and not records["commands"] and not clock["commands"]
assert clock["terminal"]["reason"] == "DEVELOPMENT_PRECONDITION"
initial, current = [route["source_record"] for route in clock["routes"]]
obs = current["input"]["online"]["observation"]
assert current["input"]["publication"]["grounding"] is None and current["input"]["grounding_receipt"] is None
assert initial["reasons"] == ["calibrated_error_or_motion_bound_missing"] and initial["route"] == "REOBSERVE"
assert current["reasons"] == ["completion_bound_within_tolerance"] and current["route"] == "CONTINUE"
gate = clock["gates"][1]
assert gate["status"] == "VALID" and gate["bound_at_completion_m"] <= gate["allowed_error_m"] == .01
assert gate["geometry_bound_m"] == sum(read(pinned("/verdict.public.json"))[k] for k in ("target_geometry_m","max_terminal_servo_m"))
assert gate["motion_bound_m_s"] == read(pinned("/verdict.public.json"))["motion_m_s"]
checks = clock["evidence_reads"]
assert [r["durable"] for r in checks].count(False) == 1 and any(r["durable"] for r in checks)
assert all(r["accepted"] and r["tick"] == fresh["end_step"] and r["frame"] == fresh["observation_id"] for r in checks)
database, = out.rglob("events.sqlite")
with sqlite3.connect(database.resolve().as_uri()+"?mode=ro",uri=True) as db:
    stored = [json.loads(row[0]) for row in db.execute("select payload_json from visual_verification_routes")]
assert len(stored) == 2 and initial in stored and current in stored
facts = current["input"]["online"]["visual_facts"]
assert facts["target_visible"]["identity_confirmed"] and facts["target_visible"]["value"] and facts["target_reachable"]["value"]
assert [obs["observation_id"],obs["checksum_sha256"],obs["episode_id"]] == clock["issued"][1]
assert obs["observation_id"] == fresh["observation_id"] == candidate["inputs"]["observation_id"]
assert obs["checksum_sha256"] == candidate["inputs"]["observation_checksum_sha256"]
assert fresh["source_binding"] is None and candidate["outcome"] == "bound_before_publication"
frame, = [row for row in records["frames"] if row["observation_payload"]["observation_id"] == obs["observation_id"]]
assert frame["input_role"] == "ONLINE" and frame["observation_payload"] == obs
source_file = raw/"frames"/frame["acquisition_id"]/"source-frame.json"
source = read(source_file)
prior = read(pinned("/acquisition-8/source-frame.json"))
assert source["camera_state"] == prior["camera_state"]
assert obs["episode_id"] != prior["observation"]["episode_id"]
proof = read(pinned("/frame.public.json"))
assert source["pass_state_hashes"] == prior["pass_state_hashes"] == [proof["pass_state"]]*3
assert source["observation"] == obs
for k in ("source","scene_id","calibration_version","intrinsics","camera_to_world","width","height","depth_convention",
          "rgb_png_base64","depth_float32_base64","valid_mask_base64"):
    assert obs[k] == prior["observation"][k], k
delay = fresh["end_step"] - 120
branches = list(map(json.loads,pinned("/branches.jsonl").read_bytes().splitlines()))
assert 0 <= delay < len(branches)
branch = branches[delay]
assert branch["delay"] == delay and branch["start_sha256"] == candidate["before"] == candidate["after"]
assert candidate["step"]["parameters"] == read(pinned("/endpoint.public.json"))["params"]
assert candidate["step"]["timeout_ms"] == 5000 and candidate["step"]["skill"] == "MOVE_ABOVE"
registered, captured, bound, decision, expiry = map(datetime.fromisoformat, [
    fresh["registered_at"],fresh["captured_at"],candidate["created"],current["created_at"],candidate["expires"]])
assert registered <= captured <= bound <= decision < expiry
print(json.dumps(dict(files_sha256={p.name:sha(p) for p in [*files,source_file]},branch_delay=delay,
    state_hash=branch["start_sha256"],acquisition=frame["acquisition_id"],optical_and_camera_state_equal=True,
    frame=obs["observation_id"],binding_hash=candidate["binding_hash"],binding_age_s=(bound-captured).total_seconds(),
    remaining_s=(expiry-bound).total_seconds(),remaining_at_route_s=(expiry-decision).total_seconds(),
    local_completion_bound_m=gate["bound_at_completion_m"],durable_route=current["route"],database_sha256=sha(database),source_calls=len(checks),current_target_visible=True,current_target_reachable=True,gate=current["reasons"],camera_steps=clock["frames"],
    raw_status=consistency["status"],grounding_publications=0,actions=0,formal=0,remote=0),indent=2))
