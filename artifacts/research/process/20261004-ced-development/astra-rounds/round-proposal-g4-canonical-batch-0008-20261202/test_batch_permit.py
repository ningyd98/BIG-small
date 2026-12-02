import copy
import json

import pytest
from batch_permit import (
    AUTHORITY,
    BATCH_PLAN,
    BATCH_SHA256,
    admitted_row,
    load_permit,
    read,
    sha,
    validate_batch,
)


@pytest.fixture
def registered(tmp_path):
    ledger = tmp_path / "allocations"
    ledger.mkdir()
    output = tmp_path / "output"
    output.mkdir()
    review = load_permit(BATCH_PLAN, BATCH_SHA256, AUTHORITY)
    reviewed = {row["id"]: row for row in review["first_batch"]}
    pools, schedules = [], {}
    for i in range(1, 201):
        name = f"recovery-{i:04d}"
        row = reviewed.get(name, {"stratum": "synthetic", "scene_hash": "a" * 64})
        pools.append(
            {"assignment_id": name, "stratum_id": row["stratum"], "scene_hash": row["scene_hash"]}
        )
        schedules[name] = {
            "eligible": True,
            "fault": {
                "fault_type": "TARGET_MOTION",
                "parameters": {
                    "direction_y": row.get("direction_y", 1.0),
                    "duration_s": 1.0,
                    "speed_m_s": 0.02,
                },
            },
        }
    for name, status in review["initial_status"].items():
        original = tmp_path / name
        original.mkdir()
        (original / "result.json").write_text(json.dumps({"status": status}))
        path = ledger / f"{name}-attempt-1.json"
        path.write_text(json.dumps({"assignment_id": name, "attempt": 1, "output": str(original)}))
        review["initial_allocation_sha256"][path.name] = sha(path)
    return review, ledger, output, pools, schedules


def test_reviewed_path_excludes_copies_symlinks_and_self_approval(tmp_path):
    assert (
        load_permit(BATCH_PLAN, BATCH_SHA256, AUTHORITY)["first_batch"][0]["id"] == "recovery-0008"
    )
    clone = tmp_path / BATCH_PLAN.name
    clone.write_bytes(BATCH_PLAN.read_bytes())
    with pytest.raises(ValueError, match="approved permit"):
        load_permit(clone, sha(clone), AUTHORITY)
    link = tmp_path / "alias.json"
    link.symlink_to(BATCH_PLAN)
    with pytest.raises(ValueError, match="approved permit|symlink"):
        load_permit(link, BATCH_SHA256, AUTHORITY)
    parent_alias = BATCH_PLAN.parent / ".." / BATCH_PLAN.parent.name / "plan.json"
    with pytest.raises(ValueError, match="approved permit|canonical"):
        load_permit(parent_alias, BATCH_SHA256, AUTHORITY)
    clone.write_text(json.dumps(read(clone) | {"first_batch": []}))
    with pytest.raises(ValueError, match="approved permit"):
        load_permit(clone, sha(clone), AUTHORITY)
    with pytest.raises(ValueError, match="authority"):
        load_permit(BATCH_PLAN, BATCH_SHA256, "unknown")
    with pytest.raises(ValueError, match="digest"):
        load_permit(BATCH_PLAN, "unknown", AUTHORITY)


@pytest.mark.parametrize(
    "change", ["delete", "extra", "swap", "wrong_attempt", "scene", "direction", "stratum"]
)
def test_reviewed_sequence_and_fault(registered, change):
    review, ledger, _, pools, schedules = registered
    assert validate_batch(review, ledger, pools, schedules) == review["first_batch"]
    mutated = copy.deepcopy(review)
    seq = mutated["first_batch"]
    if change == "delete":
        seq.pop(0)
    elif change == "extra":
        seq.append(seq[0])
    elif change == "swap":
        seq[0], seq[1] = seq[1], seq[0]
    else:
        field, value = {
            "wrong_attempt": ("attempt", 2),
            "scene": ("scene_hash", "b"),
            "direction": ("direction_y", 0.5),
            "stratum": ("stratum", "bad"),
        }[change]
        seq[0][field] = value
    with pytest.raises(ValueError):
        validate_batch(mutated, ledger, pools, schedules)


def test_readback_cannot_exceed_permit(registered):
    review, _, output, _, _ = registered
    picked = admitted_row(review, output, output / "recovery-0008", 7)
    assert picked["id"] == "recovery-0008"
    for alias, count in (
        ("recovery-0002", 7),
        ("recovery-0009", 7),
        ("recovery-0016", 15),
        ("recovery-0008", 6),
    ):
        with pytest.raises(ValueError, match="admitted"):
            admitted_row(review, output, output / alias, count)
