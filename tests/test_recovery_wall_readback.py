"""Read sealed CPU receipts without granting recovery eligibility."""

import hashlib
import json

import pytest

from tests.test_protocol_generation_sources import (
    api,
    recovery_wall_begin,
    recovery_wall_end,
    recovery_wall_finish,
    recovery_wall_fixture,
)


@pytest.fixture
def receipt(tmp_path):
    owner, backend, _, plan, output = recovery_wall_fixture(tmp_path)
    recovery_wall_begin(owner, backend)
    backend.events.append(backend.event())
    recovery_wall_end(owner, backend)
    recovery_wall_finish(owner, backend)
    return plan, output


@pytest.mark.parametrize(
    "change",
    [
        "original",
        "wrong_attempt",
        "boolean_attempt",
        "wrong_protocol",
        "foreign_output",
        "foreign_ledger",
        "foreign_inputs",
        "allocation_digest",
        "symlink",
        "traversal",
        "missing_terminal",
        "duplicate_key",
        "nonfinite",
        "overflow",
        "boolean_ordinal",
        "gap",
        "repeated_end",
        "truncated_line",
        "non_object",
        "digest",
        "unknown_record",
        "different_episode",
    ],
)
def test_wall_readback_envelope(receipt, tmp_path, change):
    plan, output = receipt
    terminal = output / "wall-terminal.json"
    journal = output / "raw-wall-checks.jsonl"
    seal = json.loads(terminal.read_bytes())
    rows = [json.loads(line) for line in journal.read_bytes().splitlines()]
    verify = api().verify_recovery_wall_receipt
    if change == "wrong_attempt":
        plan["attempt"] = 2
    elif change == "boolean_attempt":
        plan["attempt"] = True
    elif change == "wrong_protocol":
        plan["protocol_hash"] = "c" * 64
    elif change == "foreign_output":
        import shutil

        output = tmp_path / "copy"
        shutil.copytree(terminal.parent, output)
    elif change == "foreign_inputs":
        plan["input_directory"] = str(tmp_path / "other-protocol")
    elif change == "foreign_ledger":
        import shutil

        copied = tmp_path / "other-ledger"
        shutil.copytree(plan["allocation_directory"], copied)
        plan["allocation_directory"] = str(copied)
    elif change == "allocation_digest":
        seal["allocation"]["sha256"] = "0" * 64
    elif change == "symlink":
        alias = tmp_path / "alias"
        alias.symlink_to(output, target_is_directory=True)
        output = alias
    elif change == "traversal":
        plan["row"]["assignment_id"] = "../recovery-0002"
    elif change == "missing_terminal":
        terminal.unlink()
    elif change in {"duplicate_key", "nonfinite", "overflow"}:
        extra = {
            "duplicate_key": b'"status":"PASS",',
            "nonfinite": b'"v":NaN,',
            "overflow": b'"v":1e999,',
        }[change]
        terminal.write_bytes(b"{" + extra + terminal.read_bytes()[1:])
    elif change == "digest":
        seal["journal_sha256"] = "f" * 64
    elif change != "original":
        if change == "boolean_ordinal":
            rows[0]["record_seq"] = True
        elif change == "gap":
            rows.pop(1)
        elif change == "repeated_end":
            rows.append(dict(rows[-1], record_seq=len(rows) + 1))
        elif change == "non_object":
            rows[1] = []
        elif change == "different_episode":
            rows[1]["payload"]["episode_id"] = "foreign"
        elif change == "unknown_record":
            rows[1]["kind"] = "IMPORTED_PASS"
        data = b"".join(json.dumps(row).encode() + b"\n" for row in rows)
        if change == "truncated_line":
            data = data.rstrip(b"\n")
        journal.write_bytes(data)
        seal["journal_sha256"] = hashlib.sha256(data).hexdigest()
    if change in {
        "allocation_digest",
        "digest",
        "boolean_ordinal",
        "gap",
        "repeated_end",
        "non_object",
        "different_episode",
        "unknown_record",
        "truncated_line",
    }:
        terminal.write_text(json.dumps(seal))
    result = verify(output, plan)
    assert result["envelope_verified"] is (change == "original")
    assert not result["development_eligible"]
    assert not result["formal_wall_accepted"] and not result["g4_measured"]
    if change == "original":
        assert result["journal_records"] == len(rows)
    else:
        assert result["reason"]
