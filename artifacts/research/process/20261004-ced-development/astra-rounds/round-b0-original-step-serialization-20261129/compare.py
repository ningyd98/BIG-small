"""Compare the same archived original in separate baseline and candidate processes."""
import hashlib
import json
import sqlite3
import statistics
import subprocess
import sys
import time
from pathlib import Path
from types import ModuleType

from cloud_edge_robot_arm.repositories.event_autonomy.visual_owner import canonical, original_from_payload

here = Path(__file__).resolve().parent
plan = json.loads((here / "plan.json").read_bytes())
name = "cloud_edge_robot_arm.vision.owner_registration"
source = "src/cloud_edge_robot_arm/vision/owner_registration.py"
mode = sys.argv[1]
if mode == "baseline":
    data = subprocess.check_output(["git", "show", plan["baseline"] + ":" + source])
    assert hashlib.sha256(data).hexdigest() == (plan["source_sha256"] | plan["evidence_sha256"])[source]
    module = ModuleType(name)
    module.__file__ = source
    sys.modules[name] = module
    exec(compile(data, source, "exec"), module.__dict__)
else:
    assert mode == "candidate"

database, = Path("cache/research/raw/20261129-b0-strict-bootstrap-decode-01").rglob("events.sqlite")
with sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True) as db:
    (stored,), = db.execute("select payload_json from visual_original_plans")
payload = json.loads(stored)
samples = []
for _ in range(21):
    start = time.perf_counter()
    original = original_from_payload(payload)
    digest = original.digest()
    encoded = canonical(original.to_payload())
    samples.append(1000 * (time.perf_counter() - start))
    assert encoded == canonical(payload)
    requirement = next(iter(original.requirements.values()))
    detached = requirement.to_payload()
    detached["original_step"].clear()
    assert requirement.to_payload()["original_step"]
print(json.dumps(dict(mode=mode, payload_sha256=hashlib.sha256(encoded.encode()).hexdigest(),
                      digest=digest, samples=20, median_ms=statistics.median(samples[1:]))))
