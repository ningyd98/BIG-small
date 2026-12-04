"""Exercise the development read against real SQLite writers and file identities."""

from contextlib import closing
from dataclasses import replace
from datetime import timedelta
import hashlib
import json
import os
from pathlib import Path
import select
import sqlite3
import statistics
import subprocess
import sys
import time
from unittest.mock import patch

from cloud_edge_robot_arm.research.freeze_evidence import verify_role_probe_evidence
from cloud_edge_robot_arm.research.pilot_worker import PILOT_WORKER_SOURCE_PATHS
from cloud_edge_robot_arm.vision.worker_owner import pin_worker_source_inventory

from probe_owner import CLOCK, RELEASE, Fixture, SourceRefusal, canonical, db, schema_identity


def write_receipt(data):
    print(json.dumps(data, sort_keys=True, allow_nan=False), flush=True)


def read(path):
    return json.loads(path.read_bytes())


def reopen(database):
    return sqlite3.connect(database, isolation_level=None, timeout=8)


def writer(args):
    kind, database, job_id, lease_id, *extra = args
    path = Path(database)
    receipt = {"mode": kind, "start_ns": time.monotonic_ns()}
    write_receipt({"child_before_writer": receipt["start_ns"]})

    if kind in {"replace", "aba", "lock_replace", "wal_replace", "root_rename"}:
        if kind in {"replace", "aba"}:
            alternate = Path(extra[0])
            old_temp = path.with_name("prior.sqlite")
            before = path.stat().st_ino
            path.rename(old_temp)
            alternate.rename(path)
            receipt["transient_identity_changed"] = path.stat().st_ino != before
            if kind == "aba":
                path.rename(alternate)
                old_temp.rename(path)
                receipt["restored_original_identity"] = path.stat().st_ino == before
        elif kind == "root_rename":
            path.parent.rename(path.parent.with_name(path.parent.name + "-renamed"))
        else:
            suffix = ".publication.lock" if kind == "lock_replace" else "-wal"
            tracked = path.with_name(path.name + suffix)
            alternate = tracked.with_name(tracked.name + "-new")
            alternate.write_bytes(tracked.read_bytes())
            os.replace(alternate, tracked)
    elif kind == "uncoordinated":
        with closing(reopen(path)) as conn:
            conn.execute("UPDATE release_fixture SET revoked=1 WHERE id=1")
    else:
        repo = db.SQLiteSimulationJobRepository(path)
        # All cooperative operations include the same real publication lock.
        with repo.publication_guard():
            if kind == "cancel":
                assert repo.request_cancel(job_id).cancel_requested
            elif kind == "release":
                repo.release_lease(lease_id)
            elif kind == "finish":
                repo.finish_attempt(job_id, attempt=int(extra[0]), result="FAILED",
                                    error="software fixture", artifact_paths={})
            elif kind == "heartbeat":
                repo.heartbeat_lease(lease_id, lease_ttl_seconds=180)
            else:
                values = {
                    "revoke": "UPDATE release_fixture SET revoked=1 WHERE id=1",
                    "wrong_gen": "UPDATE release_fixture SET generation='foreign' WHERE id=1",
                    "absent_gen": "DELETE FROM release_fixture WHERE id=1",
                    "drop_table": "DROP TABLE simulation_metrics",
                    "extra_trigger": "CREATE TRIGGER extra_ddl BEFORE UPDATE ON release_fixture BEGIN SELECT 1; END",
                    "missing_migration_table": "DROP TABLE simulation_schema_migrations",
                    "another_attempt": "INSERT INTO simulation_job_attempts SELECT job_id,run_id,attempt+1,worker_id,started_at,ended_at,result,error,artifact_paths_json FROM simulation_job_attempts",
                    "another_lease": "INSERT INTO simulation_job_leases SELECT 'another-lease',job_id,worker_id,acquired_at,expires_at,heartbeat_at,released_at FROM simulation_job_leases",
                }
                with closing(reopen(path)) as conn:
                    conn.execute(values[kind])
    receipt["commit_ns"] = time.monotonic_ns()
    write_receipt(receipt)


