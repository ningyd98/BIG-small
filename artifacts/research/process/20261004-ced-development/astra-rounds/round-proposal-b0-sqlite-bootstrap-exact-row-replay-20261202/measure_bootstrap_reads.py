"""Compare cold and repeated reads of isolated B0 bootstrap rows."""

import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
import tracemalloc
from contextlib import closing
from pathlib import Path

from tests.test_visual_bootstrap_repository import advance_capture, definition_values, request_for

from cloud_edge_robot_arm.repositories.event_autonomy.sqlite import SQLiteEventAutonomyRepository

NATIVE = Path(
    "cache/research/proposal-all-tests-sol62-20261130/b0-native-wait-eight-step-profile-01"
)
BASELINE = "3cc4769643abf73aa447b86bd9650bf8c90a6fbb"
EDIT = "src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check_sources(tree, revision, candidate):
    listing = subprocess.check_output(
        ["git", "ls-tree", "-rz", revision, "--", "src", "pyproject.toml"]
    )
    manifest = {}
    changed = []
    for item in listing.rstrip(b"\0").split(b"\0"):
        fields, filename = item.decode().split("\t", 1)
        _, kind, git_hash = fields.split()
        assert kind == "blob"
        location = tree / filename
        assert location.is_file() and not location.is_symlink()
        data = location.read_bytes()
        if hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() != git_hash:
            changed.append(filename)
            assert candidate and filename == EDIT and Path(EDIT).read_bytes() == data
        manifest[filename] = sha(data)
    assert changed == ([EDIT] if candidate else [])
    return manifest


def verify_imports(tree, manifest):
    imported = {}
    for name, module in sys.modules.copy().items():
        if name != "cloud_edge_robot_arm" and not name.startswith("cloud_edge_robot_arm."):
            continue
        location = Path(module.__file__).resolve()
        token = location.relative_to(tree).as_posix()
        assert token.startswith("src/") and manifest[token] == sha(location.read_bytes())
        imported[token] = manifest[token]
    assert EDIT in imported
    return imported


def software_fixture(db):
    with closing(SQLiteEventAutonomyRepository(db)) as repository:
        data = definition_values()
        initial = repository.initialize_visual_bootstrap_if_absent(definition=data["definition"])
        current, _ = advance_capture(repository, data, initial)
        ready = repository.transition_visual_bootstrap_if_current(
            request=request_for(data, current, "RESERVE_PLAN")
        )
        assert ready.write_disposition == "NEW_COMMIT" and ready.record.revision == 3


def value_and_key(db):
    assert not any(Path(f"{db}{ext}").exists() for ext in ("-wal", "-shm"))
    with closing(
        sqlite3.connect(db.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
    ) as reader:
        (row,) = reader.execute(
            "SELECT bootstrap_id, payload_json FROM visual_bootstraps"
        ).fetchall()
        return row


def samples(db):
    ident, raw = value_and_key(db)
    measured = []
    with closing(SQLiteEventAutonomyRepository(db)) as repository:
        selects = []
        repository._conn.set_trace_callback(selects.append)
        output = []
        for _ in range(9):
            start_wall, start_cpu = time.monotonic_ns(), time.thread_time_ns()
            record = repository.get_visual_bootstrap(ident)
            measured.append(
                {
                    "wall_ns": time.monotonic_ns() - start_wall,
                    "cpu_ns": time.thread_time_ns() - start_cpu,
                }
            )
            assert record is not None
            output.append(record)
        query_count = sum("SELECT * FROM visual_bootstraps WHERE" in query for query in selects)
        assert query_count == 9 and len({id(item) for item in output}) == 9
        original = json.loads(raw)
        assert original["revision"] == 3 and all(
            json.loads(item.to_json()) == original for item in output
        )
        digest = output[0].digest()
    assert value_and_key(db) == (ident, raw)
    with closing(SQLiteEventAutonomyRepository(db)) as repository:
        tracemalloc.start()
        try:
            record = repository.get_visual_bootstrap(ident)
            _retained, peak = tracemalloc.get_traced_memory()
            snapshot = tracemalloc.take_snapshot()
            assert record is not None and record.digest() == digest
            retained_allocations = sum(row.count for row in snapshot.statistics("filename"))
        finally:
            tracemalloc.stop()
    return {
        "payload_sha256": sha(raw.encode()),
        "canonical_sha256": digest,
        "payload_chars": len(raw),
        "revision": 3,
        "actual_legacy_row_selects": query_count,
        "reads": measured,
        "isolated_cold_heap_peak_bytes": peak,
        "isolated_cold_live_allocations": retained_allocations,
    }


def no_network(event, _):
    if event in {"socket.connect", "socket.sendto", "socket.getaddrinfo"}:
        raise PermissionError("SQLite row comparison is offline")


def main(output, tree, candidate):
    sys.addaudithook(no_network)
    cpu = min(os.sched_getaffinity(0))
    os.sched_setaffinity(0, {cpu})
    manifest = check_sources(tree, BASELINE, candidate)
    output.mkdir(mode=0o700)
    worker = json.loads((NATIVE / "worker-source.json").read_bytes())
    original = NATIVE / worker["database_directory"] / "events.sqlite"
    receipt = sha(original.read_bytes())
    large, small = output / "native-copy.db", output / "software-fixture.db"
    shutil.copy2(original, large)
    assert receipt == sha(large.read_bytes())
    software_fixture(small)
    measured = {"native": samples(large), "software": samples(small)}
    assert sha(original.read_bytes()) == receipt
    imported = verify_imports(tree, manifest)
    with (output / "result.json").open("x") as file:
        json.dump(
            {
                "candidate": candidate,
                "cpu": cpu,
                "verified_files": len(manifest),
                "verified_imports": len(imported),
                "storage_sha256": manifest[EDIT],
                "native_original_sha256": receipt,
                "comparison": measured,
                "native_steps": 0,
                "cloud_calls": 0,
            },
            file,
            indent=2,
            sort_keys=True,
        )
        file.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("tree", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    main(args.output, args.tree.resolve(), args.candidate)
