"""Independent, read-only checks of the recovery wall receipt's file envelope."""

from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

from cloud_edge_robot_arm.datasets.rgbd.models import canonical_json, safe_component


def _object(pairs: list[tuple[str, Any]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _finite(text: str) -> float:
    value = float(text)
    if not math.isfinite(value):
        raise ValueError("nonfinite JSON number")
    return value


def _parse(data: bytes) -> dict:
    value = json.loads(
        data.decode("utf-8"), object_pairs_hook=_object, parse_constant=_finite, parse_float=_finite
    )
    if not isinstance(value, dict):
        raise ValueError("expected a JSON object")
    return value


def _plain(path: Path) -> None:
    if (
        not path.is_absolute()
        or ".." in path.parts
        or any(part.is_symlink() for part in (path, *path.parents))
    ):
        raise ValueError(f"expected an absolute nonsymlink path: {path}")


def _file(path: Path) -> bytes:
    _plain(path)
    if not path.is_file():
        raise ValueError(f"missing or nonregular receipt input: {path.name}")
    return path.read_bytes()


def _same(value: Any, expected: Any, label: str) -> None:
    # JSON type identity matters for attempt and counter fields (true != 1).
    if canonical_json(value) != canonical_json(expected):
        raise ValueError(f"{label} differs")


def verify_recovery_wall_receipt(output: Path, plan: dict) -> dict:
    """Verify against the caller's independently obtained preflight allocation.

    This layer authenticates file relationships relative to that trusted plan.
    It does not qualify an episode or infer an elapsed time from a summary.
    """
    report = {
        "envelope_verified": False,
        "journal_records": 0,
        "wall_timing": "NOT_VERIFIED",
        "physical_proof": "NOT_VERIFIED",
        "development_eligible": False,
        "formal_wall_accepted": False,
        "g4_measured": False,
        "reason": None,
    }
    try:
        output = output.absolute()
        _plain(output)
        assignment = safe_component(plan["row"]["assignment_id"])
        attempt, protocol = plan["attempt"], plan["protocol_hash"]
        if (
            type(attempt) is not int
            or not 1 <= attempt <= 5
            or not re.fullmatch("[a-f0-9]{64}", protocol)
        ):
            raise ValueError("invalid expected attempt or protocol hash")
        directory = Path(plan["allocation_directory"])
        if "input_directory" in plan:
            inputs = Path(plan["input_directory"])
            _plain(inputs)
            if directory != inputs / "allocations":
                raise ValueError("allocation directory differs from frozen inputs")
        ledger = directory / f"{assignment}-attempt-{attempt}.json"
        expected = {
            "assignment_id": assignment,
            "attempt": attempt,
            "protocol_hash": protocol,
            "output": str(output),
        }
        allocation_bytes = _file(ledger)
        _same(_parse(allocation_bytes), {**expected, "state": "ALLOCATED"}, "canonical allocation")
        binding = {
            **expected,
            "allocation_path": str(ledger),
            "sha256": hashlib.sha256(allocation_bytes).hexdigest(),
        }

        journal_path = output / "raw-wall-checks.jsonl"
        _plain(journal_path)
        if not journal_path.is_file():
            raise ValueError("wall journal missing or nonregular")
        digest = hashlib.sha256()
        startup = begin = end = finish = terminal_check = episode = None
        with journal_path.open("rb") as stream:
            for number, line in enumerate(stream, 1):
                digest.update(line)
                if not line.endswith(b"\n"):
                    raise ValueError(f"unterminated journal row {number}")
                row = _parse(line)
                _same(row["record_seq"], number, "journal ordinal")
                kind, payload = row["kind"], row["payload"]
                if not isinstance(payload, dict) or finish is not None:
                    raise ValueError("invalid payload or records beyond FINISH")
                if number == 1:
                    if kind != "OWNER_START":
                        raise ValueError("missing OWNER_START")
                    _same(payload["allocation"], binding, "owner allocation")
                    startup = payload
                elif kind == "FAULT_BEGIN" and begin is None:
                    begin = payload
                elif kind == "FAULT_END" and begin is not None and end is None:
                    end = payload
                elif kind == "CHECK":
                    if payload["kind"] == "TERMINAL":
                        if terminal_check is not None:
                            raise ValueError("duplicate terminal check")
                        terminal_check = payload
                elif kind == "FINISH":
                    finish = payload
                elif kind not in {
                    "BACKEND_BIND_FAILED",
                    "FAULT_BEGIN_FAILED",
                    "FAULT_END_FAILED",
                    "CHECK_FAILED",
                    "EXECUTION_FAILED",
                    "INCOMPLETE",
                    "JOURNAL_FAILED",
                }:
                    raise ValueError(f"unexpected journal record {kind} at {number}")
                if kind in {"FAULT_BEGIN", "FAULT_END", "CHECK"}:
                    identity = payload["episode_id"]
                    if (
                        not isinstance(identity, str)
                        or not identity
                        or (episode is not None and identity != episode)
                    ):
                        raise ValueError(f"episode identity changed at {number}")
                    episode = identity
                report["journal_records"] = number

        if startup is None or begin is None or finish is None:
            raise ValueError("missing startup, fault BEGIN or final FINISH")
        start_bytes = _file(output / "wall-start.json")
        _same(_parse(start_bytes), {**startup, "fault_begin": begin}, "durable BEGIN")
        terminal = _parse(_file(output / "wall-terminal.json"))
        _same(terminal["schema_version"], "r07.recovery-wall.terminal.v1", "terminal schema")
        _same(terminal["journal_sha256"], digest.hexdigest(), "journal SHA256")
        _same(terminal["start_sha256"], hashlib.sha256(start_bytes).hexdigest(), "start SHA256")
        _same({key: terminal[key] for key in startup}, startup, "terminal owner")
        _same(terminal["fault_begin"], begin, "terminal BEGIN")
        _same(terminal["fault_end"], end, "terminal END")
        _same(terminal["terminal"], terminal_check, "terminal observation")
        _same(finish, {"terminal": terminal_check, "failure": terminal["failure"]}, "final FINISH")
        report["envelope_verified"] = True
    except (ValueError, OSError, KeyError, TypeError, OverflowError, RecursionError) as exc:
        report["reason"] = f"{type(exc).__name__}: {exc}"
    return report
