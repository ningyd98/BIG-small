"""Recheck the private native validator receipt without action or method access."""

import argparse
import hashlib
import json
import sys
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from cloud_edge_robot_arm.contracts import RobotState, TaskContract, TaskStep
from cloud_edge_robot_arm.edge.evidence.conditions import ConditionSpec, OnlineEvidenceSnapshot
from cloud_edge_robot_arm.edge.evidence.models import ActionEvidenceContract, VisualEvidence
from cloud_edge_robot_arm.edge.evidence.validator import validate_evidence
from cloud_edge_robot_arm.vision.observations import RGBDObservation


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def action_from_record(value):
    value = dict(value)
    visual = value.pop("evidence")
    value["evidence"] = VisualEvidence(
        **(visual | {"captured_at": datetime.fromisoformat(visual["captured_at"])})
    )
    for field in ("preconditions", "postconditions"):
        value[field] = tuple(ConditionSpec(**spec) for spec in value[field])
    return ActionEvidenceContract(**value)


def replay(record):
    source = record["online"]
    online = OnlineEvidenceSnapshot(
        **(
            source
            | {
                "observation": RGBDObservation.model_validate(source["observation"]),
                "robot_state": RobotState.model_validate(source["robot_state"]),
            }
        )
    )
    contract = TaskContract.model_validate(record["contract"])
    step = TaskStep.model_validate(record["step"])
    action = action_from_record(record["action"])
    if not (
        record["backend_episode_id"] == online.observation.episode_id
        and record["context_hash"] == online.context_hash == action.context_hash
        and record["calibration_version"] == (online.observation.calibration_version or "")
        and online.plan_version == contract.plan_version == action.plan_version
        and online.command_seq == contract.command_seq == action.command_seq
        and any(
            item.step_id == step.step_id and item.skill == step.skill for item in contract.steps
        )
        and isinstance(record["monotonic_before_ns"], int)
        and isinstance(record["monotonic_after_ns"], int)
        and record["monotonic_before_ns"] <= record["monotonic_after_ns"]
    ):
        raise ValueError("private receipt identity mismatch")
    now = datetime.fromisoformat(record["sampled_at"])
    result = validate_evidence(
        action, now, record["context_hash"], record["calibration_version"], online_evidence=online
    )
    if canonical(asdict(result)) != canonical(record["result"]):
        raise ValueError("recorded native gate result cannot be replayed")
    return {
        "ordinal": record["ordinal"],
        "phase": record["phase"],
        "boundary": record["boundary"],
        "skill": step.skill.value,
        "status": result.status,
        "calibration_version": record["calibration_version"],
        "frame_sha256": online.observation.checksum_sha256,
        "clock_bracket_ns": record["monotonic_after_ns"] - record["monotonic_before_ns"],
    }


def read_receipt(path):
    serialized = path.read_bytes()
    receipt = json.loads(serialized)
    if serialized != canonical(receipt) + b"\n":
        raise ValueError("private receipt serialization mismatch")
    if receipt["schema"] != "g3.native-gate-commit.private.v1":
        raise ValueError("unknown private receipt schema")
    if receipt["available"] is not True or receipt["failure"] is not None or not receipt["records"]:
        raise ValueError("private receipt lacks a complete sequence")
    head = "0" * 64
    records = []
    for index, envelope in enumerate(receipt["records"], 1):
        contents = {"record": envelope["record"], "previous_sha256": head}
        head = hashlib.sha256(canonical(contents)).hexdigest()
        if envelope != contents | {"sha256": head} or envelope["record"]["ordinal"] != index:
            raise ValueError("private record hash chain mismatch")
        records.append(replay(envelope["record"]))
    if head != receipt["head_sha256"]:
        raise ValueError("private receipt head mismatch")
    return {
        "scope": "PRIVATE_NATIVE_VALIDATOR_REPLAY",
        "receipt_sha256": hashlib.sha256(serialized).hexdigest(),
        "head_sha256": head,
        "records": records,
        "formal_opportunities_added": 0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    print(json.dumps(read_receipt(args.receipt), sort_keys=True), file=sys.stdout)
