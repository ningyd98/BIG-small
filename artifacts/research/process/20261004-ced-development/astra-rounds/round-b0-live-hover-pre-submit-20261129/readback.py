"""Reconcile native preconditions, current grounding and the first SafetyShield refusal."""
from datetime import datetime
from pathlib import Path
import hashlib
import json
import sqlite3

here = Path(__file__).resolve().parent
def read(path):
    return json.loads(path.read_bytes())
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

plan = read(here / "plan.json")
pins = plan["source_sha256"] | plan["evidence_sha256"]
for f, expected in pins.items():
    assert sha(Path(f)) == expected, f
root = Path(plan["private_output"])
raw = root / "raw_episode_v3"
files = [root/"clock.json",root/"candidate.json",root/"reobserve.json",raw/"raw-records.json",raw/"raw-consistency.json"]
clock,candidate,fresh,records,audit = map(read,files)
assert clock["terminal"]["reason"] == "SAFETY_REJECTED"
assert audit["status"] == "COMPLETE" and not records["actions"] and not records["commands"]
gates = clock["gates"]
assert [(g["boundary"],g["status"]) for g in gates] == [("CLOUD_RETURN","UNKNOWN"),("CLOUD_RETURN","VALID"),("PRE_SAFETY","VALID")]
routes = [r["source_record"] for r in clock["routes"]]
assert [(r["input"]["phase"],r["route"]) for r in routes] == [
    ("CLOUD_RETURN","REOBSERVE"),("CLOUD_RETURN","CONTINUE"),("PRECONDITION","CONTINUE"),("NATIVE_PRE_SAFETY","CONTINUE")]
dbfile, = root.rglob("events.sqlite")
with sqlite3.connect(dbfile.resolve().as_uri()+"?mode=ro",uri=True) as db:
    stored=[json.loads(v) for v, in db.execute("select payload_json from visual_verification_routes")]
assert len(stored)==len(routes) and all(r in stored for r in routes)
first, refreshed, dispatch, shield = clock["progress"]
assert first["layer"] == refreshed["layer"] == "WORKER_FRESH_GROUNDING"
assert dispatch["layer"] == "WORKER_DISPATCH_NATIVE_RECHECK" and dispatch["status"] == "VALID"
assert shield["layer"] == "SAFETY_PRECHECK" and not shield["evaluation"]["allowed"]
expected=candidate["step"]["parameters"]
for p in (first,refreshed):
    assert p["binding"]["observation_id"] == fresh["observation_id"]
    assert p["binding"]["grounded_step"]["parameters"] == expected == shield["resolved_parameters"]
    assert p["binding"]["valid_until"] == candidate["expires"]
assert first["binding"]["owner_revision"] < refreshed["binding"]["owner_revision"]
checks=shield["evaluation"]["evaluated_rules"]
failed,=[r for r in checks if r["decision"]!="ALLOW"]
assert failed == shield["evaluation"]["limiting_rule"] and failed["reason_code"]=="SCENE_FRESHNESS_STALE"
assert failed["measured_value"] > failed["limit_value"] == 5000
branchfile, = [Path(f) for f in pins if f.endswith("/branches.jsonl")]
delay=fresh["end_step"]-120
branch=list(map(json.loads,branchfile.read_bytes().splitlines()))[delay]
assert candidate["before"]==candidate["after"]==branch["start_sha256"] and branch["delay"]==delay
captured=datetime.fromisoformat(fresh["captured_at"])
def age(stamp):
    return (datetime.fromisoformat(stamp)-captured).total_seconds()
print(json.dumps(dict(sha256={p.name:sha(p) for p in [*files,dbfile]},physics_step=fresh["end_step"],delay=delay,
    phases=[r["input"]["phase"] for r in routes],preconditions=[(v["condition_name"],v["status"]) for v in routes[2]["verdicts"]],
    grounding_ages_s=[age(p["binding"]["created_at"]) for p in (first,refreshed)],
    final_source_check_age_s=age(clock["evidence_reads"][-1]["checked_at"]),
    pre_safety_bound_m=gates[-1]["bound_at_completion_m"],shield_rules=len(checks),sole_refusal=failed,
    excess_ms=failed["measured_value"]-failed["limit_value"],raw_status=audit["status"],actions=0,formal=0,remote=0),indent=2))
