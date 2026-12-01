"""Trace seeded Phase 8 event differences without changing the executed assertions."""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
from pathlib import Path
from unittest.mock import patch

import pytest

from cloud_edge_robot_arm.experiments.reproducibility import stable_hash
from cloud_edge_robot_arm.experiments.runner import ExperimentRunner


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    with path.open("x") as record:
        json.dump(value, record, ensure_ascii=False, sort_keys=True, indent=2)
        record.write("\n")


def project(row):
    return {
        "t": row["virtual_time_ms"],
        "event_type": row["event_type"],
        "entity_id": row["entity_id"],
        "payload": row["payload"],
    }


def compare(left, right):
    rows_a, rows_b = left["events"], right["events"]
    if len(rows_a) != len(rows_b):
        raise ValueError("seeded trace shape differs")
    if left["result_hash"] != right["result_hash"]:
        raise ValueError("seeded outcome differs as well as the trace")
    differences = []
    mapping = {}
    back = {}
    for index, (row_a, row_b) in enumerate(zip(rows_a, rows_b, strict=True)):
        a, b = project(row_a), project(row_b)
        for row, actual in ((a, row_a), (b, row_b)):
            if stable_hash(row) != actual["payload_hash"]:
                raise ValueError(f"original audit hash disagrees at event {index}")
        if a == b:
            continue
        fields = sorted(key for key in a if a[key] != b[key])
        if fields != ["entity_id"] or not a["event_type"].startswith("mode_transition_"):
            raise ValueError(
                f"a different cause remains at event {index}: {fields}, {a['event_type']}"
            )
        ida, idb = a["entity_id"], b["entity_id"]
        if not ida.startswith("transition-") or not idb.startswith("transition-"):
            raise ValueError("unexpected runtime transition identity")
        if mapping.setdefault(idb, ida) != ida or back.setdefault(ida, idb) != idb:
            raise ValueError("transition identity cannot be mapped one to one")
        differences.append(
            {"index": index, "type": a["event_type"], "time_ms": a["t"], "differing_fields": fields}
        )
    omit = {"run_started", "run_completed"}
    raw_a = [project(row) for row in rows_a if row["event_type"] not in omit]
    raw_b = [project(row) for row in rows_b if row["event_type"] not in omit]
    aligned = [
        row | {"entity_id": mapping[row["entity_id"]]}
        if row["event_type"].startswith("mode_transition_") and row["entity_id"] in mapping
        else row
        for row in raw_b
    ]
    return {
        "result_hash": left["result_hash"],
        "event_denominator": len(rows_a),
        "a_trace_sha": stable_hash(raw_a),
        "b_trace_sha": stable_hash(raw_b),
        "differences": differences,
        "one_to_one_mode_transition_ids": len(mapping),
        "counterfactual_pair_equal": raw_a == aligned,
    }


def original_077(plan, private):
    sources = {}
    for pin in plan["private_original_db_pins"]:
        original = Path(pin["path"])
        retained = private / original.parts[2] / original.parent.name / original.name
        if sha(retained) != pin["sha256"]:
            raise ValueError(f"private SQLite archive digest changed for {original.name}")
        if "077" not in original.parts[2] or original.name != "auto-mode.sqlite3":
            continue
        with sqlite3.connect(retained.resolve().as_uri() + "?immutable=1", uri=True) as db:
            ((transition_id, text),) = db.execute(
                "SELECT transition_id, payload_json FROM mode_transitions"
            ).fetchall()
        sources[original.parent.name] = (transition_id, json.loads(text))
    for target in plan["phase8_exact_original_digest_reconstruction"]:
        side = target["side"]
        identity, transition = sources[side]
        event_type = target["event_type"]
        event = {
            "t": target["virtual_time_ms"],
            "event_type": event_type,
            "entity_id": identity,
            "payload": {key: transition[key] for key in ("from_mode", "to_mode")},
        }
        if event_type == "mode_transition_deferred":
            event["payload"]["reason"] = "atomic_step_active"
        if stable_hash(event) != target["sha256"]:
            raise ValueError("original 077 event digest no longer reconstructs exactly")
    return 6


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--private-originals", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--only-original", action="store_true")
    args = parser.parse_args()
    plan = json.loads(args.plan.read_bytes())
    for item in plan["inputs"]:
        if sha(Path(item["path"])) != item["sha256"]:
            raise ValueError(f"the current input drifted: {item['path']}")
    original = original_077(plan, args.private_originals)
    if args.only_original:
        print(f"reconstructed {original} original event digests exactly")
        return 0
    args.output.mkdir(mode=0o700)
    captured = []
    actual = ExperimentRunner.run

    def observe(runner):
        output = actual(runner)
        captured.append(
            {
                "result_hash": output.result.result_hash,
                "events": [event.model_dump(mode="json") for event in output.events],
            }
        )
        return output

    results = {}
    for number, node in enumerate(plan["scope"], 1):
        captured.clear()
        with patch.object(ExperimentRunner, "run", observe):
            pytest_exit = pytest.main(
                [
                    "-q",
                    "-p",
                    "no:cacheprovider",
                    "--basetemp",
                    str(args.output / f"tmp-{number}"),
                    "--junitxml",
                    str(args.output / f"attempt-{number}.xml"),
                    node,
                ]
            )
        write(args.output / f"source-events-{number}.json", captured)
        if len(captured) != 2:
            raise ValueError(f"raw trace capture denominator differs for {node}")
        compared = compare(*captured)
        results[node] = {
            "actual_pytest_exit": int(pytest_exit),
            "captured_trace_sha256": sha(args.output / f"source-events-{number}.json"),
            **compared,
        }
    write(
        args.output / "verification.json",
        {
            "original_077_event_digests_rederived": original,
            "observed_retests": results,
            "product_code_changed": False,
        },
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
