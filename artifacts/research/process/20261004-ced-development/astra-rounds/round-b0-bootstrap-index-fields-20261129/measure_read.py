"""Read the previous run's exact bootstrap row on a private disposable SQLite copy."""
import hashlib
import json
import shutil
import sqlite3
import tempfile
from dataclasses import asdict
from pathlib import Path
from statistics import median
from time import monotonic_ns

from cloud_edge_robot_arm.repositories.event_autonomy.sqlite import SQLiteEventAutonomyRepository

plan = json.loads(Path(__file__).with_name("plan.json").read_bytes())
db, = [Path(f) for f in plan["evidence_sha256"] if f.endswith("/events.sqlite") and "b0-supervision-read-copy-01/" in f]
assert hashlib.file_digest(db.open("rb"), "sha256").hexdigest() == plan["evidence_sha256"][str(db)]
with tempfile.TemporaryDirectory() as root:
    copy = Path(root) / "events.sqlite"
    shutil.copyfile(db, copy)
    with sqlite3.connect(copy) as conn:
        (key, sha), = conn.execute("select bootstrap_id,record_hash from visual_bootstraps")
    repo = SQLiteEventAutonomyRepository(copy)
    times = []
    for _ in range(31):
        start = monotonic_ns()
        row = repo.get_visual_bootstrap(key)
        if hasattr(type(row), "episode_id"):
            fields = [row.episode_id, asdict(row.verification_limits), row.task_deadline_at.isoformat()]
        else:
            fields = [row.definition.episode_id, asdict(row.definition.verification_limits), row.task_deadline_at.isoformat()]
        times.append((monotonic_ns()-start)/1e6)
        assert row.digest() == sha and row.terminal_reason == "original_adopted"
    repo.close()
print(json.dumps(dict(fields=fields,record_hash=sha,median_ms=median(times),durations_ms=times),indent=2))
