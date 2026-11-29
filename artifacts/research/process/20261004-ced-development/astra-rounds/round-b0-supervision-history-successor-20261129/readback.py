"""Exercise the archived legacy supervision transitions in a read-only process."""
import hashlib
import json
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path
from time import perf_counter

from cloud_edge_robot_arm.repositories.event_autonomy import visual_supervision as sv
from cloud_edge_robot_arm.repositories.event_autonomy.sqlite import SQLiteEventAutonomyRepository

here = Path(__file__).resolve().parent
plan = json.loads((here/"plan.json").read_bytes())
pins = plan["inputs"] | json.loads((here/"candidate.json").read_bytes())["modified"]
for name, expected in pins.items():
    assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == expected, name
database, = [Path(k) for k in pins if k.endswith("events.sqlite")]
with sqlite3.connect(database.resolve().as_uri()+"?mode=ro",uri=True) as db:
    db.row_factory = sqlite3.Row
    row, = db.execute("select * from visual_supervision")
    raw = row["payload_json"]
    repo = object.__new__(SQLiteEventAutonomyRepository)
    repo._conn = db
    payload = json.loads(raw)
    history = payload["history"]
    state = sv._start(sv.VisualSupervisionDefinition.from_payload(payload["definition"]))
    for event in history[:-1]:
        state, _ = sv._apply(state, sv.VisualSupervisionTransitionInput.from_payload(event["request"]),
                             datetime.fromisoformat(event["committed_at"]))
    previous = sv.canonical(state)
    assert hashlib.sha256(previous.encode()).hexdigest() == history[-1]["request"]["expected_record_hash"]
    start = perf_counter()
    cold = sv.VisualSupervisionRecord.from_json(raw)
    cold_s = perf_counter()-start
    start = perf_counter()
    warm = sv.VisualSupervisionRecord._read_successor(previous, raw)
    warm_s = perf_counter()-start
    assert cold.to_json() == warm.to_json() == raw and cold.digest() == row["record_hash"]
    prior_digest = hashlib.sha256(previous.encode()).hexdigest()
    repo._visual_supervision_verified_bytes = {row["task_id"]: (
        row["task_id"], row["revision"]-1, row["definition_hash"], prior_digest, previous
    )}
    assert repo._visual_supervision_locked(row["task_id"]).to_json() == raw
    assert repo._visual_supervision_locked(row["task_id"]).to_json() == raw
    bad = []
    for case in ("old_event", "cost", "last_time"):
        altered = json.loads(raw)
        if case == "old_event":
            altered["history"][0]["request"]["event_key"] += "-changed"
        elif case == "cost":
            altered["captures_reserved"] -= 1
        else:
            altered["history"][-1]["committed_at"] = altered["deadline_at"]
        try:
            sv.VisualSupervisionRecord._read_successor(previous, sv.canonical(altered))
        except ValueError:
            bad.append(case)
        else:
            raise AssertionError(case)
    body = history[-1]["request"].copy()
    claim = payload["claims"][body["claim_id"]]
    assert claim["cursor"] == 95 and claim["status"] == "CAPTURED"
    task = row["task_id"]
    prior = repo._visual_record_locked(task)
    ancestor = repo._visual_record_locked(task,prior.owner_revision-1)
    original = repo._visual_original_locked(task, prior.checkpoint.plan_version)
    assert repo._visual_versions_match(original)
    group = repo._visual_verification_group_locked(task)
    body.update(kind="RESERVE_PLAN", expected_revision=row["revision"], expected_record_hash=row["record_hash"],
                observation=None,context=None,event_key=sv.digest(["worker-supervision",body["definition_hash"],"RESERVE_PLAN",body["cursor"]]))
    request = sv.VisualSupervisionTransitionInput.from_payload(body)
    captured = datetime.fromisoformat(claim["observation"]["captured_at"])
    ttl = original.requirements[body["step_id"]].ordinary_ttl_s
    boundary = captured+timedelta(seconds=ttl)
    results=[]
    for us in (-1,0,1):
        now = boundary + timedelta(microseconds=us)
        result = sv.derive_supervision(cold,request,original,prior,ancestor,*group,cancelled=False,now=now)
        assert (result is not None) == (us<=0)
        if result:
            assert result.write_disposition == "NEW_COMMIT" and result.record.revision == cold.revision+1
            assert result.record.to_payload()["claims"][body["claim_id"]]["status"] == "PLAN_PENDING"
        else:
            try:
                sv._apply(cold.to_payload(),request,now)
            except ValueError as error:
                assert str(error) == "supervisor source allowance/frame unavailable"
            else:
                raise AssertionError("missing frame refusal")
        results.append(dict(offset_us=us,accepted=result is not None))
report = dict(record_bytes=len(raw.encode()),revision=row["revision"],record_sha256=row["record_hash"],
              cursor=claim["cursor"],captured_at=captured.isoformat(),capture_completed_at=claim["capture_completed_at"],
              ordinary_ttl_s=ttl,reserved_calls=payload["supervisor_calls_reserved"],max_calls=payload["max_supervisor_calls"],
              controls=bad,boundary=results)
if "--timing" in sys.argv:
    report.update(cold_seconds=cold_s,successor_seconds=warm_s)
print(json.dumps(report,indent=2))
