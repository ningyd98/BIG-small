"""Reconcile the bounded attempt against native raw physics, commands and SQLite."""
import hashlib
import json
import sqlite3
from collections import Counter
from datetime import datetime
from pathlib import Path

here = Path(__file__).resolve().parent
def read(path):
    return json.loads(path.read_bytes())
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

plan = read(here / "plan.json")
for name, expected in (plan["source_sha256"] | plan["evidence_sha256"]).items():
    assert sha(Path(name)) == expected, name
candidate = read(here/"candidate.json")
assert sha(here/"plan.json") == candidate["plan_sha256"] and sha(here/"probe.py") == candidate["driver_sha256"]
root = Path(plan["private_output"])
raw = root/"raw_episode_v3"
inputs = [root/"clock.json", root/"reobserve.json", root/"candidate.json", raw/"raw-records.json", raw/"raw-consistency.json"]
clock, obs, preview, records, audit = map(read, inputs)
dbfile, = root.rglob("events.sqlite")
inputs.append(dbfile)
with sqlite3.connect(dbfile.resolve().as_uri()+"?mode=ro", uri=True) as db:
    durable = [json.loads(row[0]) for row in db.execute("select payload_json from visual_verification_routes order by rowid")]
assert durable == [r["source_record"] for r in clock["routes"]]
commands = [c["command_payload"] for c in records["commands"]]
assert commands == clock["commands"]
spans = records["actions"]
assert len(spans) <= 1
report = dict(terminal=clock["terminal"], audit_status=audit["status"], action_spans=len(spans), commands=dict(Counter(c["type"] for c in commands)),
              routes=[(r["input"]["phase"],r["route"]) for r in durable], formal=0, hardware=0, remote=0)
if (root/"hover.json").exists():
    inputs.append(root/"hover.json")
    hover = read(inputs[-1])
    start, end = hover["started"], hover["end"]
    assert start == obs["end_step"] and end == clock["final_step"] and 0 <= end-start <= 780
    assert datetime.fromisoformat(hover["admitted"]) < datetime.fromisoformat(hover["expires"])
    branchfile, = [Path(f) for f in plan["evidence_sha256"] if f.endswith("/branches.jsonl")]
    branch = json.loads(branchfile.read_bytes().splitlines()[start-120])
    assert hover["state_sha256"] == branch["start_sha256"] == preview["before"] == preview["after"]
    action, = spans
    assert action["step_id"] == "step-01" and action["attempt"] == 1
    assert action["executed_step_payload"] == preview["step"]
    assert all(c["owner_action_span_id"] == action["span_id"] for c in records["commands"])
    samples = [r["post_state_payload"] for r in records["physics"] if start < r["physics_step"] <= end]
    assert [s["physics_step"] for s in samples] == list(range(start+1,end+1))
    passivefile, = [Path(f) for f in plan["evidence_sha256"] if f.endswith("/capture/physical.jsonl")]
    reference = {r["step"]:r for r in map(json.loads,passivefile.read_bytes().splitlines())}
    matches = sum(s["object_geom_position_m"] == reference[s["physics_step"]]["object_center_m"] and
                  s["object_geom_rotation_row_major"] == reference[s["physics_step"]]["object_rotation_row_major"] and
                  s["sim_time_s"] == reference[s["physics_step"]]["sim_time_s"] for s in samples)
    result = action["returned_result"]
    report.update(start=start,end=end,action_ticks=end-start,disposition=action["disposition"],raw_error=action["error"],
                  returned=bool(result),success=hover.get("success"),matched_object_pose_and_clock=matches,
                  archived_endpoint_error_m=branch["position_error_m"],actual_endpoint_error_m=(result or {}).get("details",{}).get("position_error_m"))
else:
    assert not spans and not commands
report["audit_reasons"] = audit["reasons"]
report["audit_counts"] = audit["counts"]
report["accepted_command_ticks"] = [c["physics_step"] for c in commands if c["accepted"]]
report["files_sha256"] = {str(f.relative_to(root)):sha(f) for f in inputs}
print(json.dumps(report,indent=2))
