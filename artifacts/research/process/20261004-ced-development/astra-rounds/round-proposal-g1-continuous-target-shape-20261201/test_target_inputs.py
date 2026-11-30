"""Validate archived zero commands and targets before initializing the MuJoCo backend."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent / "round-proposal-g1-continuous-cpu-branches-20261201"))
import run_continuous as driver  # noqa: E402


@pytest.fixture
def frozen():
    plan = json.loads((BASE / "plan.json").read_bytes())
    c = driver.ROOT / "cache/worktrees/harness-candidate-v10-phase2-20261121"
    ((key, origin),) = plan["git_inputs"].items()
    history = json.loads(
        subprocess.check_output(["git", "show", f"{origin['commit']}:{key}"], cwd=c)
    )
    files = plan["local_readonly_inputs_sha256"]
    registration = driver.read_registrations(
        next(c / p for p in files if p.endswith("/entry_v2.py"))
    )
    summaries = {
        case: driver.read(c / driver.ARCHIVE / case / "summary.json") for case in driver.FIT
    }
    hold = {case: driver.read(c / driver.ARCHIVE / case / "handoffs.json") for case in driver.FIT}
    return history, registration, summaries, hold


def test_exact_frozen_targets_independent_of_key_order(frozen):
    rows, registrations, summaries, holds = frozen
    for row in rows:
        target = row["result"]["target"]
        row["result"]["target"] = {k: target[k] for k in reversed(target)}
    validated = driver.validate_zero_jobs(rows, registrations, summaries, holds)
    assert set(validated) == set(driver.FIT)
    for case, job in validated.items():
        np.testing.assert_array_equal(job.goal, summaries[case]["aim_m"])
        assert len(job.commands) == {"fit-a": 410, "fit-b": 406}[case]


@pytest.mark.parametrize(
    "change",
    [
        "missing",
        "extra",
        "string",
        "boolean",
        "nan",
        "inf",
        "coords",
        "swap",
        "grid",
        "badshape",
        "duplicate",
    ],
)
def test_invalid_targets_or_commands_refused(frozen, change):
    rows, registrations, summaries, holds = frozen
    job = next(row["result"] for row in rows if (row["case"], row["mode"]) == ("fit-a", "zero"))
    target = job["target"]
    match change:
        case "missing":
            target.pop("z")
        case "extra":
            target["w"] = 9
        case "string":
            target["z"] = "0.045"
        case "boolean":
            target["y"] = False
        case "nan":
            target["x"] = float("nan")
        case "inf":
            target["x"] = float("inf")
        case "coords":
            target["z"] = 0.050
        case "swap":
            job["target"] = {"x": 0.4435, "y": 0.005, "z": 0.047}
        case "grid":
            job["commands"][1][0] = 7
        case "badshape":
            job["commands"][1][1].pop()
        case "duplicate":
            rows.append(copy.deepcopy(rows[0]))
    with pytest.raises(ValueError):
        driver.validate_zero_jobs(rows, registrations, summaries, holds)


def test_bad_second_slot_rejected_before_native_initialization(frozen, monkeypatch, tmp_path):
    rows, registrations, summaries, holds = frozen
    broken = next(row for row in rows if (row["case"], row["mode"]) == ("fit-b", "zero"))
    broken["result"]["target"].pop("y")
    plan = tmp_path / "plan.json"
    plan.write_text("{}")

    def validate(*_args):
        return driver.validate_zero_jobs(rows, registrations, summaries, holds)

    def physical(*_args):
        pytest.fail("native backend started before both registered zero jobs passed preflight")

    monkeypatch.setattr(driver, "pinned_inputs", validate)
    monkeypatch.setattr(driver, "fresh_backend", physical)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "run_continuous",
            "--candidate",
            str(tmp_path),
            "--plan",
            str(plan),
            "--raw-output",
            str(tmp_path / "raw"),
            "--output",
            str(tmp_path / "out"),
        ],
    )
    with pytest.raises(ValueError):
        driver.main()
