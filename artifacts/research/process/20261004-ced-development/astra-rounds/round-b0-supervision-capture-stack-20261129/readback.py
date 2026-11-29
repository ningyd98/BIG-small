"""Reconcile the first failure's Python call chain with committed code and raw events."""
import hashlib
import json
from pathlib import Path

here = Path(__file__).resolve().parent
plan = json.loads((here / "plan.json").read_bytes())
for name, expected in (plan["source_sha256"] | plan["evidence_sha256"]).items():
    assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == expected, name
out = Path(plan["private_output"])
raw = out / "raw_episode_v3"
files = (out / "clock.json", raw / "raw-records.json", raw / "raw-consistency.json")
clock, records, consistency = (json.loads(p.read_bytes()) for p in files)
terminal = clock["terminal"]
assert terminal["type"] == "RuntimeError" and terminal["reason"] == "observer callback cannot mutate or step the backend"
stack = terminal["stack"]
names = [f["name"] for f in stack]
expected = ["monitor_physics_state", "poll", "capture_supervision_frame", "capture",
            "capture_with_instances", "observed", "_require_not_in_observer_callback"]
assert names[-len(expected):] == expected
source_stack = []
for frame in stack[-len(expected):]:
    path = Path(frame["file"]).relative_to(Path.cwd())
    assert str(path) in (plan["source_sha256"] | plan["evidence_sha256"]), path
    line = path.read_text().splitlines()[frame["line"] - 1].strip()
    source_stack.append(dict(source=str(path), line=frame["line"], function=frame["name"], code=line))
advance, = [row for row in records["intervals"] if row["kind"] == "VERIFY_ADVANCE"]
start, end = advance["start_step"], advance["end_step"]
route, = clock["routes"]
assert route["source_record"]["route"] == "REOBSERVE" and route["source_record"]["capture_claim_id"]
assert records["physics"][-1]["physics_step"] == clock["final_step"] == end == start + 1
assert clock["frames"][-1] == start and len(clock["frames"]) == 5
assert consistency["status"] == "INCOMPLETE" and "partial_original_interval" in consistency["reasons"]
assert not records["actions"] and not records["commands"] and not (out/"reobserve.json").exists()
print(json.dumps(dict(receipts={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
    terminal=terminal["reason"], verified_call_chain=source_stack, advance=[start,end],
    camera_steps=clock["frames"], raw_status=consistency["status"], raw_reasons=consistency["reasons"],
    completed_reobservations=0, actions=0, formal=0, remote=0),indent=2))
