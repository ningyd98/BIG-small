"""Cold-read the original native WAIT and compare two legal bootstrap row shapes."""

import argparse
import hashlib
import json
import shutil
import sqlite3
import statistics
import sys
import time
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
from threading import Lock
from types import SimpleNamespace
from unittest.mock import patch

from tests.test_visual_worker_runtime import capture, runtime, runtime_source

from cloud_edge_robot_arm.contracts.models import RobotState
from cloud_edge_robot_arm.repositories.event_autonomy.sqlite import SQLiteEventAutonomyRepository
from cloud_edge_robot_arm.repositories.event_autonomy.visual_bootstrap import VisualBootstrapRecord
from cloud_edge_robot_arm.vision.worker_runtime import (
    REQUIRED_WORKER_RUNTIME_SOURCES,
    pin_worker_source_inventory,
)

ROOT = Path.cwd()
PLAN = Path(__file__).resolve().parent / "plan.json"
ORIGINAL = Path("cache/research/proposal-all-tests-sol62-20261130/b0-postfix-native-wait-01")
CASE = ORIGINAL / "case"
LOOKUP = "SELECT * FROM visual_bootstraps WHERE bootstrap_id=?"
IDENTITY_COLUMNS = (
    "bootstrap_id",
    "job_id",
    "run_id",
    "episode_id",
    "revision",
    "definition_hash",
    "record_hash",
)
MEDIA_FIELDS = {"depth_float32_base64", "rgb_png_base64", "valid_mask_base64"}


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_pins():
    sources = read(PLAN)["inputs_sha256"]
    for path, digest in sources.items():
        assert sha(Path(path)) == digest, path
    return len(sources)


def no_network(event, _):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
        raise PermissionError("native WAIT cold measurement is offline")


def analyze_interval():
    (batch,) = read(ORIGINAL / "native-timing.json")["native_wait_batches"]
    offsets = batch["step_finish_offsets_ns"]
    assert len(offsets) == batch["actual_steps"] == batch["observer_check_count"] == 32
    gaps = [b - a for a, b in zip(offsets, offsets[1:], strict=False)]
    total = round(batch["wall_s"] * 1_000_000_000)
    assert sum(gaps) + offsets[0] + (total - offsets[-1]) == total and min(gaps) > 0
    ledger = CASE / "raw_episode_v3/allocation-ledger.json"
    record = read(ledger)
    rows = record["backend_operation_ledger"]
    assert len(rows) == 618
    operations = {}
    for row in rows:
        operations.setdefault(row["operation_id"], []).append(row)
    assert len(operations) == 309
    assert Counter(pair[0]["kind"] for pair in operations.values()) == {
        "RESET": 1, "CAPTURE": 4, "CONTROL": 152, "PHYSICS": 152,
    }
    for pair in operations.values():
        assert len(pair) == 2
        start, end = pair
        assert start["kind"] == end["kind"]
        assert start["phase"] == "BEGIN" and end["phase"] == "END"
        assert start["error"] is None and end["error"] is None
    final_steps = [
        r["physics_step"] for r in rows if r["kind"] == "PHYSICS" and r["phase"] == "END"
    ]
    assert final_steps == list(range(1, 153))
    assert read(CASE / "commands.json") == read(CASE / "fault-events.json") == []
    return {
        "total_wall_ns": total,
        "before_first_completed_monitor_ns": offsets[0],
        "completed_monitor_gaps_ns": gaps,
        "median_completed_monitor_gap_ns": statistics.median(gaps),
        "after_last_completed_monitor_ns": total - offsets[-1],
        "operation_notifications": Counter(row["kind"] for row in rows),
        "observer_overhead_ns_whole_run": record["observer_overhead_ns"],
        "source_binding": record["source_binding"],
        "utc_mapping": record["utc_mapping"],
        "continuous_motion": record["continuous_motion"],
        "native_original_ledger_sha256": sha(ledger),
    }


def copy_original(worker_path, destination):
    destination.mkdir()
    source_receipts = {}
    for name in ("events.sqlite", "jobs.sqlite"):
        source = worker_path / name
        assert not any(Path(f"{source}{suffix}").exists() for suffix in ("-wal", "-shm"))
        copied = destination / name
        source_receipts[name] = sha(source)
        shutil.copy2(source, copied)
        assert sha(copied) == source_receipts[name] == sha(source)
    return source_receipts


def software_bootstrap(directory):
    directory.mkdir()
    factory = runtime_source.__wrapped__(SimpleNamespace(param="sqlite"), directory)
    data = next(factory)
    jobs, events, scope = data["jobs"], data["events"], data["source"]
    try:
        owner = runtime(data)
        capture(owner, initial=True)
        owner.reserve_plan(RobotState(connected=True))
        bootstrap = owner.bootstrap
        assert bootstrap.revision == 3
    finally:
        with (
            patch.object(jobs, "release_lease", wraps=jobs.release_lease) as release,
            patch.object(events, "close", wraps=events.close) as close,
        ):
            try:
                jobs.release_lease(scope.lease_id)
            finally:
                try:
                    exhausted = object()
                    assert next(factory, exhausted) is exhausted
                finally:
                    if close.call_count == 0:
                        events.close()
            release.assert_called_once_with(scope.lease_id)
            close.assert_called_once_with()
    (lease,) = jobs.list_leases(scope.run_id)
    assert lease.lease_id == scope.lease_id and lease.released_at is not None
    try:
        events.get_visual_bootstrap(bootstrap.definition.bootstrap_id)
    except sqlite3.ProgrammingError as error:
        assert "closed database" in str(error)
    else:
        raise AssertionError("closed software repository still reads")
    path = directory / "events.db"
    assert not any(Path(f"{path}{suffix}").exists() for suffix in ("-wal", "-shm"))
    return path, {"lease_releases": 1, "repository_closes": 1, "closed_before_immutable_read": True}


