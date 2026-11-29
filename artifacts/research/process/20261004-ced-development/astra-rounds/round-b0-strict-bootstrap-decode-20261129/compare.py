"""Alternate the registered original and candidate on identical sealed SQLite source bytes."""
import hashlib
import json
from pathlib import Path
import sqlite3
import statistics
import subprocess
import time

from cloud_edge_robot_arm.repositories.event_autonomy import visual_bootstrap as module

here = Path(__file__).resolve().parent
plan = json.loads((here/"plan.json").read_bytes())
filename = "src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py"
original = subprocess.check_output(["git","show",plan["baseline"]+":"+filename])
assert hashlib.sha256(original).hexdigest() == plan["source_sha256"][filename]
# Reuse unchanged module dependencies and only compile the original function body.
source = original.decode().split("def _load(",1)[1].split("\ndef _model[",1)[0]
namespace = vars(module).copy()
exec("def _load("+source,namespace)
old,new=namespace["_load"],module._load
dbfile,=Path("cache/research/raw/20261129-b0-post-capture-latency-01").rglob("events.sqlite")
with sqlite3.connect(dbfile.resolve().as_uri()+"?mode=ro",uri=True) as db:
    raw,=db.execute("select payload_json from visual_bootstraps").fetchone()
assert old(raw)==new(raw)
samples={old:[],new:[]}
for i in range(15):
    for f in ((old,new) if i%2==0 else (new,old)):
        start=time.perf_counter()
        for _ in range(10):
            f(raw)
        samples[f].append((time.perf_counter()-start)/10)
print(json.dumps(dict(payload_sha256=hashlib.sha256(raw.encode()).hexdigest(),bytes=len(raw.encode()),
    median_original_ms=1000*statistics.median(samples[old]),median_candidate_ms=1000*statistics.median(samples[new]),
    groups_per_version=15,decodes_per_group=10),indent=2))
