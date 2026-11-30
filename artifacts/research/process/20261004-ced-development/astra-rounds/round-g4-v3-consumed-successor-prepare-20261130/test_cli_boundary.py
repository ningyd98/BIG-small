"""CPU-only CLI denial and publication race on temporary protocol namespaces."""
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from cloud_edge_robot_arm.research import recovery_successor_prepare as successor
from tests.test_protocol_generation_sources import api, wall_v3_namespaces


def test_cli_rejects_with_correct_hash_before_allocation(tmp_path):
    original, _, _, _, parent, reviewed = wall_v3_namespaces(tmp_path)
    output = tmp_path / "private"
    receipt = api().prepare_successor_generation(parent, output, expected_predecessor_hash=reviewed["protocol_hash"])
    ledger = original / "allocations"
    before = {p.name:p.read_bytes() for p in ledger.iterdir()}
    cli = api().REPOSITORY / "scripts/generate_rgbd_protocol_evidence.py"
    actual = tmp_path / "uncreated-output"
    proc = subprocess.run([sys.executable, "-I", "-B", str(cli), "--protocol", str(output),
                           "--assignment", "recovery-0003", "--execute-once", "--attempt", "1",
                           "--expected-protocol-hash", receipt["protocol_hash"], "--output", str(actual)],
                          cwd=tmp_path, env={"PATH":os.defpath}, capture_output=True, check=False)
    assert proc.returncode == 3
    assert json.loads(proc.stdout) == {"reason":"prepare-only generation cannot allocate or execute",
                                        "status":"REJECTED","actual_calls":0}
    assert not actual.exists()
    assert before == {p.name:p.read_bytes() for p in ledger.iterdir()}


def test_snapshot_change_during_private_publication(tmp_path, monkeypatch):
    original, _, _, _, parent, reviewed = wall_v3_namespaces(tmp_path)
    first = next((original/"allocations").glob("*.json"))
    original_record = json.loads(first.read_bytes())
    copy = successor._copy
    def change_once(source, target):
        copy(source, target)
        if target.name == "predecessor-generation.json":
            row = original_record | {"assignment_id":"recovery-0004","output":str(tmp_path/"pending")}
            (first.parent/"recovery-0004-attempt-1.json").write_text(json.dumps(row))
    monkeypatch.setattr(successor,"_copy",change_once)
    private = tmp_path / "private"
    with pytest.raises(ValueError, match="ledger"):
        api().prepare_successor_generation(parent, private, expected_predecessor_hash=reviewed["protocol_hash"])
    assert private.exists() and not (private/"generation.json").exists()
