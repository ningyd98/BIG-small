"""Independently check paired Phase 8 event identities against the SQLite transition rows."""

import argparse
import hashlib
import json
import multiprocessing
import os
import runpy
import sqlite3
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

SCENARIOS = (
    (
        "tests/test_phase8_1_reproducibility.py",
        34,
        "fb683b1dc964fff4efe2e16667efe6c4afe89910aae8d0cc20f9526af9072bdf",
    ),
    (
        "tests/test_phase8_reproducibility.py",
        38,
        "2ad7809e5b7831741eeeb2edde895876c3d3e6d6f5dfa3ec5b4afe6ffaba6128",
    ),
)


def digest(payload):
    data = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(data.encode()).hexdigest()


def write(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write("\n")


def run_case(scenario, output, side, start):
    from cloud_edge_robot_arm.experiments.runner import ExperimentRunner

    source, _, _ = SCENARIOS[scenario]
    configure = runpy.run_path(source)["_config"]
    settings = configure(output, side) if scenario == 0 else configure(output / side, 9)
    runner = ExperimentRunner(settings)
    try:
        start.wait(timeout=60)
        execution = runner.run()
    finally:
        runner.harness.close()
    events = [event.model_dump(mode="json") for event in execution.events]
    write(output / side / "events.readback.json", events)
    return {"pid": os.getpid(), "result_hash": execution.result.result_hash, "events": events}


def verify_database(path, events):
    transitions = [event for event in events if event["event_type"].startswith("mode_transition_")]
    assert [event["event_type"] for event in transitions] == [
        "mode_transition_prepared",
        "mode_transition_deferred",
        "mode_transition_committed",
    ]
    database = path / "auto-mode.sqlite3"
    with sqlite3.connect(database.resolve().as_uri() + "?immutable=1", uri=True) as connection:
        [(identity, task_id, payload, request_hash)] = connection.execute(
            "SELECT transition_id, task_id, payload_json, payload_hash FROM mode_transitions"
        )
        audit = connection.execute(
            "SELECT event_type, details_json FROM auto_mode_audit_events "
            "WHERE task_id = ? AND event_type IN ('transition_prepared', 'transition_committed') "
            "ORDER BY id",
            (task_id,),
        ).fetchall()
    assert all(event["entity_id"] == identity for event in transitions)
    row = json.loads(payload)
    assert row["transition_id"] == identity and row["payload_hash"] == request_hash
    assert row["status"] == "COMMITTED"
    assert [event_type for event_type, _ in audit] == [
        "transition_prepared",
        "transition_committed",
    ]
    assert all(json.loads(details)["transition_id"] == identity for _, details in audit)
    return {
        "transition_id": identity,
        "task_id": task_id,
        "db_sha256": hashlib.sha256(database.read_bytes()).hexdigest(),
    }


def verify_case(case, output, workers, manager):
    output.mkdir(mode=0o700)
    start = manager.Barrier(2)
    jobs = [workers.submit(run_case, case, output, side, start) for side in ("a", "b")]
    first, second = (job.result(timeout=90) for job in jobs)
    _, expected_events, expected_result = SCENARIOS[case]
    assert first["pid"] != second["pid"]
    assert first["result_hash"] == second["result_hash"] == expected_result
    events = first["events"]
    assert len(events) == expected_events and events == second["events"]
    for event in events:
        payload = {
            "event_type": event["event_type"],
            "entity_id": event["entity_id"],
            "payload": event["payload"],
            "t": event["virtual_time_ms"],
        }
        assert digest(payload) == event["payload_hash"]
    databases = [verify_database(output / side, events) for side in ("a", "b")]
    assert databases[0]["transition_id"] == databases[1]["transition_id"]
    return {
        "result_hash": expected_result,
        "matched_events": expected_events,
        "event_sequence_sha256": digest(events),
        "databases": databases,
        "worker_pids": [first["pid"], second["pid"]],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(mode=0o700)
    context = multiprocessing.get_context("spawn")
    with (
        context.Manager() as manager,
        ProcessPoolExecutor(max_workers=2, mp_context=context) as workers,
    ):
        report = [
            verify_case(case, args.output / f"case-{case}", workers, manager) for case in range(2)
        ]
    assert report[0]["databases"][0]["transition_id"] != report[1]["databases"][0]["transition_id"]
    write(args.output / "verification.json", report)


if __name__ == "__main__":
    main()
