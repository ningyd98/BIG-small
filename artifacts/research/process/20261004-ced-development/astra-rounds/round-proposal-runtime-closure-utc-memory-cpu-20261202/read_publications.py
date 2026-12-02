"""Determine the last persisted phase of the interrupted memory UTC test."""

import argparse
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path

PLAN = Path(__file__).with_name("plan.json")


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def read_publications(paths):
    (database,) = (
        path
        for path in paths
        if path.name == "runtime.db"
        and path.parent.name == "memory-1"
        and "closure-remaining-retests-01/closure-07" in str(path)
    )
    assert not database.with_name(database.name + "-wal").exists()
    with closing(
        sqlite3.connect(
            database.resolve().as_uri() + "?mode=ro&immutable=1",
            uri=True,
        )
    ) as connection:
        ((status,),) = connection.execute("SELECT status FROM simulation_jobs").fetchall()
        (confirmations,) = connection.execute(
            "SELECT count(*) FROM simulation_publication_confirmations_v1"
        ).fetchone()
        rows = connection.execute(
            "SELECT rowid, phase, row_revision, length(CAST(payload_json AS BLOB)), payload_json "
            "FROM simulation_local_publications_v1 ORDER BY rowid"
        ).fetchall()
    publications = []
    for rowid, phase, revision, stored_bytes, payload in rows:
        value = json.loads(payload)["complete_updates"]
        public = {
            "rowid": rowid,
            "phase": phase,
            "revision": revision,
            "stored_bytes": stored_bytes,
            "labels": sorted(value),
        }
        if "supervision" in value:
            source = value["supervision"]["value"]
            history = source["payload"]["history"]
            public["supervision_revision"] = source["payload"]["revision"]
            public["latest_transition"] = (
                history[-1]["request"]["payload"]["kind"] if history else None
            )
        publications.append(public)
    upper = database.parent.parent
    return {
        "scope": "EXISTING_TERMINATED_SQLITE_COPY_READBACK",
        "database_sha256": digest(database),
        "stage_directories": sorted(path.name for path in upper.iterdir() if path.is_dir()),
        "job_status_at_external_stop": status,
        "terminal_confirmation_count": confirmations,
        "publications": publications,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    pins = json.loads(PLAN.read_bytes())["inputs"]
    paths = [Path(row["path"]) for row in pins]
    for path, row in zip(paths, pins, strict=True):
        assert digest(path) == row["sha256"], path
    report = read_publications(paths)
    report["inputs_verified"] = len(pins)
    with args.output.open("x") as target:
        json.dump(report, target, sort_keys=True, indent=2)
        target.write("\n")
