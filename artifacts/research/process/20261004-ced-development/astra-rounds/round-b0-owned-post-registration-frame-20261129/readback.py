"""Reconcile the failed reobservation with independent physical and acquisition journals."""
import hashlib
import json
from pathlib import Path

here = Path(__file__).resolve().parent
plan = json.loads((here / "plan.json").read_bytes())
for filename, expected in (plan["source_sha256"] | plan["evidence_sha256"]).items():
    assert hashlib.sha256(Path(filename).read_bytes()).hexdigest() == expected
root = Path(plan["private_output"])
raw = root / "raw_episode_v3"
paths = (root / "clock.json", raw / "raw-records.json", raw / "raw-consistency.json")
clock, records, audit = (json.loads(path.read_bytes()) for path in paths)
gate, = clock["gates"]
route, = clock["routes"]
record = route["source_record"]
assert route["phase"] == gate["boundary"] == "CLOUD_RETURN"
assert gate["status"] == "UNKNOWN" and record["route"] == "REOBSERVE"
assert gate["reasons"] == record["reasons"] == ["calibrated_error_or_motion_bound_missing"]
advance, = [row for row in records["intervals"] if row["kind"] == "VERIFY_ADVANCE"]
assert advance["end_step"] == advance["start_step"] + 1 == clock["final_step"]
assert records["physics"][-1]["physics_step"] == advance["end_step"]
assert clock["frames"][-1] == advance["start_step"] and len(clock["frames"]) == 5
assert len(list((raw / "frames").glob("*/source-frame.json"))) == len(clock["frames"])
assert not (root / "reobserve.json").exists() and not (root / "frames/002").exists()
assert clock["terminal"]["reason"] == "observer callback cannot mutate or step the backend"
assert not records["commands"] and not records["actions"] and not clock["commands"]
assert audit["status"] == "INCOMPLETE" and "partial_original_interval" in audit["reasons"]
print(json.dumps(dict(source_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
    route=record["route"], claim=record["capture_claim_id"], advance=[advance["start_step"],advance["end_step"]],
    acquired_steps=clock["frames"], terminal=clock["terminal"], raw_status=audit["status"],
    raw_reasons=audit["reasons"], completed_post_registration_captures=0, actions=0, formal=0,
    remote=0), indent=2))
