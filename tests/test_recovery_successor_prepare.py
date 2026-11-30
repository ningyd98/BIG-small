import json

import pytest

from tests.test_protocol_generation_sources import api, wall_v3_namespaces


def test_consumed_v3_readonly_successor(tmp_path):
    original, _, _, _, v3, reviewed = wall_v3_namespaces(tmp_path)
    ledger = original / "allocations"
    directory = tmp_path / "failed-output"
    directory.mkdir()
    observation = directory / "partial"
    observation.write_bytes(b"retained")
    allocation = {
        "assignment_id": "recovery-0002",
        "attempt": 1,
        "state": "ALLOCATED",
        "protocol_hash": reviewed["protocol_hash"],
        "output": str(directory),
    }
    result = {
        "assignment_id": "recovery-0002",
        "attempt": 1,
        "status": "FAILED",
        "payload_hashes": {"partial": api()._hash(observation)},
        "retained_bytes": 8,
    }
    (directory / "result.json").write_text(json.dumps(result))
    path = ledger / "recovery-0002-attempt-1.json"
    path.write_text(json.dumps(allocation))
    v4 = tmp_path / "v4"
    successor = api().prepare_successor_generation(
        v3, v4, expected_predecessor_hash=reviewed["protocol_hash"]
    )
    assert successor["attempted"] == 2
    ready = api().preflight_generation(v4, "recovery-0003")
    assert ready["unattempted"] == 198 and ready["actual_calls"] == 0
    assert ready["allocation_directory"] == str(ledger)
    with pytest.raises(ValueError, match="prepare-only"):
        api().execute_recovery_once(
            v4,
            "recovery-0003",
            tmp_path / "actual",
            expected_protocol_hash=successor["protocol_hash"],
        )
    with pytest.raises(ValueError, match="consumed"):
        api().preflight_generation(v4, "recovery-0002")
    assert not (ledger / "recovery-0003-attempt-1.json").exists()
    assert not (tmp_path / "actual").exists()
    # Direct ancestors only. A sibling with identical row and result may not join.
    path.write_text(json.dumps(allocation | {"protocol_hash": "a" * 64}))
    with pytest.raises(ValueError, match="allocation identity/version mismatch"):
        api().preflight_generation(v4, "recovery-0003")
    path.write_text(json.dumps(allocation))
    with pytest.raises(ValueError, match="inside an original"):
        api().prepare_successor_generation(
            v3, v3 / "child", expected_predecessor_hash=reviewed["protocol_hash"]
        )
    renamed = tmp_path / "renamed"
    v4.rename(renamed)
    with pytest.raises(ValueError, match="copied or renamed"):
        api().preflight_generation(renamed, "recovery-0003")
    renamed.rename(v4)
    observed = observation.read_bytes()
    observation.write_bytes(observed[::-1])
    with pytest.raises(ValueError, match="payloads"):
        api().preflight_generation(v4, "recovery-0003")
    observation.write_bytes(observed)
    # A pending canonical allocation remains consumed, even with no output.
    pending = ledger / "recovery-0004-attempt-1.json"
    pending.write_text(
        json.dumps(
            allocation | {"assignment_id": "recovery-0004", "output": str(tmp_path / "absent")}
        )
    )
    with pytest.raises(ValueError, match="ledger"):
        api().preflight_generation(v4, "recovery-0004")
    p2 = tmp_path / "with-pending"
    second = api().prepare_successor_generation(
        v3, p2, expected_predecessor_hash=reviewed["protocol_hash"]
    )
    assert second["attempted"] == 3
    with pytest.raises(ValueError, match="consumed"):
        api().preflight_generation(p2, "recovery-0004")
    pending.unlink()  # Synthetic ledger only.
    observation.unlink()
    with pytest.raises((ValueError, OSError)):
        api().preflight_generation(v4, "recovery-0003")
    with pytest.raises((ValueError, OSError)):
        api().prepare_successor_generation(
            v3, tmp_path / "lost", expected_predecessor_hash=reviewed["protocol_hash"]
        )
    assert not (tmp_path / "lost").exists()
