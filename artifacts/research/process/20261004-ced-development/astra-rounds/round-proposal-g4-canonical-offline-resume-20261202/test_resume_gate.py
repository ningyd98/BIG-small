import copy
import json
from pathlib import Path

import pytest
from run_resume import admit_preflight, inventory, next_rows, sha, validate_registration

AUTHORITY = "a" * 64
HISTORICAL = {
    f"recovery-{index:04d}": ("FAILED" if index in (2, 5) else "PROVEN") for index in range(1, 6)
}
ROWS = [
    {"id": "recovery-0006", "stratum": "SENSOR_RTT100", "direction_y": -1.0, "attempt": 1},
    {"id": "recovery-0007", "stratum": "SENSOR_RTT300", "direction_y": 1.0, "attempt": 1},
]


def write(path, value):
    path.write_text(json.dumps(value))


@pytest.fixture
def registered(tmp_path):
    ledger = tmp_path / "allocations"
    ledger.mkdir()
    output = tmp_path / "resume"
    output.mkdir()
    plans = []
    schedules = {}
    reviewed = []
    for count in range(1, 201):
        name = f"recovery-{count:04d}"
        base = {"assignment_id": name, "stratum_id": "synthetic", "scene_hash": f"{count:064x}"}
        direction = -1.0 if count % 2 == 0 else 1.0
        schedules[name] = {
            "eligible": True,
            "fault": {
                "fault_type": "TARGET_MOTION",
                "parameters": {"direction_y": direction, "duration_s": 1.0, "speed_m_s": 0.02},
            },
        }
        if count in (6, 7):
            row = ROWS[count - 6]
            base["stratum_id"] = row["stratum"]
            reviewed.append(row | {"scene_hash": base["scene_hash"]})
        plans.append(base)
    initial = {}
    for name, status in HISTORICAL.items():
        path = tmp_path / name
        path.mkdir()
        record = ledger / f"{name}-attempt-1.json"
        write(record, {"assignment_id": name, "attempt": 1, "output": str(path)})
        write(path / "result.json", {"status": status})
        initial[record.name] = sha(record)
    review = {
        "h5": AUTHORITY,
        "first_batch": reviewed,
        "initial_allocation_sha256": initial,
        "initial_status": HISTORICAL,
    }
    return ledger, output, review, plans, schedules


def test_five_historical_allocations_including_failures(registered):
    ledger, output, review, plans, schedules = registered
    approved = validate_registration(review, AUTHORITY, ledger, plans, schedules)
    assert next_rows(ledger, output, review, approved) == review["first_batch"]
    assert review["initial_status"]["recovery-0005"] == "FAILED"
    record = json.loads((ledger / "recovery-0005-attempt-1.json").read_text())
    write(Path(record["output"]) / "result.json", {"status": "PROVEN"})
    with pytest.raises(ValueError, match="historical.*status"):
        validate_registration(review, AUTHORITY, ledger, plans, schedules)


@pytest.mark.parametrize(
    "change", ["remove", "extra", "swap", "retry", "id", "scene", "direction", "h5"]
)
def test_wrong_resume_permit(registered, change):
    ledger, _, review, plans, schedules = registered
    review = copy.deepcopy(review)
    rows = review["first_batch"]
    if change == "remove":
        rows.pop()
    elif change == "extra":
        rows.append(rows[0])
    elif change == "swap":
        rows.reverse()
    elif change == "retry":
        rows[0]["attempt"] = 2
    elif change == "id":
        rows[0]["id"] = "recovery-0005"
    elif change == "scene":
        rows[0]["scene_hash"] = "0" * 64
    elif change == "direction":
        rows[0]["direction_y"] = 1.0
    else:
        review["h5"] = "b" * 64
    with pytest.raises(ValueError, match="permit|reviewed assignment|authority"):
        validate_registration(review, AUTHORITY, ledger, plans, schedules)


@pytest.mark.parametrize("terminal", ["missing", "disagree", "FAILED", "PROVEN"])
def test_next_trial_requires_consistent_independent_success(registered, terminal):
    ledger, output, review, plans, schedules = registered
    approved = validate_registration(review, AUTHORITY, ledger, plans, schedules)
    row = approved[0]
    trial = output / row["id"]
    raw = trial / "raw"
    raw.mkdir(parents=True)
    allocation = ledger / f"{row['id']}-attempt-1.json"
    write(
        allocation,
        {
            "assignment_id": row["id"],
            "attempt": 1,
            "output": str(raw),
            "state": "ALLOCATED",
            "protocol_hash": AUTHORITY,
        },
    )
    write(raw / "result.json", {"status": terminal})
    proof = {
        "status": "PROVEN" if terminal == "disagree" else terminal,
        "assignment_id": row["id"],
        "protocol_hash": AUTHORITY,
        "allocation_sha256": sha(allocation),
        "raw_inventory": inventory(raw),
    }
    if terminal != "missing":
        write(trial / "cold-a.json", proof)
        write(
            trial / "cold-b.json", proof | ({"status": "FAILED"} if terminal == "disagree" else {})
        )
    if terminal == "PROVEN":
        assert next_rows(ledger, output, review, approved) == [approved[1]]
    else:
        with pytest.raises(ValueError, match="independent"):
            next_rows(ledger, output, review, approved)


@pytest.mark.parametrize("name", ["recovery-0007-attempt-1.json", "recovery-0002-attempt-2.json"])
def test_later_allocation_or_retry_cannot_advance(registered, name):
    ledger, output, review, plans, schedules = registered
    approved = validate_registration(review, AUTHORITY, ledger, plans, schedules)
    write(ledger / name, {})
    with pytest.raises(ValueError, match="prefix"):
        next_rows(ledger, output, review, approved)


def test_occupied_output_and_forged_preflight(registered):
    ledger, output, review, plans, schedules = registered
    approved = validate_registration(review, AUTHORITY, ledger, plans, schedules)
    (output / "recovery-0006").symlink_to(ledger, target_is_directory=True)
    with pytest.raises(ValueError, match="output already exists"):
        next_rows(ledger, output, review, approved)
    with pytest.raises(ValueError, match="preflight"):
        admit_preflight(
            {"protocol_hash": AUTHORITY, "row": plans[6]},
            approved[0],
            plans[5],
            AUTHORITY,
            5,
            ledger.parent,
            ledger,
        )
