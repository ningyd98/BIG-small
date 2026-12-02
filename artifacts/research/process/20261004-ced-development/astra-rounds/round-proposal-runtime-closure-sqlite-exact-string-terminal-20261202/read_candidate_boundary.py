"""Compare the terminated candidate and baseline UTC publication boundaries."""

import argparse
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASELINE = HERE.parent / "round-proposal-runtime-closure-sqlite-cold-attribution-20261202"
sys.path.insert(0, str(BASELINE))
import read_cold_sqlite as cold  # noqa: E402

JOB_TABLE = "simulation_local_publications_v1"
EVENT_TABLE = "visual_local_publications_v1"


def read(path):
    return json.loads(path.read_bytes())


def last_shared(work, operations):
    if not operations:
        return None
    path = work / "runtime.db"
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        for row in db.execute(f"SELECT rowid,operation_id FROM {JOB_TABLE} ORDER BY rowid DESC"):
            if row[1] in operations:
                break
        else:
            raise AssertionError("validated shared operation missing from job copy")
        rowid, key = row
        phase, revision, raw = db.execute(
            f"SELECT phase,row_revision,payload_json FROM {JOB_TABLE} WHERE operation_id=?", (key,)
        ).fetchone()
        updates = json.loads(raw)["complete_updates"]
        return {
            "rowid": rowid,
            "phase": phase,
            "job_revision": revision,
            "categories": sorted(updates),
            "supervision": (
                cold.summarize_phase(updates["supervision"]["value"])
                if "supervision" in updates
                else None
            ),
        }


def observations(trial):
    terminal = read(trial / "verification.json")
    assert terminal["remaining_group_members"] == []
    assert terminal["survivors_after_leader_exit"] == []
    assert terminal["status"] == "UNKNOWN_EXTERNAL_TIMEOUT"
    intent = read(trial / "launch-intent.json")
    candidate = trial.parent / "trial"
    sources = (candidate / "src").resolve()
    configuration = intent["environment_overrides"]
    assert configuration["PYTHONPATH"].split(":", 1)[0] == str(sources)
    assert str(sources) in configuration["PYTEST_ADDOPTS"]
    threads = [
        json.loads(line) for line in (trial / "thread-samples.jsonl").read_text().splitlines()
    ]
    a, b = threads[-2:]
    leader = terminal["pid"]
    earlier, latest = [
        next(row for row in sample["threads"] if row["tid"] == leader) for sample in (a, b)
    ]
    return {
        "elapsed_s": terminal["elapsed_s"],
        "terminal": terminal["status"],
        "junit_present": terminal["junit_sha256"] is not None,
        "candidate_source_configured": True,
        "active_process_imports_separately_sampled": False,
        "last_leader_samples": [earlier, latest],
        "last_sample_times_s": [a["elapsed_s"], b["elapsed_s"]],
        "actual_db_lock_coverage": "UNKNOWN_OUTSIDE_MONITORED_DIRECTORY_AND_GLOB",
    }


def run(output):
    plan = read(HERE / "plan.json")
    source, evidence, work = cold.preserve(plan, output)
    trial = source.parents[2]
    job, job_ops = cold.rows_from_copy(work, "runtime.db", JOB_TABLE)
    events, event_ops = cold.rows_from_copy(work, "events.db", EVENT_TABLE)
    common = job_ops.keys() & event_ops.keys()
    matched = {key for key in common if job_ops[key] == event_ops[key]}
    complete = {key for key in matched if job_ops[key][1] == "COMPLETE"}
    baseline = read(BASELINE / "readback.public.json")
    prior_job = baseline["job"]
    prefix = 0
    for before, after in zip(prior_job["publications"], job["publications"], strict=False):
        if (before["phase"], before["row_revision"]) != (after["phase"], after["row_revision"]):
            break
        prefix += 1
    latest = last_shared(work, complete)
    baseline_tail = {row["rowid"]: row for row in prior_job["tail"]}
    new_tail = {row["rowid"]: row for row in job["tail"]}
    common_semantics = [
        key
        for key in sorted(baseline_tail.keys() & new_tail.keys())
        if baseline_tail[key] == new_tail[key]
    ]
    assert all(cold.sha(source / name) == cold.sha(evidence / name) for name in cold.NAMES)
    report = {
        "scope": "TERMINATED_SQLITE_CANDIDATE_WAL_AWARE_BOUNDARY",
        "candidate": observations(trial),
        "verified_inputs": len(plan["inputs"]),
        "staged_databases_sha256": {name: cold.sha(evidence / name) for name in cold.NAMES},
        "source_unchanged": True,
        "candidate_stages": sorted(path.name for path in source.parent.iterdir() if path.is_dir()),
        "baseline_complete_matched_operations": baseline["matched_phase_revision_and_receipts"],
        "common_ordered_phase_and_revision_prefix": prefix,
        "matching_semantics_in_published_tail": common_semantics,
        "common_ids": len(common),
        "shared_phase_revision_and_receipts": len(matched),
        "shared_complete_operations": len(complete),
        "job_only_operations": len(job_ops.keys() - event_ops.keys()),
        "event_only_operations": len(event_ops.keys() - job_ops.keys()),
        "baseline_supervision": baseline["events"]["committed_supervision"],
        "candidate_last_shared_complete_operation": latest,
        "job": job,
        "events": events,
    }
    with (output / "verification.json").open("x") as stream:
        json.dump(report, stream, sort_keys=True, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    run(parser.parse_args().output)
