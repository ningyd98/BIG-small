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
registration = read(here / "candidate.json")
assert sha(here/"plan.json") == registration["plan_sha256"] and sha(here/"probe.py") == registration["driver_sha256"]
pins.update(registration["modified"])
for f, expected in pins.items():
    assert sha(Path(f)) == expected, f
root = Path(plan["private_output"])
raw = root / "raw_episode_v3"
files = [root/"clock.json",root/"candidate.json",root/"reobserve.json",raw/"raw-records.json",raw/"raw-consistency.json"]
clock,candidate,fresh,records,audit = map(read,files)
assert clock["terminal"]["reason"] == "WORKER_FRESH_GROUNDING_UNAVAILABLE"
assert audit["status"] == "COMPLETE" and not records["actions"] and not records["commands"]
gates = clock["gates"]
assert [(g["boundary"],g["status"]) for g in gates] == [("CLOUD_RETURN","UNKNOWN"),("CLOUD_RETURN","VALID"),("PRE_SAFETY","VALID"),("PRE_SKILL","VALID")]
routes = [r["source_record"] for r in clock["routes"]]
assert [(r["input"]["phase"],r["route"]) for r in routes] == [
    ("CLOUD_RETURN","REOBSERVE"),("CLOUD_RETURN","CONTINUE"),("PRECONDITION","CONTINUE"),("NATIVE_PRE_SAFETY","CONTINUE"),("NATIVE_PRE_SKILL","CONTINUE")]
dbfile, = root.rglob("events.sqlite")
with sqlite3.connect(dbfile.resolve().as_uri()+"?mode=ro",uri=True) as db:
    stored=[json.loads(v) for v, in db.execute("select payload_json from visual_verification_routes")]
assert len(stored)==len(routes) and all(r in stored for r in routes)
first, refreshed, dispatch, shield = clock["progress"]
assert first["layer"] == refreshed["layer"] == "WORKER_FRESH_GROUNDING"
assert dispatch["layer"] == "WORKER_DISPATCH_NATIVE_RECHECK" and dispatch["status"] == "VALID"
assert shield["layer"] == "SAFETY_PRECHECK" and shield["evaluation"]["allowed"]
expected=candidate["step"]["parameters"]
for p in (first,refreshed):
    assert p["binding"]["observation_id"] == fresh["observation_id"]
    assert p["binding"]["grounded_step"]["parameters"] == expected == shield["resolved_parameters"]
    assert p["binding"]["valid_until"] == candidate["expires"]
assert first["binding"]["owner_revision"] < refreshed["binding"]["owner_revision"]
checks=shield["evaluation"]["evaluated_rules"]
assert all(r["decision"]=="ALLOW" for r in checks)
assert shield["evaluation"]["limiting_rule"] is None
assert clock["terminal"]["stack"][-1]["name"] == "prepare_worker_step"
checks_final = [row for row in clock["evidence_reads"] if row["phase"] == "NATIVE_PRE_SKILL"]
assert len(checks_final) == 3
for row in clock["evidence_reads"]:
    assert row["frame"] == fresh["observation_id"]
    if not row["durable"]:
        assert row["evidence_time"] == row["checked_at"]
for row in checks_final:
    assert row["accepted"] and row["durable"]
    assert row["created_at"] <= row["evidence_time"] < row["valid_until"]
    assert row["evidence_time"] == routes[-1]["created_at"] <= row["checked_at"]
import ast
from datetime import timedelta
from types import SimpleNamespace
tree = ast.parse((here / "probe.py").read_text())
interval, = [n for n in ast.walk(tree) if isinstance(n, ast.Compare) and
             ast.unparse(n) == "receipt.created_at <= now < receipt.valid_until"]
predicate = compile(ast.Expression(interval), "registered_interval", "eval")
receipt = SimpleNamespace(created_at=datetime.fromisoformat(row["created_at"]),valid_until=datetime.fromisoformat(row["valid_until"]))
us = timedelta(microseconds=1)
for instant, allowed in [(receipt.created_at-us,False),(receipt.created_at,True),(receipt.valid_until-us,True),(receipt.valid_until,False),(receipt.valid_until+us,False)]:
    assert eval(predicate, {"receipt": receipt, "now": instant}) is allowed

assert not clock["commands"] and len(clock["calls"]) == 1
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
    pre_safety_bound_m=gates[-2]["bound_at_completion_m"],local_pre_skill_bound_m=gates[-1]["bound_at_completion_m"],
    shield_rules_allowed=len(checks),durable_pre_skill_reads=checks_final,interval_controls=5,terminal=clock["terminal"]["reason"],cause=clock["terminal"]["cause"],raw_status=audit["status"],actions=0,formal=0,remote=0),indent=2))
