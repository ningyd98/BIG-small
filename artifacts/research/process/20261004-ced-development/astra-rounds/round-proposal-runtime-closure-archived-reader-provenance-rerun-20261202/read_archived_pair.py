"""Measure repeated public reads in a historically matched SQLite working copy."""

import argparse
import importlib.util
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
from collections import Counter
from contextlib import closing
from functools import partial
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "round-proposal-runtime-closure-supervision-codec-cost-20261202"
spec = importlib.util.spec_from_file_location(
    "archived_codec_evidence", PRIOR / "measure_supervision_codec.py"
)
assert spec is not None and spec.loader is not None
archive = importlib.util.module_from_spec(spec)
spec.loader.exec_module(archive)


def prepare(plan, working):
    for item in plan["inputs"]:
        path = Path(item["path"])
        assert (
            path.stat().st_size == item["bytes"] and archive.file_digest(path) == item["sha256"]
        ), path
    historical_plan = archive.read(PRIOR / "plan.json")
    assert historical_plan["historical_commit"] == plan["trial_commit"]
    manifest, _ = archive.verify_tree(historical_plan)
    for item in plan["source_pins"]:
        path = item["path"]
        historical = subprocess.check_output(["git", "show", f"{plan['trial_commit']}:{path}"])
        assert archive.sha(historical) == item["trial_sha256"]
        assert archive.file_digest(Path(path)) == item["head_sha256"]
    working.mkdir()
    originals = {}
    for name in archive.DATABASE_FILES:
        source = archive.SOURCE / name
        assert source.is_file() and not source.is_symlink()
        originals[name] = archive.file_digest(source)
        shutil.copy2(source, working / name)
        assert archive.file_digest(working / name) == originals[name]
    return manifest, originals


def read_identity(connection):
    rows = connection.execute(
        "SELECT category, record_key, task_id, CAST(value_json AS BLOB) "
        "FROM visual_local_tasks_v1 "
        "WHERE category IN ('bootstrap', 'supervision') ORDER BY category"
    ).fetchall()
    assert [row[0] for row in rows] == ["bootstrap", "supervision"] and rows[0][2] == rows[1][2]
    return {kind: (key, raw) for kind, key, _, raw in rows}


def validate_archive(working, originals):
    with (
        closing(sqlite3.connect((working / "events.db").as_uri() + "?mode=ro", uri=True)) as events,
        closing(sqlite3.connect((working / "runtime.db").as_uri() + "?mode=ro", uri=True)) as jobs,
    ):
        for connection in (events, jobs):
            connection.execute("PRAGMA query_only=ON")
        matched = archive.transaction_rows(events, "visual_local_publications_v1")
        assert len(matched) == 13 and matched == archive.transaction_rows(
            jobs, "simulation_local_publications_v1"
        )
        rows = read_identity(events)
    assert all(
        archive.file_digest(archive.SOURCE / name) == receipt for name, receipt in originals.items()
    )
    return rows, matched


class ReaderObservation:
    """Count only the original local reader and a fixed set of decoder code objects."""

    tool = 4

    def __init__(self, lock, scopes, targets):
        self.lock = lock
        self.scopes = scopes
        self.targets = targets
        self.starts = Counter()
        self.returns = Counter()
        self.local_reader_locked = []

    def enter(self, code, _offset):
        name = self.targets[code]
        self.starts[name] += 1
        if name == "local_reader":
            self.local_reader_locked.append(self.lock.locked())

    def leave(self, code, _offset, _return_value):
        self.returns[self.targets[code]] += 1

    def run(self, operation):
        monitor = sys.monitoring
        flags = monitor.events.PY_START | monitor.events.PY_RETURN
        assert monitor.get_tool(self.tool) is None and not self.lock.locked()
        monitor.use_tool_id(self.tool, "archived-public-reader")
        monitor.register_callback(self.tool, monitor.events.PY_START, self.enter)
        monitor.register_callback(self.tool, monitor.events.PY_RETURN, self.leave)
        try:
            for code in self.targets:
                monitor.set_local_events(self.tool, code, flags)
            cpu, wall = time.thread_time_ns(), time.perf_counter_ns()
            result = operation()
            measured = {
                "wall_ns": time.perf_counter_ns() - wall,
                "cpu_ns": time.thread_time_ns() - cpu,
            }
        finally:
            for code in self.targets:
                monitor.set_local_events(self.tool, code, monitor.events.NO_EVENTS)
            monitor.register_callback(self.tool, monitor.events.PY_START, None)
            monitor.register_callback(self.tool, monitor.events.PY_RETURN, None)
            monitor.free_tool_id(self.tool)
        assert not self.lock.locked()
        assert self.starts["dispatch"] == self.returns["dispatch"] == 1
        assert self.starts["local_reader"] == self.returns["local_reader"] == 1
        assert self.local_reader_locked == [True] and self.scopes() is None
        return result, dict(measured, starts=dict(self.starts), returns=dict(self.returns))


