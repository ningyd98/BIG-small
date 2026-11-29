"""Compare the three legacy getters on the same validated database record."""
from pathlib import Path
import hashlib
import json
import sqlite3
import statistics
import time
from cloud_edge_robot_arm.repositories.event_autonomy.visual_bootstrap import VisualBootstrapDefinition, VisualBootstrapRecord

here = Path(__file__).resolve().parent
plan = json.loads((here/"plan.json").read_bytes())
db, = [Path(f) for f in plan["evidence_sha256"] if f.endswith("events.sqlite") and "worker-active-state-read" in f]
assert hashlib.sha256(db.read_bytes()).hexdigest() == plan["evidence_sha256"][str(db)]
with sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True) as conn:
    (raw,), = conn.execute("select payload_json from visual_bootstraps")
record = VisualBootstrapRecord.from_json(raw)
def previous():
    return (VisualBootstrapDefinition.from_payload(record.to_payload()["definition"]),
            record.to_payload()["revision"], record.to_payload()["terminal_reason"])
def candidate():
    return record.definition, record.revision, record.terminal_reason
assert previous() == candidate()
assert candidate()[0] is not candidate()[0]
samples = {"previous": [], "candidate": []}
for i in range(30):
    for getter in ((previous,candidate) if i%2==0 else (candidate,previous)):
        start=time.perf_counter()
        getter()
        samples[getter.__name__].append((time.perf_counter()-start)*1000)
print(json.dumps(dict(record_sha256=record.digest(),fields_match=True,detached_definition=True,
                      samples=30,median_ms={k:statistics.median(v) for k,v in samples.items()}),indent=2))
