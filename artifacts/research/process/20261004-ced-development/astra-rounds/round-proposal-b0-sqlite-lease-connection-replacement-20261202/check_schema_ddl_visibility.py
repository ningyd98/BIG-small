"""Check initialization side effects with independent SQLite writers in private fixtures."""

import argparse
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
from contextlib import closing, contextmanager
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch

from tests import test_visual_worker_owner as fixture

from cloud_edge_robot_arm.simulation_runtime import sqlite_repository

HERE = Path(__file__).resolve().parent
Repository = sqlite_repository.SQLiteSimulationJobRepository
CATALOG = "SELECT type,name,tbl_name,sql FROM main.sqlite_schema ORDER BY type,name"
MIGRATION_INSERT = "INSERT OR IGNORE INTO schema_migrations(version, applied_at) VALUES (?, ?)"


def verify_inputs():
    plan = json.loads((HERE / "plan.json").read_bytes())
    for path, sha in plan["inputs_sha256"].items():
        if path.endswith("/round-proposal-b0-current-lease-read-cost-20261202/step-report.md"):
            content = subprocess.check_output(["git", "show", f"{plan['reviewed_commit']}:{path}"])
        else:
            content = Path(path).read_bytes()
        assert hashlib.sha256(content).hexdigest() == sha, path


def no_network(event, _):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
        raise PermissionError("schema visibility fixture is local")


def catalog(connection):
    return (
        tuple(tuple(row) for row in connection.execute(CATALOG)),
        tuple(
            tuple(row)
            for row in connection.execute(
                "SELECT version,applied_at FROM schema_migrations ORDER BY version"
            )
        ),
    )


def ddl_interleaving(directory, skip_create):
    directory.mkdir()
    running = fixture.running.__wrapped__(directory)
    repository, _, _, _ = running
    path = repository.database_path
    now = datetime.now(UTC)
    before = fixture.read(running, now=now)
    original_initialize = Repository._initialize
    connect = Repository._connect
    with connect(repository) as connection:
        expected_catalog = catalog(connection)
    init_calls = []
    peer_counts = []

    def final_initialize(actual):
        if actual is not repository:
            original_initialize(actual)
            return
        init_calls.append(1)
        if len(init_calls) != 4:
            original_initialize(actual)
            return
        with connect(repository) as opened:
            assert catalog(opened) == expected_catalog
            assert not opened.in_transaction
            with closing(sqlite3.connect(path, isolation_level=None)) as outside:
                outside.execute("DROP TABLE simulation_metrics")
                peer_counts.append(
                    outside.execute(
                        "SELECT count(*) FROM sqlite_schema WHERE name='simulation_metrics'"
                    ).fetchone()[0]
                )
            if skip_create:
                opened.execute(
                    MIGRATION_INSERT,
                    (sqlite_repository.SCHEMA_VERSION, datetime.now(UTC).isoformat()),
                )
            else:

                @contextmanager
                def initializer_connection(self):
                    assert self is repository
                    yield opened

                with patch.object(Repository, "_connect", initializer_connection):
                    original_initialize(actual)

    with patch.object(Repository, "_initialize", final_initialize):
        after = fixture.read(running, now=now)
    assert sum(init_calls) == 4 and peer_counts == [0]
    assert before.to_payload() == after.to_payload()
    with closing(sqlite3.connect(path)) as readback:
        restored = catalog(readback) == expected_catalog
    assert restored is (not skip_create)
    return {
        "verified_full_catalog_before_external_ddl": True,
        "external_ddl_committed_before_create_block": True,
        "schema_repaired_before_return": restored,
        "lease_observation_equal": True,
        "migration_insert_retained": True,
        "fresh_select_connections_retained": True,
    }


def migration_trigger(directory):
    directory.mkdir()
    repository, _, _, _ = fixture.running.__wrapped__(directory)
    with closing(sqlite3.connect(repository.database_path, isolation_level=None)) as writer:
        migrated = writer.execute("SELECT * FROM schema_migrations").fetchall()
        assert len(migrated) == 1
        writer.executescript(
            "CREATE TABLE diagnostics_migration (version INTEGER);"
            "CREATE TRIGGER diagnostics_before_migration BEFORE INSERT ON schema_migrations "
            "BEGIN INSERT INTO diagnostics_migration VALUES (NEW.version); END;"
        )
    repository._initialize()
    with closing(sqlite3.connect(repository.database_path)) as result:
        assert result.execute("SELECT * FROM schema_migrations").fetchall() == migrated
        assert result.execute("SELECT * FROM diagnostics_migration").fetchall() == [
            (sqlite_repository.SCHEMA_VERSION,)
        ]
    return {"duplicate_migration_row_unchanged": True, "before_insert_trigger_executed": True}


def main(output):
    sys.addaudithook(no_network)
    os.sched_setaffinity(0, {max(os.sched_getaffinity(0))})
    verify_inputs()
    output.mkdir(mode=0o700)
    recorded = {
        "production_initializer": ddl_interleaving(output / "production", False),
        "skip_create_negative_control": ddl_interleaving(output / "omitted", True),
        "migration_trigger": migration_trigger(output / "trigger"),
        "production_source_changed": False,
    }
    with (output / "result.json").open("x") as stream:
        json.dump(recorded, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    main(parser.parse_args().output)
