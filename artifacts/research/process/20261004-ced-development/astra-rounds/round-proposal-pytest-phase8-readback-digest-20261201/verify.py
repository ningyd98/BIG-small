"""Independently check paired Phase 8 event identities against the SQLite transition rows."""

import argparse
import hashlib
import json
import os
import runpy
import sqlite3
import subprocess
import sys
from pathlib import Path
from time import monotonic, monotonic_ns, sleep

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
REQUEST_FIELDS = (
    "task_id",
    "from_mode",
    "to_mode",
    "expected_mode_version",
    "idempotency_key",
    "decision_id",
    "reason",
)


def digest(payload):
    data = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(data.encode()).hexdigest()


def write(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write("\n")


def read(path):
    return json.loads(path.read_bytes())


def publish(path, value):
    temporary = path.with_suffix(".temporary")
    write(temporary, value)
    os.link(temporary, path)
    temporary.unlink()


def run_case(scenario, output, side):
    from cloud_edge_robot_arm.experiments.runner import ExperimentRunner

    source, _, _ = SCENARIOS[scenario]
    configure = runpy.run_path(source)["_config"]
    settings = configure(output, side) if scenario == 0 else configure(output / side, 9)
    runner = ExperimentRunner(settings)
    try:
        ready = {"pid": os.getpid(), "case": scenario, "side": side, "ready_ns": monotonic_ns()}
        publish(output / f"ready-{side}.json", ready)
        deadline = monotonic() + 60
        release = output / "release.json"
        while not release.is_file():
            if monotonic() >= deadline:
                raise TimeoutError("parent did not release both prepared workers")
            sleep(0.01)
        started_ns = monotonic_ns()
        execution = runner.run()
        finished_ns = monotonic_ns()
    finally:
        runner.harness.close()
    events = [event.model_dump(mode="json") for event in execution.events]
    write(output / side / "events.readback.json", events)
    write(
        output / side / "worker.json",
        ready
        | {
            "result_hash": execution.result.result_hash,
            "started_ns": started_ns,
            "finished_ns": finished_ns,
        },
    )


def verify_database(path, events):
    transitions = [event for event in events if event["event_type"].startswith("mode_transition_")]
    assert [event["event_type"] for event in transitions] == [
        "mode_transition_prepared",
        "mode_transition_deferred",
        "mode_transition_committed",
    ]
    database = path / "auto-mode.sqlite3"
    with sqlite3.connect(database.resolve().as_uri() + "?immutable=1", uri=True) as connection:
        [(identity, task_id, idempotency_key, payload, record_hash)] = connection.execute(
            "SELECT transition_id, task_id, idempotency_key, payload_json, payload_hash "
            "FROM mode_transitions"
        )
        audit = connection.execute(
            "SELECT event_type, details_json FROM auto_mode_audit_events "
            "WHERE task_id = ? AND event_type IN ('transition_prepared', 'transition_committed') "
            "ORDER BY id",
            (task_id,),
        ).fetchall()
    assert all(event["entity_id"] == identity for event in transitions)
    row = json.loads(payload)
    assert (row["transition_id"], row["task_id"], row["idempotency_key"]) == (
        identity,
        task_id,
        idempotency_key,
    )
    computed_request_hash = digest({key: row[key] for key in REQUEST_FIELDS})
    computed_record_hash = digest(row)
    assert row["payload_hash"] == computed_request_hash
    assert record_hash == computed_record_hash
    assert row["status"] == "COMMITTED"
    assert [event_type for event_type, _ in audit] == [
        "transition_prepared",
        "transition_committed",
    ]
    assert all(json.loads(details)["transition_id"] == identity for _, details in audit)
    return {
        "transition_id": identity,
        "task_id": task_id,
        "stored_request_sha256": row["payload_hash"],
        "recomputed_request_sha256": computed_request_hash,
        "stored_record_sha256": record_hash,
        "recomputed_record_sha256": computed_record_hash,
        "db_sha256": hashlib.sha256(database.read_bytes()).hexdigest(),
    }


def launch_pair(case, output):
    output.mkdir(mode=0o700)
    workers = {}
    commands = {
        side: [
            sys.executable,
            str(Path(__file__).resolve()),
            str(output),
            "--case",
            str(case),
            "--side",
            side,
        ]
        for side in ("a", "b")
    }
    write(output / "worker-argv.json", commands)
    try:
        for side, argv in commands.items():
            with (output / f"worker-{side}.txt").open("x") as log:
                workers[side] = subprocess.Popen(argv, stdout=log, stderr=subprocess.STDOUT)
        ready_paths = {side: output / f"ready-{side}.json" for side in workers}
        deadline = monotonic() + 60
        while not all(path.is_file() for path in ready_paths.values()):
            if any(worker.poll() is not None for worker in workers.values()):
                raise RuntimeError("a worker exited before both were prepared")
            if monotonic() >= deadline:
                raise TimeoutError("both workers did not reach the release point")
            sleep(0.01)
        for side, worker in workers.items():
            ready = read(ready_paths[side])
            assert (ready["pid"], ready["side"], ready["case"]) == (worker.pid, side, case)
            assert worker.poll() is None
        release_ns = monotonic_ns()
        publish(output / "release.json", {"release_ns": release_ns})
        deadline = monotonic() + 90
        while any(worker.poll() is None for worker in workers.values()):
            if any(worker.returncode not in {None, 0} for worker in workers.values()):
                raise RuntimeError("Phase 8 worker failed after release")
            if monotonic() >= deadline:
                raise TimeoutError("Phase 8 workers did not both finish")
            sleep(0.01)
        assert all(worker.returncode == 0 for worker in workers.values())
        receipts = []
        for side, worker in workers.items():
            receipt = read(output / side / "worker.json")
            assert receipt["pid"] == worker.pid
            assert (
                receipt["ready_ns"] < release_ns <= receipt["started_ns"] < receipt["finished_ns"]
            )
            receipts.append(receipt | {"exit_code": worker.returncode})
        return release_ns, receipts
    finally:
        for worker in workers.values():
            if worker.poll() is None:
                worker.terminate()
                try:
                    worker.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    worker.kill()
                    worker.wait()


def verify_case(case, output):
    release_ns, (first, second) = launch_pair(case, output)
    _, expected_events, expected_result = SCENARIOS[case]
    assert first["pid"] != second["pid"]
    assert first["result_hash"] == second["result_hash"] == expected_result
    events = read(output / "a" / "events.readback.json")
    assert len(events) == expected_events and events == read(output / "b" / "events.readback.json")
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
        "release_ns": release_ns,
        "workers": [first, second],
        "run_overlap_ns": max(
            0,
            min(first["finished_ns"], second["finished_ns"])
            - max(first["started_ns"], second["started_ns"]),
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--case", type=int, choices=range(len(SCENARIOS)))
    parser.add_argument("--side", choices=("a", "b"))
    args = parser.parse_args()
    if args.side is not None:
        run_case(args.case, args.output, args.side)
        return
    args.output.mkdir(mode=0o700)
    report = [verify_case(case, args.output / f"case-{case}") for case in range(len(SCENARIOS))]
    assert report[0]["databases"][0]["transition_id"] != report[1]["databases"][0]["transition_id"]
    write(args.output / "verification.json", report)


if __name__ == "__main__":
    main()
