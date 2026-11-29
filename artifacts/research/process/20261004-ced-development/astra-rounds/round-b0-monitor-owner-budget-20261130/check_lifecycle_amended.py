"""Test exact row-set qualification and release of the first publication lock."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import UTC,datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
from tempfile import TemporaryDirectory
from threading import Event
from time import perf_counter_ns

from compare_lease import SingleRowComparison,running,read


def status(fn):
    try:
        return ("ok",fn())
    except (RuntimeError,ValueError,KeyError) as e:
        return (type(e).__name__,str(e))


def run():
    results={}
    with TemporaryDirectory() as tmp:
        job=running.__wrapped__(Path(tmp))
        repo=job[0]
        fixed=datetime.now(UTC)
        with repo._teacher_checkpoint_lifecycle(repo._teacher_checkpoint_database()):
            cache=SingleRowComparison(job)
            gold=cache(fixed)
            assert gold==cache(fixed)
            with ThreadPoolExecutor(max_workers=1) as pool:
                assert pool.submit(lambda:status(lambda:cache(fixed))[0]).result()=="RuntimeError"
                results["foreign_thread"]="rejected"
                waiting=Event()
                peer=pool.submit(type(repo),repo.database_path).result()
                def cancel():
                    begin=perf_counter_ns()
                    waiting.set()
                    with peer.publication_guard(),closing(sqlite3.connect(repo.database_path)) as db:
                        acquired=perf_counter_ns()
                        db.execute("UPDATE simulation_jobs SET cancel_requested=1")
                        db.commit()
                        committed=perf_counter_ns()
                    return [begin,acquired,committed]
                with repo.publication_guard():
                    acquired_by_reader=perf_counter_ns()
                    assert cache(fixed)==gold
                    future=pool.submit(cancel)
                    assert waiting.wait(2)
                    release_by_reader=perf_counter_ns()
                marks=future.result(timeout=3)
                second_read=perf_counter_ns()
                assert acquired_by_reader<=marks[0]<=release_by_reader<=marks[1]<=marks[2]<=second_read
                assert status(lambda:cache(fixed))==status(lambda:read(job,now=fixed))
                assert status(lambda:cache(fixed))[0]=="ValueError"
                results["guarded_peer_cancel_between_reads"]={"request_acquire_commit_ns":marks,"reader_acquire_release_ns":[acquired_by_reader,release_by_reader],"second_read_ns":second_read,"second_read":"rejected"}
            with closing(sqlite3.connect(repo.database_path,isolation_level=None)) as db:
                db.execute("UPDATE simulation_jobs SET cancel_requested=0")
                assert cache(fixed)==gold
                cols=[r[1] for r in db.execute("PRAGMA table_info(simulation_job_leases)")]
                vals=list(db.execute("SELECT * FROM simulation_job_leases").fetchone())
                vals[cols.index("lease_id")]="extra-lease"
                db.execute("INSERT INTO simulation_job_leases VALUES("+",".join("?" for _ in vals)+")",vals)
                a=status(lambda:cache(fixed))
                assert a==status(lambda:read(job,now=fixed)) and a[0]=="ValueError"
                results["second_live_lease"]="rejected"
                db.execute("DELETE FROM simulation_job_leases WHERE lease_id='extra-lease'")
                assert cache(fixed)==gold
                cols=[r[1] for r in db.execute("PRAGMA table_info(simulation_job_attempts)")]
                vals=list(db.execute("SELECT * FROM simulation_job_attempts").fetchone())
                vals[cols.index("attempt")]+=1
                db.execute("INSERT INTO simulation_job_attempts VALUES("+",".join("?" for _ in vals)+")",vals)
                a=status(lambda:cache(fixed))
                assert a==status(lambda:read(job,now=fixed)) and a[0]=="ValueError"
                results["second_open_attempt"]="rejected"
                db.execute("DELETE FROM simulation_job_attempts WHERE attempt=?",(vals[cols.index("attempt")],))
                assert cache(fixed)==gold
                # The registered candidate must observe all columns. A newly added nullable
                # column changes the shape even if the old original model currently ignores it.
                before=cache.hits
                db.execute("ALTER TABLE simulation_job_leases ADD COLUMN fixture_extension TEXT")
                first=cache(fixed)
                db.execute("UPDATE simulation_job_leases SET fixture_extension='changed'")
                second=cache(fixed)
                assert first==second==read(job,now=fixed)
                results["changed_schema"]={"new_column":"fixture_extension","unqualified_hits":cache.hits-before,
                                           "old_and_new_public_lease_results_equal":True}
                assert results["changed_schema"]["unqualified_hits"]==2
    return {"source_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "results":results,"decision":"REJECT_EXACT_ROWSET_PROTOTYPE","real_lease_semantic_bypass_observed":False}


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