def verified_release():
    manifest = read(Path("/control/release-files.json"))
    sources = read(Path("/control/prior-inventory.json"))["actual"]
    assert len(manifest) == 674 and len(sources) == 54
    actual = {str(p.relative_to(RELEASE)):hashlib.sha256(p.read_bytes()).hexdigest()
              for p in RELEASE.rglob("*") if p.is_file()}
    assert actual == manifest and all(manifest[p] == value for p, value in sources.items())
    assert dict(pin_worker_source_inventory(RELEASE, sources,
                     required_paths=PILOT_WORKER_SOURCE_PATHS)) == sources
    scope = verify_role_probe_evidence(Path("/nominal"))
    assert scope["available"] and scope["scope"] == "NOMINAL_PROBE_ONLY"
    report = scope["report"]
    inventories = (report["bundle"]["cloud_snapshot"]["source_hashes"],
                   report["edge_snapshot"]["source_hashes"], report["device_source_hashes"])
    assert tuple(map(len, inventories)) == (15, 5, 13)
    assert all(sources[k] == value for part in inventories for k,value in part.items())
    assert report["bundle"]["cloud_snapshot"]["model_id"] == "gpt-6.2-sol"
    return {"role_bundle_hash":report["bundle_hash"], "sources_sha256":canonical(sources),
            "release_files_sha256":canonical(manifest), "production_required":len(PILOT_WORKER_SOURCE_PATHS)}


def rejection(call):
    try:
        call()
    except ValueError as error:
        return {"type":type(error).__name__, "reason":str(error)}
    return None


def same_values(fixture, now):
    old = fixture.legacy(now)
    new = fixture.observe(now)[0]
    assert old == new and old.to_payload() == new.to_payload() and old.digest() == new.digest()
    return old


def measure(fixture, sequence):
    operations = {"A":fixture.legacy,"B":fixture.observe}

    def batch(fn):
        start = time.perf_counter_ns()
        for _ in range(18):
            fn(CLOCK())
        return time.perf_counter_ns()-start

    cold = {letter:batch(operations[letter]) for letter in sequence}
    for _ in range(3):
        for letter in sequence:
            batch(operations[letter])
    samples = {letter:[] for letter in sequence}
    for _ in range(12):
        for letter in sequence:
            samples[letter].append(batch(operations[letter]))
    return cold, samples


def sql_trace(fixture):
    summary = {"legacy":{"connections":0,"statements":[]}, "snapshot":{"connections":0,"statements":[]}}
    default_connect = sqlite3.connect
    trace = summary["legacy"]

    def traced_connect(*args, **kwargs):
        conn = default_connect(*args, **kwargs)
        trace["connections"] += 1
        conn.set_trace_callback(lambda line: trace["statements"].append(line.strip().split()[0]))
        return conn

    with patch.object(sqlite3, "connect", traced_connect):
        fixture.legacy(CLOCK())
    fixture.observe(CLOCK(), trace=summary["snapshot"])
    assert summary["legacy"]["connections"] > 1
    assert summary["snapshot"]["connections"] == 1
    return summary


def spawn_writer(fixture, kind, extra=()):
    ids = fixture.ids
    command = [sys.executable, "-B", __file__, "write", kind, str(fixture.db), ids.job_id,
               ids.lease_id, *map(str, extra)]
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    assert select.select([process.stdout], [], [], 8)[0], "writer did not reach its start signal"
    start = json.loads(process.stdout.readline())["child_before_writer"]
    return process,start


def finish_writer(process):
    out,error = process.communicate(timeout=12)
    assert process.returncode == 0, error
    assert error == ""
    return json.loads(out)


def run_write(fixture, kind, extra=()):
    child, _ = spawn_writer(fixture, kind, extra)
    return finish_writer(child)


