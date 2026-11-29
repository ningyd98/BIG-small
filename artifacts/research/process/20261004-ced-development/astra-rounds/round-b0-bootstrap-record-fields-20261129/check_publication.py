"""Evaluate the archived repository read at both sides of the binding deadline."""
import hashlib
import json
import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import RLock
from types import FunctionType
from unittest.mock import patch

from cloud_edge_robot_arm.repositories.event_autonomy import visual_owner
from cloud_edge_robot_arm.repositories.event_autonomy.sqlite import SQLiteEventAutonomyRepository

here = Path(__file__).resolve().parent
plan = json.loads((here / "plan.json").read_bytes())
database, = [Path(f) for f in plan["evidence_sha256"] if f.endswith("events.sqlite") and "worker-active-state-read" in f]
assert hashlib.sha256(database.read_bytes()).hexdigest() == plan["evidence_sha256"][str(database)]
with sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True) as conn:
    conn.row_factory = sqlite3.Row
    repo = object.__new__(SQLiteEventAutonomyRepository)
    repo._conn = conn
    repo._write_lock = RLock()
    task, = conn.execute("select distinct task_id from visual_owner_publications").fetchall()
    task_id = task[0]
    record = repo._visual_record_locked(task_id)
    binding = record.to_payload()["grounding"]
    start, end = (datetime.fromisoformat(binding[k]) for k in ("created_at", "valid_until"))
    micro = timedelta(microseconds=1)
    class HistoricalUTC(datetime):
        @classmethod
        def now(cls, tz=None):
            assert tz is UTC
            return instant

    native = visual_owner.current_publication
    historical = FunctionType(native.__code__, dict(native.__globals__, datetime=HistoricalUTC),
                              native.__name__, native.__defaults__, native.__closure__)
    historical.__kwdefaults__ = native.__kwdefaults__
    results = []
    for instant, expected in [(start-micro, False), (start, True), (end-micro, True), (end, False), (end+micro, False)]:
        with patch.object(visual_owner, "current_publication", historical):
            checked = repo.get_visual_owner_publication(task_id)
        assert (checked is not None) == expected
        if checked:
            assert checked.digest() == record.digest()
        results.append(dict(at=instant.isoformat(), accepted=expected))
    print(json.dumps(dict(revision=record.owner_revision, publication=record.digest(), checks=results), indent=2))
