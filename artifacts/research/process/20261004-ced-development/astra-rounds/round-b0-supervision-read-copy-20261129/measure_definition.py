"""Read the previous run's sealed final ledger and time only immutable definition access."""
import hashlib
import json
import sqlite3
from pathlib import Path
from statistics import median
from time import monotonic_ns

from cloud_edge_robot_arm.repositories.event_autonomy.visual_supervision import VisualSupervisionRecord

plan = json.loads(Path(__file__).with_name("plan.json").read_bytes())
db, = [Path(f) for f in plan["evidence_sha256"] if f.endswith("/events.sqlite") and "b0-lease-source-rows-01/" in f]
assert hashlib.file_digest(db.open("rb"), "sha256").hexdigest() == plan["evidence_sha256"][str(db)]
with sqlite3.connect(db.resolve().as_uri()+"?mode=ro&immutable=1", uri=True) as conn:
    (payload, expected_hash), = conn.execute("select payload_json, definition_hash from visual_supervision")
record = VisualSupervisionRecord.from_json(payload)
body = json.loads(payload)
times = []
for _ in range(21):
    start = monotonic_ns()
    definition = record.definition
    fields = dict(hash=definition.digest(), task=definition.task_id,
                  deadline=definition.deadline_at.isoformat(), captures=definition.max_periodic_captures)
    times.append((monotonic_ns()-start)/1e6)
    assert definition.to_payload() == body["definition"]
    assert fields["hash"] == expected_hash
    assert fields["captures"] == body["max_periodic_captures"] == body["max_supervisor_calls"]
print(json.dumps(dict(fields=fields, durations_ms=times, median_ms=median(times)), indent=2))
