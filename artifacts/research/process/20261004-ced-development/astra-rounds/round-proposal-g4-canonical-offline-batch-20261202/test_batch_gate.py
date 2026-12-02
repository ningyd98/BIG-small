import json

import pytest
from batch_gate import BUDGET, check_preflight, check_space, inventory, lease, remaining, sha

AUTHORITY = "a" * 64
ROW = {"id": "recovery-0004", "stratum": "STATIC_RTT600", "direction_y": -1.0}
NEXT = {"id": "recovery-0005", "stratum": "SENSOR_RTT0", "direction_y": 1.0}
PLAN = {
    "schema_version": "ced.recovery-generation.v5",
    "status": "PREFLIGHT_ONLY",
    "protocol_hash": AUTHORITY,
    "row": {"assignment_id": ROW["id"], "stratum_id": ROW["stratum"]},
    "eligible": True,
    "fault": {
        "fault_type": "TARGET_MOTION",
        "parameters": {"direction_y": -1.0, "duration_s": 1.0, "speed_m_s": 0.02},
    },
    "attempt": 1,
    "denominator": 200,
    "attempted": 3,
    "unattempted": 197,
    "actual_calls": 0,
    "budgets": BUDGET,
}


@pytest.mark.parametrize(
    "drift",
    [
        {"protocol_hash": "different"},
        {"attempt": 2},
        {"row": {"assignment_id": NEXT["id"], "stratum_id": NEXT["stratum"]}},
        {
            "fault": PLAN["fault"]
            | {"parameters": PLAN["fault"]["parameters"] | {"direction_y": 1.0}}
        },
        {"actual_calls": 1},
    ],
)
def test_preflight_identity(drift):
    check_preflight(PLAN, ROW, AUTHORITY, 3)
    with pytest.raises(ValueError, match="preflight"):
        check_preflight(PLAN | drift, ROW, AUTHORITY, 3)


def _write(path, data):
    path.write_text(json.dumps(data))
    return path


def _prefix(tmp_path):
    ledger = tmp_path / "allocations"
    ledger.mkdir()
    root = tmp_path / "private"
    root.mkdir()
    first = _write(ledger / "recovery-0001-attempt-1.json", {"existing": True})
    return ledger, root, {first.name: sha(first)}


def test_reopen_prefix_and_block_duplicate_or_missing_result(tmp_path):
    ledger, root, initial = _prefix(tmp_path)
    assert remaining(ledger, root, initial, (ROW, NEXT), AUTHORITY) == [ROW, NEXT]
    trial = root / ROW["id"]
    trial.mkdir()
    trial_raw = trial / "raw"
    trial_raw.mkdir()
    allocation = _write(
        ledger / f"{ROW['id']}-attempt-1.json",
        {
            "assignment_id": ROW["id"],
            "attempt": 1,
            "state": "ALLOCATED",
            "protocol_hash": AUTHORITY,
            "output": str(trial_raw),
        },
    )
    with pytest.raises(ValueError, match="independent"):
        remaining(ledger, root, initial, (ROW, NEXT), AUTHORITY)
    result = _write(trial_raw / "result.json", {"status": "PROVEN"})
    receipt = {
        "status": "PROVEN",
        "assignment_id": ROW["id"],
        "protocol_hash": AUTHORITY,
        "allocation_sha256": sha(allocation),
        "raw_inventory": inventory(trial_raw),
    }
    _write(trial / "cold-a.json", receipt)
    _write(trial / "cold-b.json", receipt)
    assert remaining(ledger, root, initial, (ROW, NEXT), AUTHORITY) == [NEXT]
    result.write_text("changed")
    with pytest.raises(ValueError, match="independent"):
        remaining(ledger, root, initial, (ROW, NEXT), AUTHORITY)


def test_reject_historical_drift_and_output_collision(tmp_path):
    ledger, root, initial = _prefix(tmp_path)
    (root / ROW["id"]).symlink_to(ledger, target_is_directory=True)
    with pytest.raises(ValueError, match="output"):
        remaining(ledger, root, initial, (ROW,), AUTHORITY)
    (ledger / next(iter(initial))).write_text("changed")
    with pytest.raises(ValueError, match="historical"):
        remaining(ledger, root, initial, (ROW,), AUTHORITY)


def test_reject_foreign_later_slot_and_budget(tmp_path):
    ledger, root, initial = _prefix(tmp_path)
    _write(ledger / f"{NEXT['id']}-attempt-1.json", {"unexpected": True})
    with pytest.raises(ValueError, match="prefix"):
        remaining(ledger, root, initial, (ROW, NEXT), AUTHORITY)
    with pytest.raises(ValueError, match="space"):
        check_space(12 * 2**30, 1)
    check_space(13 * 2**30, 1)


def test_concurrent_launcher_refuses_immediately(tmp_path):
    path = tmp_path / "batch.lock"
    with lease(path), pytest.raises(BlockingIOError):
        with lease(path):
            pytest.fail("second launcher acquired a live lease")
    with lease(path):
        assert path.is_file()
