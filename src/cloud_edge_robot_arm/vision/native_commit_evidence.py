"""Bounded private evidence for the native validator, sealed outside the action path."""

from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Mapping
from dataclasses import fields, is_dataclass
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from cloud_edge_robot_arm.contracts import TaskContract, TaskStep
    from cloud_edge_robot_arm.edge.evidence.conditions import OnlineEvidenceSnapshot
    from cloud_edge_robot_arm.edge.evidence.models import ActionEvidenceContract, EvidenceVerdict


def _plain(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, Mapping):
        if any(type(key) is not str for key in value):
            raise ValueError("evidence keys must be strings")
        return {key: _plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(item) for item in value]
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    if is_dataclass(value) and not isinstance(value, type):
        return {field.name: _plain(getattr(value, field.name)) for field in fields(value)}
    if value is None or isinstance(value, (str, float, int, bool)):
        return value
    raise TypeError("unsupported value in private native evidence")


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


class NativeCommitRecorder:
    """Collect private evaluator inputs without I/O or control access during evaluation."""

    def __init__(self, *, max_records: int = 32) -> None:
        if type(max_records) is not int or not 0 < max_records <= 128:
            raise ValueError("max_records must be between 1 and 128")
        self._limit = max_records
        self._records: list[dict[str, Any]] = []
        self._failure: str | None = None

    def record_gate(
        self,
        *,
        phase: str,
        boundary: str,
        clock: tuple[int | None, datetime, int | None],
        online: OnlineEvidenceSnapshot,
        action: ActionEvidenceContract,
        result: EvidenceVerdict,
        calibration_version: str,
        contract: TaskContract,
        step: TaskStep,
        role_bundle_hash: str,
        physics_step: int,
        backend_episode_id: str | None,
        worker: Mapping[str, str] | None,
    ) -> None:
        if self._failure is not None:
            return
        if len(self._records) >= self._limit:
            self._failure = "record_limit"
            return
        try:
            before, sampled_at, after = clock
            if before is None or after is None or not 0 <= before <= after:
                raise ValueError("missing monotonic bracket")
            if sampled_at.utcoffset() is None:
                raise ValueError("missing UTC timebase")
            if backend_episode_id != online.observation.episode_id:
                raise ValueError("capture is not from the observed backend")
            payload = {
                "ordinal": len(self._records) + 1,
                "phase": phase,
                "boundary": boundary,
                "sampled_at": sampled_at.isoformat(),
                "monotonic_before_ns": before,
                "monotonic_after_ns": after,
                "backend_episode_id": backend_episode_id,
                "physics_step": physics_step,
                "role_bundle_hash": role_bundle_hash,
                "context_hash": online.context_hash,
                "calibration_version": calibration_version,
                "contract": _plain(contract),
                "step": _plain(step),
                "action": _plain(action),
                "online": _plain(online),
                "result": _plain(result),
                "worker": _plain(worker),
            }
            self._records.append(payload)
        except Exception as error:
            self._failure = type(error).__name__

    def seal(self, path: Path) -> None:
        """Publish an exclusive, private, hash-chained receipt after the run finishes."""
        head = "0" * 64
        chain = []
        for record in self._records:
            envelope = {"record": record, "previous_sha256": head}
            head = hashlib.sha256(_canonical(envelope)).hexdigest()
            chain.append(envelope | {"sha256": head})
        receipt = {
            "schema": "g3.native-gate-commit.private.v1",
            "available": bool(chain) and self._failure is None,
            "failure": self._failure,
            "head_sha256": head,
            "records": chain,
        }
        with NamedTemporaryFile(dir=path.parent, prefix=".native-commit-") as stream:
            stream.write(_canonical(receipt) + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
            os.link(stream.name, path)
            directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