@contextmanager
def readonly_repository(path):
    connection = sqlite3.connect(path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
    try:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA query_only=ON")
        repository = object.__new__(SQLiteEventAutonomyRepository)
        repository._conn = connection
        repository._write_lock = Lock()
        yield repository, connection
    finally:
        connection.close()


def collect_media(value, found):
    if isinstance(value, dict):
        for key, item in value.items():
            if key in MEDIA_FIELDS:
                assert isinstance(item, str)
                found[key].append(len(item))
            else:
                collect_media(item, found)
    elif isinstance(value, list):
        for child in value:
            collect_media(child, found)


def fixture(path, repository, connection):
    (row,) = connection.execute("SELECT * FROM visual_bootstraps").fetchall()
    assert connection.execute("SELECT count(*) FROM visual_owner_publications").fetchone()[0] == 0
    ident, raw = row["bootstrap_id"], row["payload_json"]
    record = repository.get_visual_bootstrap(ident)
    assert record is not None and record.to_json() == raw and record.revision == 3
    actual = tuple(row[key] for key in IDENTITY_COLUMNS)
    media = {key: [] for key in sorted(MEDIA_FIELDS)}
    collect_media(json.loads(raw), media)

    def verify_identity():
        definition = record.definition
        assert actual == (
            definition.bootstrap_id,
            definition.lease.job_id,
            definition.lease.run_id,
            definition.episode_id,
            record.revision,
            definition.digest(),
            record.digest(),
        )

    metadata = {
        "database_sha256": sha(path),
        "payload_sha256": hashlib.sha256(raw.encode()).hexdigest(),
        "payload_bytes": len(raw.encode()),
        "revision": record.revision,
        "pending_plan_wait": record.pending_claim_id is not None,
        "media_character_counts": media,
    }
    operations = {
        "indexed_read": lambda: connection.execute(LOOKUP, (ident,)).fetchone(),
        "json_only": lambda: json.loads(raw),
        "strict_from_json": lambda: VisualBootstrapRecord.from_json(raw),
        "definition_and_row_identity": verify_identity,
        "full_repository_read": lambda: repository.get_visual_bootstrap(ident),
    }
    return metadata, operations, record.definition.source_hashes


def elapsed(operation):
    wall, cpu = time.perf_counter_ns(), time.thread_time_ns()
    operation()
    return {"cpu_ns": time.thread_time_ns() - cpu, "wall_ns": time.perf_counter_ns() - wall}


def timing_summary(samples):
    return {
        key: {
            "first": values[0],
            "median": statistics.median(values),
            "minimum": min(values),
            "maximum": max(values),
        }
        for key in ("wall_ns", "cpu_ns")
        if (values := [sample[key] for sample in samples])
    }


def measure_pair(large_path, small_path):
    with (
        readonly_repository(large_path) as (large_repo, large_connection),
        readonly_repository(small_path) as (small_repo, small_connection),
    ):
        large, large_ops, inventory = fixture(large_path, large_repo, large_connection)
        small, small_ops, _ = fixture(small_path, small_repo, small_connection)
        assert large["payload_bytes"] > small["payload_bytes"] and len(inventory) == 53
        assert large["pending_plan_wait"] and small["pending_plan_wait"]

        def read_source_files():
            pin_worker_source_inventory(
                ROOT, inventory, required_paths=REQUIRED_WORKER_RUNTIME_SOURCES
            )

        timings = {"large": {}, "small": {}}
        for name, full_operation in large_ops.items():
            operations = (("large", full_operation), ("small", small_ops[name]))
            for _, operation in operations:
                operation()
            samples = {"large": [], "small": []}
            for index in range(8):
                for key, operation in operations[:: (-1 if index % 2 else 1)]:
                    samples[key].append(elapsed(operation))
            for key in timings:
                timings[key][name] = timing_summary(samples[key])
        read_source_files()
        source_timing = timing_summary([elapsed(read_source_files) for _ in range(8)])
        empty = timing_summary([elapsed(lambda: None) for _ in range(8)])
    for metadata, path in ((large, large_path), (small, small_path)):
        assert sha(path) == metadata["database_sha256"]
    a, b = (timings[key]["full_repository_read"]["wall_ns"]["median"] for key in ("large", "small"))
    return {
        "fixtures": {"large": large, "small": small},
        "timings": timings,
        "role_source_pin_timing": source_timing,
        "source_file_count": len(inventory),
        "empty_timer": empty,
        "wall_ratio": a / b,
        "wall_gap_ns": a - b,
        "threshold_met": a >= b * 2 and a - b >= 4_166_667,
    }


def main(destination):
    pins = verify_pins()
    sys.addaudithook(no_network)
    destination.mkdir(mode=0o700)
    interval = analyze_interval()
    worker_path = ORIGINAL / read(ORIGINAL / "worker-source.json")["database_directory"]
    source_receipts = copy_original(worker_path, destination / "cold-copy")
    small, lifecycle = software_bootstrap(destination / "software-fixture")
    pair = measure_pair(destination / "cold-copy/events.sqlite", small)
    for name, expected in source_receipts.items():
        assert sha(worker_path / name) == expected
    result = {
        "scope": "COLD_READ_AND_SOFTWARE_BOOTSTRAP_COST",
        "pins_verified": pins,
        "interval": interval,
        "bootstrap_comparison": pair,
        "software_fixture_lifecycle": lifecycle,
        "native_database_sha256": source_receipts,
        "cloud_requests": 0,
        "new_native_steps": 0,
        "formal_b0_credited": 0,
    }
    with (destination / "result.json").open("x") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    main(parser.parse_args().destination)
