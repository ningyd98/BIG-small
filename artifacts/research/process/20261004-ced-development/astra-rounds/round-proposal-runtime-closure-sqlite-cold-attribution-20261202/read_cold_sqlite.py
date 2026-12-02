"""Cross-check the closed SQLite UTC trial using complete WAL-aware private copies."""

import argparse
import hashlib
import json
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

PLAN = Path(__file__).with_name("plan.json")
NAMES = ("runtime.db", "events.db", "events.db-wal", "events.db-shm")


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def preserve(plan, output):
    items = {Path(row["path"]): row["sha256"] for row in plan["inputs"]}
    for path, expected in items.items():
        assert sha(path) == expected, path
    (source,) = {
        path.parent for path in items if path.name in NAMES and path.parent.name == "sqlite-1"
    }
    actual_files = {
        path.name
        for path in source.iterdir()
        if path.name
        in {
            name + suffix
            for name in ("runtime.db", "events.db")
            for suffix in ("", "-wal", "-shm", "-journal")
        }
    }
    assert actual_files == set(NAMES)
    evidence, work = output / "evidence", output / "work"
    output.mkdir(mode=0o700)
    for directory in (evidence, work):
        directory.mkdir(mode=0o700)
    for name in NAMES:
        original = source / name
        assert original.is_file() and not original.is_symlink()
        shutil.copy2(original, evidence / name)
        shutil.copy2(evidence / name, work / name)
        assert sha(evidence / name) == sha(work / name) == sha(original) == items[original]
    return source, evidence, work


def summarize_phase(value):
    payload = value["payload"]
    history = payload["history"]
    return {
        "revision": payload["revision"],
        "last_transition": (history[-1]["request"]["payload"]["kind"] if history else None),
        "schema": value["schema_version"],
        "transaction_phase": value["transaction"]["phase"],
    }


def rows_from_copy(work, name, table):
    path = work / name
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA query_only=ON")
        check = [row[0] for row in db.execute("PRAGMA quick_check")]
        assert check == ["ok"]
        summaries = []
        shared = {}
        for row in db.execute(
            f"SELECT operation_id, operation_sha256, phase, row_revision, event_record_hash, "
            f"event_receipt_hash, job_receipt_hash, length(CAST(payload_json AS BLOB)) "
            f"FROM {table} ORDER BY rowid"
        ):
            key = row["operation_id"]
            shared[key] = tuple(row[index] for index in (1, 2, 3, 4, 5, 6))
            summaries.append(
                {
                    "phase": row["phase"],
                    "row_revision": row["row_revision"],
                    "stored_payload_bytes": row[7],
                }
            )
        tail = []
        for row in db.execute(
            f"SELECT rowid, phase, payload_json FROM {table} ORDER BY rowid DESC LIMIT 5"
        ):
            payload = json.loads(row["payload_json"])["complete_updates"]
            tail.append(
                {
                    "rowid": row["rowid"],
                    "phase": row["phase"],
                    "labels": sorted(payload),
                    "supervision": summarize_phase(payload["supervision"]["value"])
                    if "supervision" in payload
                    else None,
                }
            )
        extra = {}
        if name == "events.db":
            current = []
            for row in db.execute(
                "SELECT category, value_json FROM visual_local_tasks_v1 "
                "WHERE category='supervision'"
            ):
                current.append(summarize_phase(json.loads(row["value_json"])))
            extra["committed_supervision"] = current
        else:
            extra["job_statuses"] = [
                row[0] for row in db.execute("SELECT status FROM simulation_jobs")
            ]
            extra["job_events"] = [
                [row[0], row[1], row[2]]
                for row in db.execute(
                    "SELECT sequence, event_type, next_status "
                    "FROM simulation_job_events ORDER BY sequence"
                )
            ]
            extra["terminal_confirmations"] = db.execute(
                "SELECT count(*) FROM simulation_publication_confirmations_v1"
            ).fetchone()[0]
    return {"quick_check": check, "publications": summaries, "tail": tail, **extra}, shared


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    plan = json.loads(PLAN.read_bytes())
    source, untouched, scratch = preserve(plan, args.output)
    job, job_ops = rows_from_copy(scratch, "runtime.db", "simulation_local_publications_v1")
    events, event_ops = rows_from_copy(scratch, "events.db", "visual_local_publications_v1")
    common = job_ops.keys() & event_ops.keys()
    report = {
        "scope": "CLOSED_WAL_AWARE_SQLITE_QUERIES_ON_COLD_COPIES",
        "sqlite_version": sqlite3.sqlite_version,
        "pinned_inputs": len(plan["inputs"]),
        "staged_inputs_sha256": {name: sha(untouched / name) for name in NAMES},
        "source_unchanged": all(sha(source / name) == sha(untouched / name) for name in NAMES),
        "terminal_status": "UNKNOWN_EXTERNAL_TIMEOUT",
        "confirmed_stage_directories": sorted(
            path.name for path in source.parent.iterdir() if path.is_dir()
        ),
        "job": job,
        "events": events,
        "common_operation_ids": len(common),
        "matched_phase_revision_and_receipts": sum(
            job_ops[key] == event_ops[key] for key in common
        ),
        "job_only_operations": len(job_ops.keys() - event_ops.keys()),
        "event_only_operations": len(event_ops.keys() - job_ops.keys()),
    }
    assert report["source_unchanged"]
    with (args.output / "verification.json").open("x") as stream:
        json.dump(report, stream, sort_keys=True, indent=2)
        stream.write("\n")