def measure(working, captured, operation_receipts, output):
    from cloud_edge_robot_arm.repositories.event_autonomy.sqlite import (
        SQLiteEventAutonomyRepository,
    )
    from cloud_edge_robot_arm.repositories.event_autonomy.visual_bootstrap import (
        VisualBootstrapRecord,
    )
    from cloud_edge_robot_arm.repositories.event_autonomy.visual_supervision import (
        VisualSupervisionRecord,
    )
    from cloud_edge_robot_arm.vision import local_temporal as codec
    from cloud_edge_robot_arm.vision import worker_runtime as worker

    repository = SQLiteEventAutonomyRepository(working / "events.db")
    try:
        assert read_identity(repository._conn) == captured
        assert [
            tuple(row)
            for row in archive.transaction_rows(repository._conn, "visual_local_publications_v1")
        ] == operation_receipts
        repository._conn.execute("PRAGMA query_only=ON")
        assert repository._conn.execute("PRAGMA query_only").fetchone()[0] == 1
        assert worker._local_scope_for(repository) is None
        for kind, public_reader, domain in (
            ("bootstrap", repository.get_visual_bootstrap, VisualBootstrapRecord),
            ("supervision", repository.get_visual_supervision, VisualSupervisionRecord),
        ):
            key, raw = captured[kind]
            body = json.loads(raw)
            assert (
                body["schema_version"] == f"visual.{kind}.record.local.v1"
                and body["payload"]["revision"] >= 0
            )
            for repeat in (1, 2):
                targets = {
                    public_reader.__func__.__code__: "dispatch",
                    worker._local_read_record.__code__: "local_reader",
                    domain.from_payload.__func__.__code__: "domain_codec",
                    codec.LocalEnvelope.from_payload.__func__.__code__: "local_envelope_codec",
                    codec._replay_bootstrap.__code__: "nested_bootstrap_replay",
                    codec._replay_supervision.__code__: "nested_supervision_replay",
                }
                observation = ReaderObservation(
                    repository._write_lock, lambda: worker._local_scope_for(repository), targets
                )
                result, timing = observation.run(partial(public_reader, key))
                assert isinstance(result, domain) and json.loads(result.to_json()) == body
                assert read_identity(repository._conn) == captured
                archive.write(
                    output / f"{kind}-{repeat}.json",
                    dict(
                        timing,
                        category=kind,
                        read_number=repeat,
                        input_sha256=archive.sha(raw),
                        output_canonical_sha256=archive.sha(result.to_json().encode()),
                        revision=body["payload"]["revision"],
                        payload_bytes=len(raw),
                        actual_lock_branch="PUBLIC_LOCAL_READER_NO_PRIVATE_SCOPE",
                        output_matches=True,
                    ),
                )
    finally:
        repository.close()


def main(destination):
    plan = archive.read(HERE / "plan.json")
    sys.addaudithook(archive.prohibit_network)
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    destination.mkdir(mode=0o700)
    working = destination / "working-copy"
    manifest, originals = prepare(plan, working)
    captured, receipts = validate_archive(working, originals)
    measure(working, captured, receipts, destination)
    assert all(
        archive.file_digest(archive.SOURCE / name) == receipt for name, receipt in originals.items()
    )
    imports = archive.package_provenance(archive.SHADOW.resolve(), manifest)
    archive.write(
        destination / "terminal.json",
        {
            "observed_reads": 4,
            "matched_transaction_receipts": len(receipts),
            "database_original_sha256": originals,
            "verified_historical_imports": imports,
            "new_cloud_calls": 0,
            "original_utc_nodes_launched": 0,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    main(parser.parse_args().output.resolve())
