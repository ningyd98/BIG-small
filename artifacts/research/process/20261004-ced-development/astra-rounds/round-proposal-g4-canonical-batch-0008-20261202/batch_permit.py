"""Verify a reviewed canonical G4 batch against its independent release anchor."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "round-proposal-g4-canonical-offline-batch-20261202"
sys.path.insert(0, str(PREVIOUS))

from batch_gate import plain, read, require, sha  # noqa: E402
from run_batch import CACHE  # noqa: E402

AUTHORITY = "429fdd41ce95e5fce54b2978fa907936778af2e989ddf1d8a332d6d473920757"
BATCH_PLAN = HERE / "plan.json"
BATCH_SHA256 = "8bd086be475a515d3f518573289da9865b0c37b079f16f62d4703e6cb536c99e"
RELEASES = {
    BATCH_PLAN: (BATCH_SHA256, AUTHORITY, CACHE / "g4-canonical-offline-batch-0008-01"),
    HERE.parent / "round-proposal-g4-canonical-prefix-0011-20261202" / "plan.json": (
        "c987ea055f1a95cea4b0ba24e5203e6c3950f76c63295b6199c39c71aacc631a",
        AUTHORITY,
        CACHE / "g4-canonical-prefix-0011-01",
    ),
    HERE.parent / "round-proposal-g4-canonical-prefix-0012-20261202" / "plan.json": (
        "ada637c7e2f60ec628e4bf7d0826d1dfccfdc2b7dbc277e6b4a778f194972994",
        AUTHORITY,
        CACHE / "g4-canonical-prefix-0012-01",
    ),
    HERE.parent / "round-proposal-g4-canonical-prefix-0013-20261202" / "plan.json": (
        "b946ace039b2eb141212ecc381c62aeaa40145cccf458d14084892d620dff48f",
        AUTHORITY,
        CACHE / "g4-canonical-prefix-0013-01",
    ),
}


def load_permit(path, expected_sha256, authority):
    require(
        path.is_absolute() and path == path.resolve(), "canonical approved permit path required"
    )
    plain(path)
    require(path in RELEASES, "path is outside the approved permit release")
    reviewed_sha256, reviewed_authority, _ = RELEASES[path]
    require(
        expected_sha256 == reviewed_sha256 and sha(path) == reviewed_sha256,
        "approved permit digest mismatch",
    )
    record = read(path)
    require(authority == reviewed_authority == record["h5"], "approved v5 authority mismatch")
    return record


def admissible_output(path):
    return RELEASES[path][2]


def validate_batch(review, ledger, pools, schedules):
    order = [f"recovery-{index:04d}" for index in range(1, 201)]
    require(
        [row["assignment_id"] for row in pools] == order and set(schedules) == set(order),
        "canonical pool or schedule order differs",
    )
    history = review["initial_status"]
    consumed = order[: len(history)]
    initial = review["initial_allocation_sha256"]
    require(
        set(history) == set(consumed)
        and set(initial) == {f"{name}-attempt-1.json" for name in consumed},
        "historical prefix differs from the approved ledger",
    )
    for name in consumed:
        allocation = ledger / f"{name}-attempt-1.json"
        require(sha(allocation) == initial[allocation.name], "historical allocation bytes changed")
        record = read(allocation)
        require(
            record["assignment_id"] == name
            and record["attempt"] == 1
            and read(Path(record["output"]) / "result.json")["status"] == history[name],
            f"historical decision changed for {name}",
        )
    permit = review["first_batch"]
    require(
        1 <= len(permit) <= 8
        and [row["id"] for row in permit] == order[len(history) : len(history) + len(permit)],
        "permit does not cover a contiguous canonical batch",
    )
    for row in permit:
        index = int(row["id"][-4:]) - 1
        frozen = pools[index]
        fault = {
            "fault_type": "TARGET_MOTION",
            "parameters": {"direction_y": row["direction_y"], "duration_s": 1.0, "speed_m_s": 0.02},
        }
        require(
            type(row["attempt"]) is int
            and row["attempt"] == 1
            and row["scene_hash"] == frozen["scene_hash"]
            and row["stratum"] == frozen["stratum_id"]
            and row.get("fault") == fault
            and schedules[row["id"]] == {"eligible": True, "fault": fault},
            "permit scene or fault no longer matches the registered schedule",
        )
    return permit


def admitted_row(review, output, trial, attempted):
    plain(trial)
    count = attempted - len(review["initial_status"])
    rows = review["first_batch"]
    require(
        0 <= count < len(rows) and trial == output / rows[count]["id"],
        "trial path and ordinal are outside the admitted batch",
    )
    return rows[count]


def historical_receipts(review, ledger):
    for name, expected in review["previous_cold_receipt_sha256"].items():
        allocation = read(ledger / f"{name}-attempt-1.json")
        trial = Path(allocation["output"]).parent
        if name == "recovery-0003":
            names = ("cold-readback-a.json", "cold-readback-b.json")
        else:
            names = ("cold-a.json", "cold-b.json")
        require(
            all(sha(trial / item) == expected for item in names),
            f"historical independent receipts drifted for {name}",
        )
