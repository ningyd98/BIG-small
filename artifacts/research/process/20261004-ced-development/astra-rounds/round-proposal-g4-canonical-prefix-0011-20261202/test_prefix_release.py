"""Check the new release against the prior permit and canonical sequence."""

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "round-proposal-g4-canonical-batch-0008-20261202"
sys.path.insert(0, str(PREVIOUS))

from batch_gate import BUDGET, DERIVED_RESERVE, check_space, lease, remaining  # noqa: E402
from batch_permit import (  # noqa: E402
    AUTHORITY,
    BATCH_PLAN,
    BATCH_SHA256,
    admissible_output,
    admitted_row,
    load_permit,
    sha,
    validate_batch,
)
from run_batch import CACHE  # noqa: E402

PLAN = HERE / "plan.json"
DIGEST = "c987ea055f1a95cea4b0ba24e5203e6c3950f76c63295b6199c39c71aacc631a"


def test_release_binds_original_and_new_outputs():
    old = load_permit(BATCH_PLAN, BATCH_SHA256, AUTHORITY)
    assert old["first_batch"][0]["id"] == "recovery-0008"
    assert admissible_output(BATCH_PLAN) == CACHE / "g4-canonical-offline-batch-0008-01"
    new = load_permit(PLAN, DIGEST, AUTHORITY)
    output = admissible_output(PLAN)
    assert output == CACHE / "g4-canonical-prefix-0011-01"
    assert len(new["initial_status"]) == 10
    assert [row["id"] for row in new["first_batch"]] == [
        f"recovery-{index:04d}" for index in range(11, 16)
    ]
    assert admitted_row(new, output, output / "recovery-0011", 10)["attempt"] == 1
    with pytest.raises(ValueError, match="admitted"):
        admitted_row(new, output, admissible_output(BATCH_PLAN) / "recovery-0011", 10)


def test_new_release_rejects_copy_alias_digest_and_authority(tmp_path):
    copy = tmp_path / PLAN.name
    data = json.loads(PLAN.read_bytes())
    data["first_batch"] = data["first_batch"][1:]
    copy.write_text(json.dumps(data))
    alias = tmp_path / "alias.json"
    alias.symlink_to(PLAN)
    for path, digest, authority in (
        (copy, sha(copy), AUTHORITY),
        (alias, DIGEST, AUTHORITY),
        (PLAN, BATCH_SHA256, AUTHORITY),
        (BATCH_PLAN, DIGEST, AUTHORITY),
        (PLAN, DIGEST, "another-generation"),
    ):
        with pytest.raises(ValueError):
            load_permit(path, digest, authority)


@pytest.fixture
def ledger_fixture(tmp_path):
    review = load_permit(PLAN, DIGEST, AUTHORITY)
    ledger = tmp_path / "allocations"
    ledger.mkdir()
    for name, status in review["initial_status"].items():
        original = tmp_path / name
        original.mkdir()
        (original / "result.json").write_text(json.dumps({"status": status}))
        path = ledger / f"{name}-attempt-1.json"
        path.write_text(json.dumps({"assignment_id": name, "attempt": 1, "output": str(original)}))
        review["initial_allocation_sha256"][path.name] = sha(path)
    reviewed = {row["id"]: row for row in review["first_batch"]}
    pools, schedules = [], {}
    for index in range(1, 201):
        name = f"recovery-{index:04d}"
        row = reviewed.get(name, {"stratum": "unused", "scene_hash": "unused"})
        pools.append(
            {"assignment_id": name, "stratum_id": row["stratum"], "scene_hash": row["scene_hash"]}
        )
        schedules[name] = {"eligible": True, "fault": row.get("fault")}
    return review, ledger, pools, schedules


@pytest.mark.parametrize("change", ["history", "failure", "gap", "retry", "excess", "direction"])
def test_new_range_rejects_changed_history_or_row(ledger_fixture, change):
    review, ledger, pools, schedules = ledger_fixture
    assert validate_batch(review, ledger, pools, schedules) == review["first_batch"]
    if change == "history":
        path = ledger / "recovery-0010-attempt-1.json"
        path.write_text(path.read_text() + "\n")
    elif change == "failure":
        review["initial_status"]["recovery-0010"] = "PROVEN"
    elif change == "gap":
        del review["first_batch"][1]
    elif change == "retry":
        review["first_batch"][0]["id"] = "recovery-0010"
        review["first_batch"][0]["attempt"] = 2
    elif change == "excess":
        review["first_batch"][-1]["id"] = "recovery-0016"
    else:
        review["first_batch"][0]["direction_y"] *= -1
    with pytest.raises(ValueError):
        validate_batch(review, ledger, pools, schedules)


def test_output_and_resources_fail_closed(ledger_fixture, tmp_path):
    review, ledger, pools, schedules = ledger_fixture
    pending = validate_batch(review, ledger, pools, schedules)
    initial = review["initial_allocation_sha256"]
    output = tmp_path / "batch"
    output.mkdir()
    assert remaining(ledger, output, initial, pending, AUTHORITY) == pending
    (output / pending[0]["id"]).symlink_to(tmp_path / "absent")
    with pytest.raises(ValueError, match="already exists"):
        remaining(ledger, output, initial, pending, AUTHORITY)
    minimum = BUDGET["min_free_bytes"] + len(pending) * BUDGET["retained_bytes"] + DERIVED_RESERVE
    check_space(minimum, len(pending))
    with pytest.raises(ValueError, match="insufficient"):
        check_space(minimum - 1, len(pending))
    lock = output / "batch.lock"
    with lease(lock), pytest.raises(BlockingIOError), lease(lock):
        pytest.fail("second lease must be refused")
