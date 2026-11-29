"""Read the registered run without importing the runtime or running a camera."""
import hashlib
import json
import sqlite3
from datetime import datetime
from pathlib import Path

here = Path(__file__).resolve().parent

def read(path):
    return json.loads(path.read_bytes())

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

plan = read(here / "plan.json")
registration = read(here / "candidate.json")
assert sha(here / "plan.json") == registration["plan_sha256"]
assert sha(here / "probe.py") == registration["driver_sha256"]
for name, expected in (plan["source_sha256"] | plan["evidence_sha256"] | registration["modified"]).items():
    assert sha(Path(name)) == expected, name

root = Path(plan["private_output"])
clock_path = root / "clock.json"
fresh_path = root / "reobserve.json"
raw = root / "raw_episode_v3"
records_path = raw / "raw-records.json"
audit_path = raw / "raw-consistency.json"
clock, fresh, records, audit = map(read, [clock_path, fresh_path, records_path, audit_path])
assert not records["actions"] and not records["commands"] and not clock["commands"]
assert audit["status"] == "COMPLETE" and len(clock["calls"]) == 1
candidate_path = root / "candidate.json"
candidate = read(candidate_path)
branchfile, = [Path(f) for f in plan["evidence_sha256"] if f.endswith("/branches.jsonl")]
delay = fresh["end_step"] - 120
branch = json.loads(branchfile.read_bytes().splitlines()[delay])
assert candidate["before"] == candidate["after"] == branch["start_sha256"] and branch["delay"] == delay

db_path, = root.rglob("events.sqlite")
with sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True) as db:
    durable = [json.loads(row[0]) for row in db.execute("select payload_json from visual_verification_routes order by rowid")]
assert durable == [item["source_record"] for item in clock["routes"]]
frame = fresh["observation_id"]
captured = datetime.fromisoformat(fresh["captured_at"])
def age(stamp):
    return (datetime.fromisoformat(stamp) - captured).total_seconds()

tracker = [r for r in clock["tracker_reads"] if r["frame"] == frame]
assert tracker and all(r["captured_at"] == fresh["captured_at"] for r in tracker)
for r in tracker:
    if r["visible"] is True:
        assert not r["reasons"] and -.05 <= age(r["checked_at"]) <= 5
    if "capture_time_not_fresh" in r["reasons"]:
        assert age(r["checked_at"]) > 5 or age(r["checked_at"]) < -.05
progress = clock["progress"]
bindings = [p["binding"] for p in progress if p["layer"] == "WORKER_FRESH_GROUNDING"]
for binding in bindings:
    assert binding["observation_id"] == frame and binding["grounded_step"]["parameters"] == candidate["step"]["parameters"]
    assert binding["valid_until"] == candidate["expires"]
shields = [p["evaluation"] for p in progress if p["layer"] == "SAFETY_PRECHECK"]
phases = [(r["input"]["phase"], r["route"]) for r in durable]
assert clock["terminal"]["reason"] == "DEVELOPMENT_EXECUTOR_ENTRY"
assert [p["status"] for p in progress if p["layer"] == "WORKER_DISPATCH_NATIVE_RECHECK"] == ["VALID", "VALID"]
assert progress[-1]["layer"] == "ACTION_STARTED" and progress[-1]["observation_id"] == frame
assert len(bindings) == 3 and len(durable) == 5 and durable[-1]["input"]["phase"] == "NATIVE_PRE_SKILL"
last = clock["publication_reads"][-1]
assert last["current"] and last["revision"] == bindings[-1]["owner_revision"] + 1
assert captured <= datetime.fromisoformat(last["started"]) <= datetime.fromisoformat(last["finished"]) < datetime.fromisoformat(bindings[-1]["valid_until"])
print(json.dumps(dict(final_publication=last, final_check_headroom_s=5-age(last["finished"]), action_entry=progress[-1],
    files_sha256={str(f.relative_to(root)):sha(f) for f in (clock_path, fresh_path, candidate_path, records_path, audit_path, db_path)},
    physics_step=fresh["end_step"], phases=phases, grounding_ages_s=[age(b["created_at"]) for b in bindings],
    tracker=[dict(age_s=age(r["checked_at"]), visible=r["visible"], reasons=r["reasons"]) for r in tracker],
    dispatch=[p["status"] for p in progress if p["layer"] == "WORKER_DISPATCH_NATIVE_RECHECK"],
    shield_allowed=[s["allowed"] for s in shields], gate_results=[(g["boundary"],g["status"]) for g in clock["gates"]],
    terminal=clock["terminal"]["reason"], cause=clock["terminal"]["cause"], stop_function=clock["terminal"]["stack"][-1]["name"],
    raw_status=audit["status"], actions=len(records["actions"]), commands=len(records["commands"]), remote=0, formal=0
), indent=2))
