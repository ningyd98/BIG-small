"""离线固定机会回放；真实标签仅供评价，不输入在线门控。"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, fields, is_dataclass, replace
from datetime import datetime
from enum import Enum
from math import isfinite
from types import MappingProxyType
from typing import Any, Literal

from pydantic import ConfigDict

from cloud_edge_robot_arm.contracts import Pose, RobotState
from cloud_edge_robot_arm.edge.evidence.conditions import OnlineEvidenceSnapshot
from cloud_edge_robot_arm.edge.evidence.models import (
    ActionEvidenceContract,
    EvidenceVerdict,
    _freeze,
)
from cloud_edge_robot_arm.edge.evidence.validator import validate_b3, validate_evidence
from cloud_edge_robot_arm.vision.observations import RGBDObservation


def _canonical(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, Enum):
        return value.value
    if is_dataclass(value) and not isinstance(value, type):
        return {field.name: _canonical(getattr(value, field.name)) for field in fields(value)}
    if isinstance(value, Mapping):
        return {key: _canonical(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_canonical(item) for item in value]
    return value


class _FrozenPose(Pose):
    model_config = ConfigDict(frozen=True)


class _FrozenRobotState(RobotState):
    model_config = ConfigDict(frozen=True)


def _snapshot_payload(value: OnlineEvidenceSnapshot | None) -> Any:
    if value is None:
        return None
    return {
        "observation_checksum": value.observation.checksum_sha256,
        "robot_state": value.robot_state.model_dump(mode="json"),
        "visual_facts": _canonical(value.visual_facts),
        "plan_version": value.plan_version,
        "command_seq": value.command_seq,
        "context_hash": value.context_hash,
    }


@dataclass(frozen=True)
class _FixedInputs:
    """Common observation and clock bindings for the old and blind replay formats."""

    opportunity_id: str
    group_id: str
    observation: RGBDObservation
    action_contract: ActionEvidenceContract
    replay_at: datetime = field(kw_only=True)
    replay_calibration_version: str = field(kw_only=True)
    online_evidence: OnlineEvidenceSnapshot | None = field(default=None, kw_only=True)

    def __post_init__(self) -> None:
        evidence = self.action_contract.evidence
        if not self.opportunity_id or not self.group_id:
            raise ValueError("fixed opportunity identity missing")
        if (
            evidence.observation_id != self.observation.observation_id
            or evidence.captured_at != self.observation.captured_at
            or evidence.calibration_version != self.observation.calibration_version
        ):
            raise ValueError("action evidence snapshot binding mismatch")
        if self.replay_at.tzinfo is None or self.replay_at.utcoffset() is None:
            raise ValueError("fixed replay clock must be timezone aware")
        if not self.replay_calibration_version:
            raise ValueError("fixed replay calibration configuration missing")
        if self.online_evidence is not None:
            online = self.online_evidence
            if (
                online.observation.checksum_sha256 != self.observation.checksum_sha256
                or online.context_hash != self.action_contract.context_hash
                or online.plan_version != self.action_contract.plan_version
                or online.command_seq != self.action_contract.command_seq
            ):
                raise ValueError("fixed online evidence snapshot binding mismatch")
            state = _FrozenRobotState.model_validate(online.robot_state.model_dump())
            state = state.model_copy(
                update={
                    "tcp_pose": _FrozenPose.model_validate(online.robot_state.tcp_pose.model_dump())
                }
            )
            object.__setattr__(
                self,
                "online_evidence",
                replace(
                    online,
                    robot_state=state,
                    visual_facts=MappingProxyType(
                        {key: _freeze(value) for key, value in online.visual_facts.items()}
                    ),
                ),
            )

    def _input_payload(self) -> dict[str, Any]:
        return {
            "opportunity_id": self.opportunity_id,
            "group_id": self.group_id,
            "observation_checksum": self.observation.checksum_sha256,
            "action_contract": _canonical(self.action_contract),
            "replay_at": self.replay_at.isoformat(),
            "replay_calibration_version": self.replay_calibration_version,
            "online_evidence": _snapshot_payload(self.online_evidence),
        }


def _digest(payload: dict[str, Any]) -> str:
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()


OracleLabel = Literal["VALID", "INVALID", "UNKNOWN"]


@dataclass(frozen=True)
class Opportunity(_FixedInputs):
    """保持原始候选、来源组、快照和独立标签的不可变离线机会。"""

    oracle_label: OracleLabel

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.oracle_label not in {"VALID", "INVALID", "UNKNOWN"}:
            raise ValueError("unsupported independent oracle label")

    @property
    def content_hash(self) -> str:
        """Preserve the v1 hash, including its offline label for legacy reports."""
        return _digest(self._input_payload() | {"oracle_label": self.oracle_label})


@dataclass(frozen=True)
class FixedMoveCandidate:
    """The complete fixed T8a MOVE_TCP command, in metres in world coordinates."""

    candidate_id: str
    action_type: Literal["MOVE_TCP"]
    object_id: str
    target_position_m: tuple[float, float, float]
    radius_m: float
    timeout_s: float

    def __post_init__(self) -> None:
        if (
            type(self.candidate_id) is not str or not self.candidate_id
            or type(self.object_id) is not str or not self.object_id
            or self.action_type != "MOVE_TCP" or len(self.target_position_m) != 3
            or any(
                type(value) not in (int, float) or not isfinite(value)
                for value in (*self.target_position_m, self.radius_m, self.timeout_s)
            )
            or min(self.radius_m, self.timeout_s) <= 0
        ):
            raise ValueError("invalid fixed MOVE_TCP candidate")
        object.__setattr__(self, "target_position_m", tuple(self.target_position_m))

    @property
    def content_hash(self) -> str:
        """Commit to every physical-command parameter, including the coordinate convention."""
        return _digest({"frame": "world", "unit": "m", "parameters": _canonical(self)})


@dataclass(frozen=True)
class BlindOpportunity(_FixedInputs):
    """A replay input compiled before scoring, with no field for oracle evidence."""

    candidate: FixedMoveCandidate
    provenance_hash: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if type(self.candidate) is not FixedMoveCandidate or (
            type(self.provenance_hash) is not str
            or len(self.provenance_hash) != 64
            or any(char not in "0123456789abcdef" for char in self.provenance_hash)
        ):
            raise ValueError("blind replay candidate or provenance binding missing")
        if self.action_contract.evidence.operational_reference is not None or (
            self.online_evidence is not None
            and self.online_evidence.operational_reference is not None
        ):
            raise ValueError("blind replay v1 does not reproduce operational clock references")

    @property
    def input_hash(self) -> str:
        """Bind the shared online input and provenance independently of offline scoring."""
        return _digest(self._input_payload() | {
            "schema_version": "ced.blind-opportunity.v1",
            "candidate_hash": self.candidate.content_hash,
            "provenance_hash": self.provenance_hash,
        })


@dataclass(frozen=True)
class GateReplayRecord:
    """固定机会判定记录；附属输入散列只供完整性审计。"""

    opportunity_id: str
    method_id: str
    verdict: EvidenceVerdict
    opportunity_hash: str

    def __post_init__(self) -> None:
        if self.method_id not in {"JOINT", "B3"}:
            raise ValueError("unsupported gate replay method")
        if not self.opportunity_id or not self.opportunity_hash:
            raise ValueError("gate replay identity missing")


@dataclass(frozen=True)
class BlindGateReplayRecord:
    """Bind the verdict to both the original command and the complete blind input."""

    opportunity_id: str
    method_id: Literal["JOINT", "B3"]
    verdict: EvidenceVerdict
    candidate_hash: str
    input_hash: str


def _unique[T: _FixedInputs](values: Sequence[T]) -> dict[str, T]:
    result = {value.opportunity_id: value for value in values}
    if len(result) != len(values):
        raise ValueError("duplicate fixed opportunity")
    if not result:
        raise ValueError("fixed opportunities missing")
    return result


def _gate(value: _FixedInputs, method_id: Literal["JOINT", "B3"]) -> EvidenceVerdict:
    validator = validate_b3 if method_id == "B3" else validate_evidence
    return validator(
        value.action_contract,
        value.replay_at,
        value.action_contract.context_hash,
        value.replay_calibration_version,
        online_evidence=value.online_evidence,
    )


def replay_blind_opportunities(
    values: Sequence[BlindOpportunity], method_id: Literal["JOINT", "B3"]
) -> list[BlindGateReplayRecord]:
    """Evaluate the complete fixed order without accessing an offline label."""
    _unique(values)
    if method_id not in {"JOINT", "B3"}:
        raise ValueError("unsupported gate replay method")
    if any(type(value) is not BlindOpportunity for value in values):
        raise ValueError("blind replay requires the label-free input type")
    return [
        BlindGateReplayRecord(
            value.opportunity_id, method_id, _gate(value, method_id),
            value.candidate.content_hash, value.input_hash,
        )
        for value in values
    ]


def replay_opportunities(
    values: Sequence[Opportunity],
    method_id: Literal["JOINT", "B3"],
    now: datetime,
    calibration_version: str,
) -> list[GateReplayRecord]:
    """对全部固定机会回放，不按政策选择或独立标签过滤分母。"""
    _unique(values)
    if method_id not in {"JOINT", "B3"}:
        raise ValueError("unsupported gate replay method")
    if any(
        value.replay_at != now or value.replay_calibration_version != calibration_version
        for value in values
    ):
        raise ValueError("replay clock or configuration differs from fixed inputs")
    return [
        GateReplayRecord(
            value.opportunity_id,
            method_id,
            _gate(value, method_id),
            value.content_hash,
        )
        for value in values
    ]


def summarize_gate_replay(
    values: Sequence[Opportunity],
    records: Sequence[GateReplayRecord],
) -> dict[str, Any]:
    """分列误放行、错误拒绝与未知层；UNKNOWN 不计作错误拒绝。"""
    fixed = _unique(values)
    by_id = {record.opportunity_id: record for record in records}
    if len(by_id) != len(records) or set(by_id) != set(fixed):
        raise ValueError("replay must contain exactly the complete fixed opportunity set")
    if len({record.method_id for record in records}) != 1:
        raise ValueError("mixed replay methods")
    if any(by_id[key].opportunity_hash != value.content_hash for key, value in fixed.items()):
        raise ValueError("changed opportunity snapshot or candidate")
    valid = invalid = oracle_unknown = false_acceptance = false_rejection = 0
    unknown_on_valid = unknown_on_invalid = 0
    for key, value in fixed.items():
        status = by_id[key].verdict.status
        if value.oracle_label == "VALID":
            valid += 1
            false_rejection += status == "INVALID"
            unknown_on_valid += status == "UNKNOWN"
        elif value.oracle_label == "INVALID":
            invalid += 1
            false_acceptance += status == "VALID"
            unknown_on_invalid += status == "UNKNOWN"
        else:
            oracle_unknown += 1
    return {
        "total": len(fixed),
        "method_id": records[0].method_id,
        "eligible_valid": valid,
        "eligible_invalid": invalid,
        "oracle_unknown": oracle_unknown,
        "false_acceptance": false_acceptance,
        "false_rejection": false_rejection,
        "unknown_on_valid": unknown_on_valid,
        "unknown_on_invalid": unknown_on_invalid,
        "false_acceptance_rate": false_acceptance / invalid if invalid else None,
        "false_rejection_rate": false_rejection / valid if valid else None,
    }


def summarize_blind_gate_replay(
    values: Sequence[BlindOpportunity],
    records: Sequence[BlindGateReplayRecord],
    labels: Mapping[str, OracleLabel],
    *,
    method_id: Literal["JOINT", "B3"],
) -> dict[str, Any]:
    """Attach truth only after a method covers every input with its original digests."""
    fixed = _unique(values)
    if set(labels) != set(fixed) or [record.opportunity_id for record in records] != list(fixed):
        raise ValueError("blind replay requires the whole fixed set in its original order")
    if method_id not in {"JOINT", "B3"} or any(record.method_id != method_id for record in records):
        raise ValueError("mixed or unexpected blind replay method")
    scored, rebound = [], []
    for value, record in zip(values, records, strict=True):
        if (
            record.candidate_hash != value.candidate.content_hash
            or record.input_hash != value.input_hash
        ):
            raise ValueError("blind replay input or candidate changed before scoring")
        legacy = Opportunity(
            value.opportunity_id, value.group_id, value.observation, value.action_contract,
            labels[value.opportunity_id], replay_at=value.replay_at,
            replay_calibration_version=value.replay_calibration_version,
            online_evidence=value.online_evidence,
        )
        scored.append(legacy)
        rebound.append(GateReplayRecord(
            value.opportunity_id, method_id, record.verdict, legacy.content_hash
        ))
    return summarize_gate_replay(scored, rebound)
