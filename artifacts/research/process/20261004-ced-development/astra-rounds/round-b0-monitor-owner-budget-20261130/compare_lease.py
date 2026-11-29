"""CPU experiment on a disposable ordinary UTC job. No production reader is replaced."""
from collections import Counter
from contextlib import closing
from dataclasses import replace
from datetime import UTC, datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
from statistics import median
from tempfile import TemporaryDirectory
from threading import get_ident
from time import perf_counter_ns

from tests.test_visual_worker_owner import read, running

HERE=Path(__file__).resolve().parent
PLAN=json.loads((HERE/"plan.json").read_bytes())
TABLES=("simulation_jobs","simulation_job_leases","simulation_job_attempts")


def pinned(path,pin):
    assert hashlib.sha256(path.read_bytes()).hexdigest()==pin,path


class SingleRowComparison:
    """Only cache successful one-job, one-lease, one-attempt views on the issuing reader."""
    def __init__(self,job):
        self.job=job
        self.repo=job[0]
        self.thread=get_ident()
        self.pid=os.getpid()
        self.owner=None
        self.last=None
        self.match_sql=None
        self.hits=0
        self.fallbacks=0
        self.temp_bytes=0
        self.args=(job[1].job_id,job[1].run_id,job[1].run_id)
        self.queries=(
            "SELECT j.* FROM main.simulation_jobs j WHERE j.job_id=?",
            "SELECT l.* FROM main.simulation_job_leases l JOIN main.simulation_jobs j ON j.job_id=l.job_id WHERE j.run_id=?",
            "SELECT a.* FROM main.simulation_job_attempts a WHERE a.run_id=?")

    def __call__(self,now):
        repo=self.repo
        if self.pid!=os.getpid() or self.thread!=get_ident():
            raise RuntimeError("diagnostic reader owner changed")
        if repo._teacher_checkpoint_snapshot() is not None or getattr(repo._transactions,"connection",None) is not None:
            self.fallbacks+=1
            return read(self.job,now=now)
        seed=None
        with repo._visual_worker_lease_read():
            conn=repo._teacher_checkpoint_connection()
            if (self.last is not None and self.owner is conn and self.started<=now<self.last.expires_at
                and conn.execute(self.match_sql,self.args).fetchone()[0]==1):
                self.hits+=1
                return replace(self.last,observed_at=now)
            self.fallbacks+=1
            result=read(self.job,now=now)
            if conn is None:
                return result
            sets=[conn.execute(q,(arg,)).fetchall() for q,arg in zip(self.queries,self.args,strict=True)]
            if all(len(s)==1 and all(isinstance(v,(int,str,bytes)) or v is None for v in s[0]) for s in sets):
                seed=[s[0] for s in sets]
        # The authenticated read scope rolls back on exit (including any TEMP writes).
        # Populate session-local TEMP from that successful detached seed, outside the scope.
        # A writer can change the main store now; the next snapshot compares it afresh.
        self.last=None
        if seed is not None and getattr(repo._teacher_reads,"reader",None) is not None:
            clauses=[]
            for i,(row,query) in enumerate(zip(seed,self.queries,strict=True)):
                names=[('"'+n.replace('"','""')+'"') for n in row.keys()]
                tab=f"fixture{i}"
                conn.execute(f"DROP TABLE IF EXISTS temp.{tab}")
                conn.execute(f"CREATE TEMP TABLE {tab}("+",".join(names)+")")
                conn.execute(f"INSERT INTO temp.{tab} VALUES("+",".join("?" for _ in names)+")",tuple(row))
                tests=[f"(typeof(a.{n})=typeof(b.{n}) AND a.{n} COLLATE BINARY IS b.{n} COLLATE BINARY)" for n in names]
                # Both row sets must have cardinality one. Empty/duplicate/changed row forces fallback.
                clauses.append(f"(SELECT COUNT(*)=1 AND COALESCE(MIN("+ " AND ".join(tests)+
                               f"),0) FROM ({query}) a CROSS JOIN temp.{tab} b)")
            self.match_sql="SELECT "+" AND ".join(clauses)
            self.owner=conn
            self.last=result
            self.started=datetime.fromisoformat(seed[2]["started_at"])
            self.temp_bytes=max(self.temp_bytes,conn.execute("PRAGMA temp.page_count").fetchone()[0]*
                                conn.execute("PRAGMA temp.page_size").fetchone()[0])
        return result


