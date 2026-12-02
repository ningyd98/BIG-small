"""Join the actual memory UTC trace to its own last committed job publications."""

import argparse
import hashlib
import json
import os
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(
    "cache/research/proposal-all-tests-sol62-20261130/closure-memory-supervision-observation-01"
)


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def runtime_publications(source, output):
    files = {
        path.name
        for path in source.iterdir()
        if any(
            path.name == name + suffix
            for name in ("runtime.db", "events.db")
            for suffix in ("", "-wal", "-shm", "-journal")
        )
    }
    assert files == {"runtime.db", "events.db"}
    for name in sorted(files):
        shutil.copy2(source / name, output / name)
        assert sha(source / name) == sha(output / name)
    copied = output / "runtime.db"
    with closing(sqlite3.connect(copied.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        assert db.execute("PRAGMA quick_check").fetchall() == [("ok",)]
        summaries = []
        for rowid, phase, revision, size, raw in db.execute(
            "SELECT rowid, phase, row_revision, length(CAST(payload_json AS BLOB)), payload_json "
            "FROM simulation_local_publications_v1 ORDER BY rowid"
        ):
            updates = json.loads(raw)["complete_updates"]
            entry = {
                "rowid": rowid,
                "phase": phase,
                "revision": revision,
                "bytes": size,
                "labels": sorted(updates),
            }
            if "supervision" in updates:
                payload = updates["supervision"]["value"]["payload"]
                history = payload["history"]
                entry["supervision_revision"] = payload["revision"]
                entry["last_transition"] = (
                    history[-1]["request"]["payload"]["kind"] if history else None
                )
            summaries.append(entry)
        statuses = db.execute("SELECT status, attempt FROM simulation_jobs").fetchall()
        (confirmations,) = db.execute(
            "SELECT count(*) FROM simulation_publication_confirmations_v1"
        ).fetchone()
    return {
        "source_sha256": {name: sha(source / name) for name in sorted(files)},
        "stage_directories": sorted(path.name for path in source.parent.iterdir() if path.is_dir()),
        "job_status_and_attempt": statuses,
        "publications": summaries,
        "terminal_confirmations": confirmations,
        "event_repository": "IN_MEMORY",
    }


def read_observations():
    points = [row.split("\t") for row in (ROOT / "code-observations.tsv").read_text().splitlines()]
    assert [int(row[0]) for row in points] == list(range(1, len(points) + 1))
    assert sum(row[3] == "ARMED" for row in points) == 5
    thread_ids = {int(row[2]) for row in points}
    (tid,) = thread_ids
    major = points[-1]
    assert major[3:] == ["START", "VisualWorkerRuntime.complete_supervision_plan"]
    ground = [
        int(row[1]) for row in points if row[4] == "_b_t3_ground_and_route" and row[3] != "ARMED"
    ]
    last_counts = [
        json.loads(line) for line in (ROOT / "thread-samples.jsonl").read_text().splitlines()
    ][-2:]
    a, b = [next(row for row in sample["threads"] if row["tid"] == tid) for sample in last_counts]
    seconds = last_counts[1]["elapsed_s"] - last_counts[0]["elapsed_s"]
    ticks = os.sysconf("SC_CLK_TCK")
    return {
        "armed": [row[4] for row in points if row[3] == "ARMED"],
        "ground_and_route_elapsed_s": (ground[1] - ground[0]) / 1e9,
        "last_observed_event": major[3],
        "last_observed_function": major[4],
        "plugin_relative_enter_s": int(major[1]) / 1e9,
        "same_thread_cpu_sample": {
            "sample_elapsed_delta_s": seconds,
            "user_cpu_s": (b["user_ticks"] - a["user_ticks"]) / ticks,
            "kernel_cpu_s": (b["kernel_ticks"] - a["kernel_ticks"]) / ticks,
            "states": [a["state"], b["state"]],
            "wait_channels": [a["wait_channel"], b["wait_channel"]],
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    plan = read(HERE / "plan.json")
    for receipt in plan["inputs"]:
        path = Path(receipt["path"])
        assert sha(path) == receipt["sha256"], path
    verification = read(ROOT / "verification.json")
    assert verification["status"] == "UNKNOWN_EXTERNAL_TIMEOUT"
    assert verification["remaining_group_members"] == []
    (stage,) = (ROOT / "basetemp").glob("*_0/memory-1")
    args.output.mkdir(mode=0o700)
    result = {
        "scope": "TERMINATED_MEMORY_UTC_DIAGNOSTIC_READBACK",
        "verification": {
            key: verification[key]
            for key in (
                "elapsed_s",
                "exit_code",
                "signal",
                "status",
                "junit_sha256",
                "observations_sha256",
            )
        },
        "inputs_verified": len(plan["inputs"]),
        "observation": read_observations(),
        "committed": runtime_publications(stage, args.output),
    }
    with (args.output / "readback.json").open("x") as stream:
        json.dump(result, stream, sort_keys=True, indent=2)
        stream.write("\n")
