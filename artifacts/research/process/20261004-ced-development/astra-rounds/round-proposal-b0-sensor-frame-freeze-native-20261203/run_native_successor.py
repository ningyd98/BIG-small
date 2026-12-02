"""Verify the exact historical Git sources before entering the original native launcher."""

import argparse
import hashlib
import os
import sys
from pathlib import Path
from subprocess import check_output
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_native as parent  # noqa: E402

RECOVERY = (
    parent.source.HERE.parent
    / "round-proposal-b0-frame-freeze-historical-source-pins-20261203/plan.json"
)
PLAN = parent.read(RECOVERY)
ROOT = parent.ROOT


def git(*args):
    return check_output(["git", "--no-replace-objects", *args], cwd=ROOT)


def verify_entry(manifest, path, expected, *, commit=PLAN["commit"], declared_blob=None):
    identity = manifest.relative_to(ROOT).as_posix()
    exception = PLAN["exceptions"].get(identity, {}).get(path)
    actual = parent.digest(ROOT / path)
    if exception is None:
        assert actual == expected, (identity, path)
        return {"type": "workspace", "sha256": actual}
    assert expected == exception["sha256"] and actual == exception["root_sha256"], path
    if declared_blob is None:
        declared_blob = exception["blob"]
    actual_blob = git("rev-parse", f"{commit}:{path}").decode().strip()
    assert actual_blob == declared_blob and git("cat-file", "-t", actual_blob) == b"blob\n", path
    assert hashlib.sha256(git("cat-file", "blob", actual_blob)).hexdigest() == expected, path
    assert parent.digest(parent.TREE / path) == exception["candidate_sha256"], path
    return {"type": "git_blob", "sha256": expected, "blob": actual_blob}


def historical_inputs():
    old = parent.vector.old
    capture = old.HERE / "plan.json"
    seed = old.ROUNDS / "round-proposal-b0-float-catalog-seed-20261202/plan.json"
    worker = old.STAGES["worker"] / "plan.json"
    vector = parent.VECTOR / "plan.json"
    paths = (capture, seed, worker, vector)
    controls = {}
    for path in paths:
        assert parent.digest(path) == PLAN["input_sha256"][path.relative_to(ROOT).as_posix()]
        key = "inputs_sha256" if path == worker else "input_sha256"
        controls[path] = {
            name: verify_entry(path, name, pin) for name, pin in parent.read(path)[key].items()
        }
    assert tuple(map(len, controls.values())) == (47, 23, 64, 48)
    assert (
        sum(row["type"] == "git_blob" for checked in controls.values() for row in checked.values())
        == 4
    )
    return parent.read(worker), controls


def expect_rejection(operation):
    try:
        operation()
    except AssertionError:
        return True
    raise AssertionError("a mismatched historical source was accepted")


def offline_controls():
    _, controls = historical_inputs()
    capture, seed, *_ = controls
    historical, record = next(
        (name, row) for name, row in controls[capture].items() if row["type"] == "git_blob"
    )
    normal, _ = next(
        (name, row) for name, row in controls[capture].items() if row["type"] == "workspace"
    )
    negative = {
        "other_manifest": expect_rejection(
            lambda: verify_entry(seed, historical, record["sha256"])
        ),
        "incorrect_git_blob": expect_rejection(
            lambda: verify_entry(capture, historical, record["sha256"], declared_blob="0" * 40)
        ),
        "incorrect_git_commit": expect_rejection(
            lambda: verify_entry(
                capture, historical, record["sha256"], commit=parent.source.PLAN["head"]
            )
        ),
        "incorrect_expected_sha256": expect_rejection(
            lambda: verify_entry(capture, historical, "0" * 64)
        ),
        "incorrect_normal_sha256": expect_rejection(
            lambda: verify_entry(capture, normal, "0" * 64)
        ),
    }
    parent.write(
        parent.CHECKS / "historical-inputs.json",
        {
            "control_results": negative,
            "current_worker_sources": len(parent.source.pinned_sources()[1]),
            "inputs": {path.relative_to(ROOT).as_posix(): rows for path, rows in controls.items()},
        },
    )


def main(stage):
    os.umask(0o077)
    for name, sha in PLAN["input_sha256"].items():
        assert parent.digest(ROOT / name) == sha, name
    if stage == "controls":
        sys.addaudithook(parent.successor.reject_network)
        assert parent.source.verify_inputs() == parent.read(parent.CHECKS / "tree.json")
        offline_controls()
        return
    assert all(parent.read(parent.CHECKS / "historical-inputs.json")["control_results"].values())
    with patch.object(
        parent.vector.old, "validate_inputs", lambda _previous: historical_inputs()[0]
    ):
        parent.main(stage)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "stage", choices=("controls", "register", "native", "native-cold-a", "native-cold-b")
    )
    main(parser.parse_args().stage)