def run():
    for name,h in PLAN["inputs_sha256"].items():
        pinned(Path(name),h)
    old=HERE.parent/"round-b0-hover-critical-budget-20261130/preflight-amendment.json"
    evidence=json.loads(old.read_bytes())
    db=Path(evidence["source_directory"])/"jobs.sqlite"
    pinned(db,evidence["observed_now"]["jobs.sqlite"]["historical_receipt_pin"])
    with TemporaryDirectory() as folder:
        root=Path(folder)
        copy=root/"archived-main.sqlite"
        shutil.copyfile(db,copy)
        cols=["draft_json","manifest_json","artifact_paths_json","provenance_json","blocker_codes_json"]
        with closing(sqlite3.connect(copy.as_uri()+"?mode=ro&immutable=1",uri=True)) as src:
            payload,=src.execute("SELECT "+",".join(cols)+" FROM simulation_jobs").fetchall()
        job=running.__wrapped__(root)
        repo=job[0]
        fixed=datetime.now(UTC)
        def outcome(fn):
            try:
                value=fn()
                return value
            except (ValueError,RuntimeError,KeyError) as e:
                return (type(e).__name__,str(e))
        with closing(sqlite3.connect(repo.database_path,isolation_level=None)) as writer:
            writer.execute("UPDATE simulation_jobs SET "+",".join(k+"=?" for k in cols),payload)
            with repo._teacher_checkpoint_lifecycle(repo._teacher_checkpoint_database()):
                candidate=SingleRowComparison(job)
                gold=read(job,now=fixed)
                assert candidate(fixed)==candidate(fixed)==gold and candidate.hits==1
                controls=[]
                def compare(name,now):
                    actual=outcome(lambda:candidate(now))
                    expected=outcome(lambda:read(job,now=now))
                    assert actual==expected,name
                    controls.append({"case":name,"outcome":type(actual).__name__ if not isinstance(actual,tuple) else actual[0]})
                    return actual
                compare("expiry_without_write",gold.expires_at)
                compare("before_attempt_start",fixed-timedelta(days=1))
                writer.execute("BEGIN")
                writer.execute("UPDATE simulation_jobs SET cancel_requested=1")
                assert compare("uncommitted_cancel",fixed)==gold
                writer.rollback()
                assert compare("rollback",fixed)==gold
                for name,table,col,value in [
                        ("committed_cancel","simulation_jobs","cancel_requested",1),
                        ("release","simulation_job_leases","released_at",fixed.isoformat()),
                        ("ended_attempt","simulation_job_attempts","ended_at",fixed.isoformat()),
                        ("corrupt_original_json","simulation_jobs","draft_json","{"),
                        ("wrong_sql_storage_type","simulation_jobs","run_id",sqlite3.Binary(b"source-run")),
                        ("changed_heartbeat","simulation_job_leases","heartbeat_at",fixed.isoformat())]:
                    prev=writer.execute(f"SELECT {col} FROM {table}").fetchone()[0]
                    writer.execute(f"UPDATE {table} SET {col}=?",(value,))
                    observed=compare(name,fixed)
                    if name=="changed_heartbeat":
                        assert observed.lease_state_hash!=gold.lease_state_hash
                    else:
                        assert isinstance(observed,tuple)
                    writer.execute(f"UPDATE {table} SET {col}=?",(prev,))
                    assert compare(name+"_restored",fixed)==gold
                groups=[]
                for shape in ("unchanged","between_reads_heartbeat"):
                    for batch in range(3):
                        for variant in (("original","candidate") if batch%2==0 else ("candidate","original")):
                            start=perf_counter_ns()
                            cache=SingleRowComparison(job)
                            reader=(lambda t:read(job,now=t)) if variant=="original" else cache
                            durations=[]
                            commits=[]
                            for i in range(240):
                                stamp=perf_counter_ns()
                                first=reader(fixed)
                                if shape=="between_reads_heartbeat" and i%16==0:
                                    before=perf_counter_ns()
                                    writer.execute("UPDATE simulation_job_leases SET heartbeat_at=?",
                                                   ((fixed+timedelta(microseconds=i+batch*1000)).isoformat(),))
                                    commits.append(perf_counter_ns()-before)
                                second=reader(fixed)
                                durations.append(perf_counter_ns()-stamp)
                                assert first.job_state_hash==second.job_state_hash==gold.job_state_hash
                                assert first.attempt_state_hash==second.attempt_state_hash==gold.attempt_state_hash
                                if commits and i%16==0:
                                    assert first.lease_state_hash!=second.lease_state_hash
                            groups.append({"shape":shape,"batch":batch,"variant":variant,"pairs":len(durations),
                                           "wall_ns":perf_counter_ns()-start,"pair_observations_ns":durations,
                                           "writer_commit_ns":commits,"hits":cache.hits,"fallbacks":cache.fallbacks,
                                           "peak_temp_allocated_bytes":cache.temp_bytes})
                return {"source_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                        "archived_static_payload_sizes":[len(str(v).encode()) for v in payload],
                        "controls":controls,"groups":groups,"actual_run":False}


if __name__=="__main__":
    print(json.dumps(run(),separators=(",",":")))
