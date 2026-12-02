"""Observe the rev4 return decoder and a new real memory writer fixture."""

import argparse
import json
import os
import sqlite3
import sys
import time
from collections import Counter
from contextlib import closing
from functools import partial
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
for name in (
    "round-proposal-runtime-closure-sqlite-cold-attribution-20261202",
    "round-proposal-runtime-closure-archived-reader-provenance-rerun-20261202",
):
    sys.path.insert(0, str(HERE.parent / name))
import read_archived_pair as reader  # noqa: E402
import read_cold_sqlite as cold  # noqa: E402

archive = reader.archive


def source_pins():
    plan = archive.read(HERE / "plan.json")
    for item in plan["inputs"]:
        path = Path(item["path"])
        assert path.stat().st_size == item["bytes"] and cold.sha(path) == item["sha256"], path
    return plan


def capture_last(work):
    with (
        closing(sqlite3.connect((work / "runtime.db").as_uri() + "?mode=ro", uri=True)) as jobs,
        closing(sqlite3.connect((work / "events.db").as_uri() + "?mode=ro", uri=True)) as events,
    ):
        for connection in (jobs, events):
            connection.execute("PRAGMA query_only=ON")
            assert connection.execute("PRAGMA quick_check").fetchall() == [("ok",)]
        matched = archive.transaction_rows(jobs, "simulation_local_publications_v1")
        assert len(matched) == 14 and matched == archive.transaction_rows(
            events, "visual_local_publications_v1"
        )
        operation_id, _, phase, *_ = matched[-1]
        assert phase == "COMPLETE"
        (raw,) = jobs.execute(
            "SELECT payload_json FROM simulation_local_publications_v1 WHERE operation_id=?",
            (operation_id,),
        ).fetchone()
        value = json.loads(raw)["complete_updates"]["supervision"]["value"]
        (row,) = events.execute(
            "SELECT record_key, CAST(value_json AS BLOB) FROM visual_local_tasks_v1 "
            "WHERE category='supervision'"
        ).fetchall()
        key, stored = row
        assert json.loads(stored) == value
        assert cold.summarize_phase(value) == {
            "revision": 4,
            "last_transition": "COMPLETE_PLAN",
            "schema": "visual.supervision.record.local.v1",
            "transaction_phase": "COMPLETE",
        }
    return (
        key,
        stored,
        {"parent_job_payload_sha256": archive.sha(raw.encode()), "both_receipts": True},
    )


def observe_pure(action, targets):
    starts, returns = Counter(), Counter()

    def enter(code, _):
        starts[targets[code]] += 1

    def leave(code, _, _value):
        returns[targets[code]] += 1

    monitor = sys.monitoring
    events = monitor.events
    tool = 4
    assert monitor.get_tool(tool) is None
    monitor.use_tool_id(tool, "utc-revision-4-return")
    monitor.register_callback(tool, events.PY_START, enter)
    monitor.register_callback(tool, events.PY_RETURN, leave)
    try:
        for code in targets:
            monitor.set_local_events(tool, code, events.PY_START | events.PY_RETURN)
        cpu, wall = time.thread_time_ns(), time.monotonic_ns()
        result = action()
        timing = {"cpu_ns": time.thread_time_ns() - cpu, "wall_ns": time.monotonic_ns() - wall}
    finally:
        for code in targets:
            monitor.set_local_events(tool, code, events.NO_EVENTS)
        monitor.register_callback(tool, events.PY_START, None)
        monitor.register_callback(tool, events.PY_RETURN, None)
        monitor.free_tool_id(tool)
    assert starts == returns and starts["domain_codec"] == 1
    return result, dict(timing, starts=starts, returns=returns)


def targets_for(domain):
    from cloud_edge_robot_arm.vision import local_temporal as codec

    return {
        domain.from_payload.__func__.__code__: "domain_codec",
        codec.LocalEnvelope.from_payload.__func__.__code__: "local_envelope_codec",
        codec._replay_bootstrap.__code__: "nested_bootstrap_replay",
        codec._replay_supervision.__code__: "nested_supervision_replay",
    }