def cooperative_mutations(fixture):
    results = {}
    for mode in ("heartbeat","revoke","cancel","release","finish"):
        with managed_fixture(fixture.path.parent / mode, fixture.role) as slot:
            expected = same_values(slot,CLOCK())
            child = None
            start = None

            def held_read():
                nonlocal child,start
                child,start = spawn_writer(slot,mode,(slot.attempt,))
                assert not select.select([child.stdout],[],[],0.12)[0], "cooperative writer escaped publication lock"
                assert child.poll() is None

            try:
                observed, snapshot_ns, read_checked_ns = slot.observe(CLOCK(), after_snapshot=held_read)
                assert child is not None
                writer_row = finish_writer(child)
            finally:
                if child is not None and child.poll() is None:
                    child.kill()
                    child.wait()
            assert snapshot_ns <= start <= read_checked_ns < writer_row["commit_ns"]
            assert observed.lease_state_hash == expected.lease_state_hash
            legacy = rejection(lambda:slot.legacy(CLOCK()))
            current = rejection(lambda:slot.observe(CLOCK()))
            if mode == "heartbeat":
                assert legacy is None and current is None
                heartbeat = same_values(slot,CLOCK())
                assert heartbeat.lease_state_hash != expected.lease_state_hash
            elif mode == "revoke":
                assert legacy is None and current and current["type"] == "SourceRefusal"
            else:
                assert legacy and current and legacy["reason"] == current["reason"]
            results[mode] = dict(writer_row=writer_row, snapshot_ns=snapshot_ns,
                                 guarded_before_return_ns=read_checked_ns,
                                 legacy_next=legacy, snapshot_next=current)
    return results


def managed_fixture(path, role):
    return closing(Fixture(path,role))


def root_lock_refusal(mode, error, path, expected_directory, mutation, *, error_before):
    original_lock = path / "jobs.sqlite.publication.lock"
    moved_root = path.with_name(path.name + "-renamed")
    assert mode == "root_rename" and mutation.get("mode") == mode and mutation.get("commit_ns")
    assert error_before and error_before["type"] == "SourceRefusal"
    assert type(error) is FileNotFoundError and error.errno == 2
    assert Path(error.filename) == original_lock
    assert not path.exists() and (moved_root / original_lock.name).is_file()
    moved = moved_root.stat()
    assert (moved.st_dev, moved.st_ino) == expected_directory[1:3]
    return dict(type=type(error).__name__, errno=error.errno, path=str(original_lock),
                reason=str(error), stage="publication_guard_open")


def path_controls(root,role):
    results = {}
    for mode in ("replace", "aba", "lock_replace","wal_replace","root_rename","uncoordinated"):
        with managed_fixture(root / mode,role) as fixture:
            prev = same_values(fixture,CLOCK())
            extra = []
            if mode in {"replace", "aba"}:
                alternate=fixture.path/"replacement.sqlite"
                with closing(reopen(alternate)) as copy:
                    fixture.keep_sidecars.backup(copy)
                alternate_repo = db.SQLiteSimulationJobRepository(alternate)
                alternate_repo.release_lease(fixture.ids.lease_id)
                extra=[alternate]
            mutation = {}

            def after_read():
                mutation.update(run_write(fixture,mode,extra))

            error=rejection(lambda:fixture.observe(CLOCK(),after_snapshot=after_read))
            if mode in {"aba","uncoordinated"}:
                assert error is None
            else:
                assert error and error["type"] == "SourceRefusal"
            if mode == "root_rename":
                error_at_read = error
                try:
                    fixture.observe(CLOCK())
                except FileNotFoundError as followup_error:
                    post = root_lock_refusal(mode, followup_error, fixture.path, fixture.identities[1], mutation, error_before=error_at_read)
                else:
                    raise AssertionError("the moved fixture root still allowed a new observation")
            else:
                post = rejection(lambda:fixture.observe(CLOCK()))
            if mode == "aba":
                assert mutation["transient_identity_changed"] and mutation["restored_original_identity"]
                assert prev.lease_state_hash == same_values(fixture,CLOCK()).lease_state_hash and post is None
            else:
                assert post
            results[mode] = dict(at_read=error,next_read=post,writer=mutation)
    return results


