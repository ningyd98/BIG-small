"""Bound the lease parsing benefit in a disposable worker process, outside native timing."""
from contextlib import ExitStack, closing
from datetime import UTC, datetime
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from unittest.mock import patch

from cloud_edge_robot_arm.simulation_runtime import sqlite_repository as sql
from tests.test_visual_worker_owner import running, read


def reuse(decode):
    # Only this single-threaded diagnostic consumes the model, through read_visual_worker_lease.
    previous = None
    value = None
    def parse(row):
        nonlocal previous, value
        if previous != row:
            value = decode(row)
            previous = row
        return value
    return parse


p = json.loads(Path(__file__).with_name("plan.json").read_bytes())
for f, h in p["inputs"].items():
    assert sha256(Path(f).read_bytes()).hexdigest() == h
source = Path(p["db"]).resolve()
wal = Path(str(source)+"-wal")
assert not wal.exists() or wal.stat().st_size==0
columns = ("draft_json","manifest_json","artifact_paths_json","provenance_json","blocker_codes_json")
with closing(sqlite3.connect(source.as_uri()+"?mode=ro&immutable=1",uri=True)) as archived:
    payload, = archived.execute("SELECT "+",".join(columns)+" FROM simulation_jobs").fetchall()
with TemporaryDirectory() as directory:
    job = running.__wrapped__(Path(directory))
    repo = job[0]
    fixed = datetime.now(UTC)
    groups = []
    with closing(sqlite3.connect(repo.database_path)) as peer:
        peer.execute("UPDATE simulation_jobs SET "+",".join(c+"=?" for c in columns),payload)
        peer.commit()
        expected = read(job,now=fixed)
        with repo._teacher_checkpoint_lifecycle(repo._teacher_checkpoint_database()):
            for candidate in (False,True,True,False):
                with ExitStack() as stack:
                    if candidate:
                        for name in ("_job_from_row","_lease_from_row","_attempt_from_row"):
                            stack.enter_context(patch.object(sql,name,reuse(getattr(sql,name))))
                    assert read(job,now=fixed)==expected
                    times=[]
                    for _ in range(200):
                        start=perf_counter_ns()
                        evidence=read(job,now=fixed)
                        times.append(perf_counter_ns()-start)
                        assert evidence==expected
                    groups.append(dict(candidate=candidate,ns=times,median_us=median(times)/1000))
                    if candidate:
                        # Failing to reparse even a column outside the digest changes error semantics.
                        peer.execute("UPDATE simulation_jobs SET draft_json='{'")
                        peer.commit()
                        try:
                            read(job,now=fixed)
                        except json.JSONDecodeError:
                            pass
                        else:
                            raise AssertionError("malformed peer draft accepted")
                        peer.execute("UPDATE simulation_jobs SET draft_json=?",(payload[0],))
                        peer.commit()
                        assert read(job,now=fixed)==expected
                        hb,=peer.execute("SELECT heartbeat_at FROM simulation_job_leases").fetchone()
                        peer.execute("UPDATE simulation_job_leases SET heartbeat_at=?", (fixed.isoformat(),))
                        peer.commit()
                        assert read(job,now=fixed).lease_state_hash!=expected.lease_state_hash
                        peer.execute("UPDATE simulation_job_leases SET heartbeat_at=?", (hb,))
                        peer.commit()
                        peer.execute("UPDATE simulation_jobs SET cancel_requested=1")
                        peer.commit()
                        try:
                            read(job,now=fixed)
                        except ValueError as exc:
                            assert "job identity/status/lease" in str(exc)
                        else:
                            raise AssertionError("peer cancellation accepted")
                        peer.execute("UPDATE simulation_jobs SET cancel_requested=0")
                        peer.commit()
                        assert read(job,now=fixed)==expected
medians=[median(ns for g in groups if g["candidate"]==v for ns in g["ns"]) for v in (False,True)]
print(json.dumps(dict(groups=groups,median_us=[x/1000 for x in medians],
                      estimated_seconds_at_1576=(medians[0]-medians[1])*1576/1e9,
                      evidence_equal=800,peer_checks_per_candidate_group=["corruption","heartbeat","cancel"]),indent=2))