def revision_four(args, plan):
    from cloud_edge_robot_arm.repositories.event_autonomy.sqlite import (
        SQLiteEventAutonomyRepository,
    )
    from cloud_edge_robot_arm.repositories.event_autonomy.visual_supervision import (
        LocalVisualSupervisionRecord,
        VisualSupervisionRecord,
    )
    from cloud_edge_robot_arm.vision import worker_runtime as worker

    assert cold.sha(args.source / "src/cloud_edge_robot_arm/vision/local_temporal.py") == next(
        pin["head_sha256"]
        for pin in plan["source_pins"]
        if pin["path"].endswith("/local_temporal.py")
    )
    work = args.output / "work"
    if args.kind == "return":
        _, _, work = cold.preserve(plan, args.output)
    key, stored, evidence = capture_last(work)
    payload = json.loads(stored)
    targets = targets_for(VisualSupervisionRecord)
    if args.kind == "return":
        result, measured = observe_pure(
            partial(VisualSupervisionRecord.from_payload, payload), targets
        )
    else:
        repository = SQLiteEventAutonomyRepository(work / "events.db")
        try:
            repository._conn.execute("PRAGMA query_only=ON")
            assert worker._local_scope_for(repository) is None
            public = repository.get_visual_supervision
            targets[public.__func__.__code__] = "dispatch"
            targets[worker._local_read_record.__code__] = "local_reader"
            observed = reader.ReaderObservation(
                repository._write_lock, lambda: worker._local_scope_for(repository), targets
            )
            result, measured = observed.run(partial(public, key))
        finally:
            repository.close()
    assert type(result) is LocalVisualSupervisionRecord and json.loads(result.to_json()) == payload
    archive.write(
        args.output / f"{args.kind}.json",
        {
            **evidence,
            **measured,
            "revision": result.revision,
            "operation": "COMPLETE_PLAN",
            "stored_bytes": len(stored),
            "stored_sha256": archive.sha(stored),
            "canonical_return_sha256": archive.sha(result.to_json().encode()),
            "decoded_type": type(result).__name__,
            "source_modules": archive.package_provenance(
                args.source.resolve(), archive.read(args.manifest)
            ),
        },
    )


def initial_memory(output):
    import pytest
    from tests import test_operational_runtime_closure as original

    from cloud_edge_robot_arm.repositories.event_autonomy import InMemoryEventAutonomyRepository
    from cloud_edge_robot_arm.repositories.event_autonomy.visual_bootstrap import (
        VisualBootstrapRecord,
    )
    from cloud_edge_robot_arm.vision import local_temporal
    from cloud_edge_robot_arm.vision import worker_runtime as worker

    output.mkdir(mode=0o700)
    resource = output / "resources"
    resource.mkdir()
    request = SimpleNamespace(
        node=SimpleNamespace(
            nodeid="utc-boundary::live-memory-initial-lock", name="live-memory-initial-lock"
        )
    )
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setenv("BIGSMALL_R158_COMMAND", "final_new23")
        monkeypatch.setenv("BIGSMALL_R158_T2_RESOURCE_DIR", str(resource))
        with original._b_t2_attempt(request) as attempt:
            original._b_t2_api()
            attempt["entered_behavior"] = True
            with original._b_t2_observe(monkeypatch, attempt) as observed:

                def exercise(
                    runtime, session, running_worker, _job_repo, _job, events, _reads, _observed
                ):
                    assert type(events) is InMemoryEventAutonomyRepository
                    assert running_worker._operational_lease_session is session
                    assert (
                        runtime.source.event_repository is events
                        and worker._local_scope_for(events) is None
                    )
                    public = events.get_visual_bootstrap
                    targets = targets_for(VisualBootstrapRecord) | {
                        public.__func__.__code__: "dispatch",
                        worker._local_read_record.__code__: "local_reader",
                        local_temporal._copy.__code__: "copy",
                    }
                    receipts = []
                    for _ in range(2):
                        probe = reader.ReaderObservation(
                            events._lock, lambda: worker._local_scope_for(events), targets
                        )
                        record, measures = probe.run(partial(public, runtime._bootstrap_id))
                        assert record.revision == 0 and measures["starts"]["copy"] > 0
                        receipts.append(
                            measures
                            | {
                                "revision": record.revision,
                                "record_sha256": archive.sha(record.to_json().encode()),
                                "held_real_memory_lock": probe.local_reader_locked == [True],
                                "private_scope": worker._local_scope_for(events) is not None,
                            }
                        )
                    assert receipts[0]["record_sha256"] == receipts[1]["record_sha256"]
                    return receipts

                result = original._b_t2_exercise(
                    monkeypatch, output / "fixture", "memory", observed, exercise
                )
    archive.write(
        output / "memory.json", {"backend": "InMemoryEventAutonomyRepository", "reads": result}
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("return", "public", "memory"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--manifest", type=Path)
    args = parser.parse_args()
    sys.addaudithook(archive.prohibit_network)
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    checked = source_pins()
    if args.kind == "memory":
        initial_memory(args.output)
    else:
        revision_four(args, checked)
