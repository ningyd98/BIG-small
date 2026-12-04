"""Tests of the registered r593 collection path and the legacy recipe isolation."""

from pathlib import Path

import pytest

from cloud_edge_robot_arm.research.native_calibration_collection import (
    ROOT,
    collect_native_calibration_once,
    load_json,
    prepare_native_calibration,
    read_protocol,
    verify_native_calibration_collection,
)

CONFIG = ROOT / "configs/research/native_r593_move_above_teacher_v1.json"


def test_r593_teacher_prepare_freezes_one_action_and_a_single_claimable_assignment(
    tmp_path: Path,
) -> None:
    protocol = tmp_path / "protocol"
    result = prepare_native_calibration(CONFIG, output=protocol)
    data = load_json(protocol / "protocol.json")
    assert result["assigned_groups"] == 9
    assert result["released_assignments"] == ["native-r593-move-0001"]
    assert data["settings"]["settle_steps"] == 120
    assert data["physical_budget"] == 2040
    assert [action["skill"] for action in data["actions"]] == ["MOVE_ABOVE"]
    assert data["actions"][0]["horizon"]["total_steps"] == 1920
    assert len({row["seed"] for row in data["assignments"]}) == 9
    assert len({tuple(row["ancestors"]) for row in data["assignments"]}) == 1
    assert not (protocol / "claims").exists()
    with pytest.raises(ValueError, match="registered operational calibration"):
        read_protocol(protocol)
    with pytest.raises(ValueError, match="first preregistered assignment"):
        collect_native_calibration_once(
            protocol, assignment_id="native-r593-move-0002", output=tmp_path / "foreign"
        )
    assert not (tmp_path / "foreign").exists()
    report = verify_native_calibration_collection(protocol, output=tmp_path / "verify")
    assert report["verified_groups"] == 0
    assert report["assigned_groups"] == 9
    assert report["native_qualification"] == "UNKNOWN"
    assert not (protocol / "claims").exists()


def test_r593_teacher_rejects_changed_action_window_before_claim(tmp_path: Path) -> None:
    import json

    protocol = tmp_path / "protocol"
    prepared = prepare_native_calibration(CONFIG, output=protocol)
    original = protocol / "protocol.json"
    data = load_json(original)
    data["actions"].append(data["actions"][0])
    original.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="r593 original teaching recipe"):
        collect_native_calibration_once(
            protocol, assignment_id=prepared["released_assignments"][0], output=tmp_path / "body"
        )
    assert not (protocol / "claims").exists()
    assert not (tmp_path / "body").exists()


def test_r593_teacher_consumed_slot_cannot_be_reopened_or_counted(tmp_path: Path) -> None:
    from cloud_edge_robot_arm.research.native_calibration_collection import digest, save_exclusive

    protocol = tmp_path / "protocol"
    prepared = prepare_native_calibration(CONFIG, output=protocol)
    original = load_json(protocol / "protocol.json")
    [assignment] = prepared["released_assignments"]
    save_exclusive(
        protocol / "claims" / f"{assignment}.json",
        dict(
            assignment_id=assignment,
            output=str(tmp_path / "missing-originals"),
            protocol_sha256=digest(original),
            application_id="frozen-test-claim",
        ),
    )
    with pytest.raises(RuntimeError, match="already claimed"):
        collect_native_calibration_once(
            protocol, assignment_id=assignment, output=tmp_path / "retry"
        )
    assert not (tmp_path / "retry").exists()
    result = verify_native_calibration_collection(protocol, output=tmp_path / "verify")
    assert result["verified_groups"] == 0
    assert result["status"] == "COLLECTION_PARTIAL"
