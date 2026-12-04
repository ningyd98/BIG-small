"""Supplemental controls against the unchanged owner snapshot implementation."""

from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

from probe_owner import CLOCK, db, migration_rows, schema_identity
from run_owner_cases import managed_fixture, same_values, verified_release, write_receipt


CASES = ("delete_migration", "add_migration", "change_migration")


def object_names(conn):
    return dict(conn.execute(
        "SELECT name,type FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%'"
    ).fetchall())


def read_state(conn):
    names=object_names(conn)
    version=conn.execute("PRAGMA schema_version").fetchone()[0]
    result={
        "schema":list(schema_identity(conn)), "schema_version":version, "objects":len(names),
        "index_kind":names.get("idx_sim_jobs_status_backend"),
        "metrics_kind":names.get("simulation_metrics"), "roles_table":names.get("release_fixture"),
        "migration_versions":[], "jobs":0, "open_attempts":0, "unreleased_leases":0,
        "has_worker_id":False, "has_renamed_worker":False,
    }
    if names.get("schema_migrations")=="table":
        result["migration_versions"]=[x[0] for x in conn.execute(
            "SELECT version FROM schema_migrations ORDER BY version"
        ).fetchall()]
    if names.get("simulation_jobs")=="table":
        columns={row[1] for row in conn.execute("PRAGMA table_info(simulation_jobs)")}
        result["has_worker_id"]="worker_id" in columns
        result["has_renamed_worker"]="worker_id_fixture" in columns
        result["jobs"]=conn.execute("SELECT count(*) FROM simulation_jobs").fetchone()[0]
    if names.get("simulation_job_attempts")=="table":
        result["open_attempts"]=conn.execute(
            "SELECT count(*) FROM simulation_job_attempts WHERE ended_at=''"
        ).fetchone()[0]
    if names.get("simulation_job_leases")=="table":
        result["unreleased_leases"]=conn.execute(
            "SELECT count(*) FROM simulation_job_leases WHERE released_at=''"
        ).fetchone()[0]
    return result


def mutate(name, database):
    repository=db.SQLiteSimulationJobRepository(Path(database))
    with repository.publication_guard(), closing(sqlite3.connect(database, isolation_level=None)) as conn:
        conn.execute("PRAGMA foreign_keys=OFF")
        conn.execute("BEGIN IMMEDIATE")
        before=read_state(conn)
        migration_before=migration_rows(conn)
        affected=None
        if name=="delete_migration":
            assert before["migration_versions"]==[1]
            affected=conn.execute("DELETE FROM schema_migrations WHERE version=1").rowcount
            assert affected==1
        elif name=="add_migration":
            affected=conn.execute(
                "INSERT INTO schema_migrations VALUES (2, '2026-01-01T00:00:01+00:00')"
            ).rowcount
        elif name=="change_migration":
            assert migration_before[0][1]!="2026-01-01T00:00:01+00:00"
            affected=conn.execute(
                "UPDATE schema_migrations SET applied_at='2026-01-01T00:00:01+00:00' WHERE version=1"
            ).rowcount
        else:
            raise ValueError("unexpected schema control")
        after=read_state(conn)
        migration_changed=migration_rows(conn)!=migration_before
        assert migration_changed and affected==1
        conn.execute("COMMIT")
    write_receipt({"before":before,"after":after,"affected":affected,"migration_rows_changed":migration_changed})


def verdict(method, now):
    try:
        value=method(now)
        if isinstance(value,tuple):
            value=value[0]
        return {"accepted":True,"value_sha256":value.digest()}
    except (ValueError, sqlite3.Error, IndexError, KeyError, OSError) as error:
        return {"accepted":False,"type":type(error).__name__,"reason":str(error)}


def run(root, order):
    role=verified_release()
    cases={}
    for name in CASES:
        with managed_fixture(root/(name+"-legacy"),role) as legacy, managed_fixture(root/(name+"-candidate"),role) as candidate:
            now=CLOCK()
            original_legacy=same_values(legacy,now).digest()
            original_candidate=same_values(candidate,now).digest()
            arms={"legacy":legacy,"candidate":candidate}
            writers={}
            for label,case in arms.items():
                out=subprocess.run([sys.executable,"-B",__file__,"mutate", name,str(case.db)],
                                   capture_output=True,text=True,timeout=10)
                assert out.returncode==0,out.stderr
                writers[label]=json.loads(out.stdout)
                assert read_state(case.keep_sidecars)==writers[label]["after"]
            assert writers["legacy"]==writers["candidate"]
            triggered={}
            labels=("legacy","candidate") if order=="AB" else ("candidate","legacy")
            for label in labels:
                case=arms[label]
                method=case.legacy if label=="legacy" else case.observe
                prior_rows=migration_rows(case.keep_sidecars)
                read_result=verdict(method,now)
                candidate_rows_unchanged=(prior_rows==migration_rows(case.keep_sidecars))
                if label=="candidate":
                    assert candidate_rows_unchanged
                read_result["raw_migration_rows_unchanged"]=candidate_rows_unchanged
                expected=original_legacy if label=="legacy" else original_candidate
                read_result["same_owner_as_healthy"]=read_result.get("value_sha256")==expected
                read_result.pop("value_sha256",None)
                triggered[label]={"result":read_result,"post":read_state(case.keep_sidecars)}
            cases[name]={"mutation":writers["legacy"],"arms":triggered}
    write_receipt({"role":role,"cases":cases,"source_order":order,
                   "release_logic_unchanged":False,"formal_samples":0,"cloud_requests":0})


if __name__=="__main__":
    if sys.argv[1]=="mutate":
        mutate(*sys.argv[2:])
    else:
        run(Path(sys.argv[1]),sys.argv[2])
