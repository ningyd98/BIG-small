"""Compare actual legacy field reads on the final sealed supervision record."""
import hashlib
import json
import sqlite3
import statistics
from pathlib import Path
from time import perf_counter
from cloud_edge_robot_arm.repositories.event_autonomy import visual_supervision as sv

here = Path(__file__).resolve().parent
plan = json.loads((here/"plan.json").read_bytes())
db, = [Path(p) for p in plan["evidence_sha256"] if p.endswith("events.sqlite") and "hover-supervision-live-clock" in p]
assert hashlib.sha256(db.read_bytes()).hexdigest() == plan["evidence_sha256"][str(db)]
with sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True) as conn:
    (revision, record_hash, raw), = conn.execute("select revision,record_hash,payload_json from visual_supervision")
record = sv.VisualSupervisionRecord.from_json(raw)

def original(rec):
    definition = sv.VisualSupervisionDefinition.from_payload(rec.to_payload()["definition"])
    return definition.to_payload(), rec.to_payload()["revision"], sv.digest(rec.to_payload())

def candidate(rec):
    return rec.definition.to_payload(), rec.revision, rec.digest()

expected = original(record)
assert expected[1:] == (revision, record_hash)
samples = {"original": [], "candidate": []}
sv._supervision_fields.cache_clear()
for i in range(7):
    for getter in ((original,candidate) if i%2 == 0 else (candidate,original)):
        start = perf_counter()
        value = getter(record)
        samples[getter.__name__].append(1000*(perf_counter()-start))
        assert value == expected
reformatted = sv.VisualSupervisionRecord._from_verified_json(" " + raw)
assert candidate(reformatted) == expected
value = candidate(record)
value[0].clear()
assert candidate(record) == expected
altered = json.loads(raw)
altered["revision"] += 1
changed = sv.canonical(altered)
fields = sv._supervision_fields(changed)
assert fields.revision == revision+1 and fields.record_hash != record_hash
try:
    sv.VisualSupervisionRecord.from_json(changed)
except ValueError as error:
    assert "cannot reproduce" in str(error)
else:
    raise AssertionError("forged revision admitted")
print(json.dumps(dict(record_bytes=len(raw.encode()),revision=revision,record_sha256=record_hash,
                      matched=True,detached=True,reformatted_match=True,changed_revision_rejected=True,
                      cold_candidate_ms=samples["candidate"][0],warmed_samples=6,
                      warmed_median_ms={k:statistics.median(v[1:]) for k,v in samples.items()}),indent=2))
