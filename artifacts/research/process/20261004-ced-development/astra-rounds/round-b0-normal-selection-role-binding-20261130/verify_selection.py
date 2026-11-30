"""Exercise normal B0 selection without network, cameras, workers or credentials."""
import hashlib
import json
import socket
import tempfile
from pathlib import Path
from unittest.mock import patch

import yaml
from scripts import run_rgbd_pilot as pilot
from cloud_edge_robot_arm.research.freeze_evidence import verify_role_probe_evidence

HERE = Path(__file__).resolve().parent
CONFIG = Path("configs/research/ced_selection.yaml")
PROBE = Path("cache/research/raw/20261126-b0-role-probe/current-source-01")
EXPECTED = "17908a2e3dbead3c6353434fa0a453f6556f743796584d9b8f240a57db8a103f"


def forbidden(*args, **kwargs):
    raise AssertionError("unavailable effect reached")


def verify():
    with patch.object(socket.socket, "connect", forbidden), patch.object(
        pilot, "_RoleBoundPilotExecutor", forbidden
    ), patch.object(pilot.MuJoCoCaptureSession, "__enter__", forbidden), tempfile.TemporaryDirectory() as tmp:
        cfg = yaml.safe_load(CONFIG.read_bytes())
        assert Path(cfg["role_probe"]) == PROBE / "private-probe", "stale selection role probe"
        original = json.loads((PROBE / "readback.json").read_bytes())
        verified = verify_role_probe_evidence(Path(cfg["role_probe"]))
        digest = hashlib.sha256((Path(cfg["role_probe"]) / "role-probe-report.json").read_bytes()).hexdigest()
        assert verified["available"] and original["report_sha256"] == digest
        assert original["measured_sends"] == original["reserved_slots"] == 4
        reports = []
        for execute in (False, True):
            output = Path(tmp) / str(execute)
            result = pilot.run_ced_pilot(CONFIG, output, "selection", execute=execute)
            assert result["nominal_role_probe"] == {
                "available": True, "scope": "NOMINAL_PROBE_ONLY",
                "report_sha256": digest, "bundle_hash": verified["report"]["bundle_hash"],
            }
            assert result["selected_period_s"] is None
            assert result["terminal_status_counts"] == {"NOT_EXECUTED": 480}
            assert hashlib.sha256((output / "assignments.json").read_bytes()).hexdigest() == EXPECTED
            rows = json.loads((output / "results.json").read_bytes())
            assert all(row["cloud_requests"] == 0 for row in rows)
            if execute:
                assert result["reasons"] == ["B0_NATIVE_PRE_BOUNDS_UNAVAILABLE"]
            reports.append({"requested_execution": execute, "reasons": result["reasons"]})
        print(json.dumps({"cases":480,"groups":120,"selection_cloud_requests":0,
                         "selected_period_s":None,"nominal_role_probe":result["nominal_role_probe"],
                         "assignment_sha256":EXPECTED,"paths":reports}, indent=2))


if __name__ == "__main__":
    verify()
