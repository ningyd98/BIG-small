"""Bind the fourth R07 release to the exact next prefix and reject drift."""

import copy
import shutil
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
BATCH = HERE.parent / "round-proposal-g4-canonical-batch-0008-20261202"
PREVIOUS = HERE.parent / "round-proposal-g4-canonical-offline-batch-20261202"
sys.path[:0] = [str(BATCH), str(PREVIOUS)]

from batch_gate import check_space, lease, read, remaining, write  # noqa: E402
from batch_permit import (  # noqa: E402
    AUTHORITY,
    admissible_output,
    admitted_row,
    load_permit,
    validate_batch,
)
from run_batch import CACHE, PROTOCOL  # noqa: E402

PLAN = HERE / "plan.json"
DIGEST = "b946ace039b2eb141212ecc381c62aeaa40145cccf458d14084892d620dff48f"


def approved():
    return load_permit(PLAN, DIGEST, AUTHORITY)


def corpus():
    header = read(PROTOCOL / "generation.json")
    origin = Path(header["origin_directory"])
    return origin / "allocations", read(origin / "pools.json")["recovery"], read(
        origin / "schedules.json"
    )


def test_exact_release_and_previous_digests():
    for module in ("batch_gate", "run_batch", "batch_permit"):
        directory = BATCH if module == "batch_permit" else PREVIOUS
        assert Path(sys.modules[module].__file__) == directory / f"{module}.py"
    payload = approved()
    assert admissible_output(PLAN) == CACHE / "g4-canonical-prefix-0013-01"
    assert len(payload["initial_status"]) == 12 and payload["initial_status"]["recovery-0012"] == (
        "FAILED"
    )
    for name, digest in payload["previous_permit_sha256"].items():
        path = ROOT / name
        old = load_permit(path, digest, AUTHORITY)
        assert admissible_output(path) != admissible_output(PLAN)
        assert old["first_batch"][0]["id"] < "recovery-0013"
        with pytest.raises(ValueError, match="digest"):
            load_permit(PLAN, digest, AUTHORITY)
    ledger, pools, schedules = corpus()
    assert [row["id"] for row in validate_batch(payload, ledger, pools, schedules)] == [
        "recovery-0013", "recovery-0014", "recovery-0015"
    ]


@pytest.mark.parametrize("alteration", ["history", "order", "scene", "direction", "attempt"])
def test_frozen_history_and_rows_cannot_be_replaced(alteration):
    payload = copy.deepcopy(approved())
    ledger, pools, schedules = corpus()
    if alteration == "history":
        payload["initial_status"]["recovery-0012"] = "PROVEN"
    elif alteration == "order":
        payload["first_batch"].reverse()
    else:
        key, value = {
            "scene": ("scene_hash", "0" * 64), "direction": ("direction_y", -1.0),
            "attempt": ("attempt", 2),
        }[alteration]
        payload["first_batch"][0][key] = value
    with pytest.raises(ValueError, match="historical|contiguous|schedule"):
        validate_batch(payload, ledger, pools, schedules)


@pytest.mark.parametrize("candidate,attempted", [("0012", 11), ("0014", 12), ("0016", 15)])
def test_release_preserves_contiguous_consume_once(candidate, attempted):
    payload = approved()
    directory = admissible_output(PLAN)
    assert admitted_row(payload, directory, directory / "recovery-0013", 12)["attempt"] == 1
    with pytest.raises(ValueError, match="ordinal"):
        admitted_row(payload, directory, directory / f"recovery-{candidate}", attempted)


def test_paths_digest_space_and_concurrency(tmp_path):
    approved()
    alias = tmp_path / "linked.json"
    alias.symlink_to(PLAN)
    with pytest.raises(ValueError, match="canonical"):
        load_permit(alias, DIGEST, AUTHORITY)
    with pytest.raises(ValueError, match="authority"):
        load_permit(PLAN, DIGEST, "0" * 64)
    with pytest.raises(ValueError, match="space"):
        check_space(16 * 2**30, 3)
    lock = tmp_path / "batch.lock"
    with lease(lock), pytest.raises(BlockingIOError), lease(lock):
        pytest.fail("a second opener acquired the active batch lock")


def test_output_occupied_and_mismatching_cold_results_stop_batch(tmp_path):
    review = approved()
    original_ledger, _, _ = corpus()
    ledger = tmp_path / "ledger"
    ledger.mkdir()
    for name in review["initial_allocation_sha256"]:
        shutil.copyfile(original_ledger / name, ledger / name)
    output = tmp_path / "batch"
    output.mkdir()
    first = output / "recovery-0013"
    first.mkdir()
    initial, ordered = review["initial_allocation_sha256"], review["first_batch"]
    with pytest.raises(ValueError, match="output already exists"):
        remaining(ledger, output, initial, ordered, AUTHORITY)
    raw = first / "raw"
    raw.mkdir()
    allocation = {
        "assignment_id": ordered[0]["id"], "attempt": 1, "state": "ALLOCATED",
        "protocol_hash": AUTHORITY, "output": str(raw),
    }
    write(ledger / "recovery-0013-attempt-1.json", allocation)
    write(first / "cold-a.json", {"status": "PROVEN"})
    write(first / "cold-b.json", {"status": "FAILED"})
    with pytest.raises(ValueError, match="independent evidence"):
        remaining(ledger, output, initial, ordered, AUTHORITY)
