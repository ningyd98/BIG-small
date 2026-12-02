"""Reconcile the completed F20 case and preserve its SQLite witness in private storage."""

import argparse
import hashlib
import json
import shutil
import sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
LANE = CACHE / "current-5191-full-regression-offline-successor-01/standard-10"
PRESERVED = CACHE / "current-5191-f20-private-witness-01"
NODE = "tests/test_phase12_2_runtime_authenticity.py::test_f20_uses_real_phase11_runtime_receipts"


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_root():
    mount = Path(
        (CACHE / "current-5191-full-regression-offline-launch-mount.txt").read_text().strip()
    )
    temp = Path(read(LANE / "isolation.json")["pytest_temp"]).relative_to("/tmp")
    return mount / temp / "test_f20_uses_real_phase11_run0/phase12_2"


def local_file(root, name):
    path = (root / name).resolve(strict=True)
    assert path.is_relative_to(root.resolve()) and path.is_file()
    return path


def sample(root):
    raw_runs = root / "runs/raw_runs.jsonl"
    rows = [json.loads(line) for line in raw_runs.read_text().splitlines()]
    outcomes = []
    pins = {raw_runs.relative_to(root).as_posix(): sha(raw_runs)}
    f20 = [row for row in rows if row["experiment_id"] == "F20_STRESS_AND_RECOVERY"]
    for row in f20:
        path = local_file(root, row["source_artifact_path"])
        receipt = read(path)
        sqlite = local_file(root, receipt["sqlite_evidence"]["relative_path"])
        pin = sha(sqlite)
        assert pin == receipt["sqlite_evidence"]["sha256"]
        pins[path.relative_to(root).as_posix()] = sha(path)
        pins[sqlite.relative_to(root).as_posix()] = pin
        with closing(sqlite3.connect(sqlite.as_uri() + "?mode=ro", uri=True)) as connection:
            assert connection.execute("PRAGMA quick_check").fetchone() == ("ok",)
        assert row["runtime_invoked"] and row["runtime_completed"]
        assert receipt["worker_lease_evidence"]["lease_count"] >= 1
        assert receipt["duplicate_competition_evidence"]["runner_invocation_count"] == 1
        assert receipt["duplicate_competition_evidence"]["lease_winner"]
        assert receipt["duplicate_competition_evidence"]["lease_loser"]
        assert receipt["recovery_evidence"]["lease_expired"]
        assert receipt["artifact_atomicity"]["evidence_consistency_present"]
        outcomes.append(row["status"])
    assert len(rows) == 540 and len(f20) == len(outcomes) == 18 and len(pins) == 37
    phases = [
        row
        for raw in (LANE / "phases.jsonl").read_text().splitlines()
        if (row := json.loads(raw))["nodeid"] == NODE
    ]
    assert [row["phase"] for row in phases] == ["setup", "call", "teardown"]
    assert all(row["outcome"] == "passed" for row in phases)
    return {
        "scope": "PHASE12_VALIDATION_TEST_CASE",
        "nodeid": NODE,
        "test_call_seconds": phases[1]["duration_s"],
        "phase12_result_rows": len(rows),
        "f20_result_rows": len(outcomes),
        "runtime_completed_rows": len(outcomes),
        "sqlite_quick_check_passed": len(outcomes),
        "statuses": dict(Counter(outcomes)),
        "private_witness_file_sha256": pins,
    }


def verify(preserve):
    if not preserve:
        return sample(PRESERVED)
    original = source_root()
    result = sample(original)
    PRESERVED.mkdir(mode=0o700)
    for relative, pin in result["private_witness_file_sha256"].items():
        destination = PRESERVED / relative
        destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        shutil.copyfile(original / relative, destination)
        assert sha(destination) == pin
    assert sample(PRESERVED) == result
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--preserve", action="store_true")
    args = cli.parse_args()
    print(json.dumps(verify(args.preserve), ensure_ascii=False, indent=2, sort_keys=True))