def known_boundaries(root, role):
    cases={}
    with managed_fixture(root / "boundary",role) as baseline:
        same_values(baseline,baseline.lease_expires_at - timedelta(microseconds=1))
        for delta in (0,1):
            now = baseline.lease_expires_at + timedelta(microseconds=delta)
            a=rejection(lambda:baseline.legacy(now)); b=rejection(lambda:baseline.observe(now))
            assert a == b and a
            cases[f"expiry_{delta}_microsecond"]=a
        for field in ("worker_id","run_id","lease_id","job_id"):
            wrong = replace(baseline.ids,**{field:"foreign"})
            now=CLOCK()
            a=rejection(lambda:baseline.legacy(now,ids=wrong))
            b=rejection(lambda:baseline.observe(now,ids=wrong))
            assert a == b and a
            cases[field]=a
    for mutation in ("another_attempt","another_lease","wrong_gen","absent_gen"):
        with managed_fixture(root/mutation,role) as case:
            run_write(case,mutation)
            a=rejection(lambda:case.legacy(CLOCK()))
            b=rejection(lambda:case.observe(CLOCK()))
            assert b
            if mutation.startswith("another_"):
                assert a and a == b
            else:
                assert a is None and b["type"] == "SourceRefusal"
            cases[mutation]=dict(baseline=a,candidate=b)
    return cases


def ddl_controls(root, role):
    results={}
    for mode in ("drop_table","extra_trigger"):
        with (
            managed_fixture(root/(mode+"-old"),role) as old,
            managed_fixture(root/(mode+"-new"),role) as new,
        ):
            for fixture in (old,new):
                run_write(fixture,mode)
            assert schema_identity(old.keep_sidecars)==schema_identity(new.keep_sidecars)
            old_result = rejection(lambda:old.legacy(CLOCK()))
            new_result = rejection(lambda:new.observe(CLOCK()))
            assert old_result is None and new_result and new_result["reason"]=="registered SQLite schema changed"
            old_exists = bool(old.keep_sidecars.execute(
                "SELECT 1 FROM sqlite_schema WHERE type='table' AND name='simulation_metrics'"
            ).fetchone())
            new_exists = bool(new.keep_sidecars.execute(
                "SELECT 1 FROM sqlite_schema WHERE type='table' AND name='simulation_metrics'"
            ).fetchone())
            if mode == "drop_table":
                assert old_exists and not new_exists
            results[mode]=dict(legacy=old_result,candidate=new_result,table_post=[old_exists,new_exists])
    return results


def main(root, sequence):
    role=verified_release()
    with managed_fixture(root/"timing",role) as fixture:
        stable=same_values(fixture,CLOCK())
        cold,batches=measure(fixture,sequence)
        sql=sql_trace(fixture)
        stable_after=same_values(fixture,CLOCK())
        assert stable.lease_state_hash == stable_after.lease_state_hash
        cooperative=cooperative_mutations(fixture)
    results={
        "role":role,"source_control":{"scope":"COOPERATIVE_SOFTWARE_FIXTURE", "order":sequence,
                                      "source_mount_read_only":True,"source_files":674,"worker_files":54},
        "cold_ns":cold,"batches_ns":batches,"sql_trace":sql,"cooperative":cooperative,
        "path_controls":path_controls(root,role), "identity_and_expiry":known_boundaries(root,role),
        "ddl":ddl_controls(root,role), "formal_samples":0,"physical_steps":0,"cloud_requests":0,
    }
    write_receipt(results)


if __name__ == "__main__":
    if sys.argv[1] == "write":
        writer(sys.argv[2:])
    else:
        main(Path(sys.argv[1]),sys.argv[2])
