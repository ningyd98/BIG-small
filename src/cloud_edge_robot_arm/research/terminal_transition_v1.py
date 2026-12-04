"""Independent development evidence for a zero-step MuJoCo emergency latch."""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from collections.abc import Mapping
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path
from typing import Any, Literal

from cloud_edge_robot_arm.research.raw_episode_v3 import (
    ClockPairV3,
    RawEpisodeEnvelopeV3,
    RawEpisodeIdentityV3,
    RawEpisodeRecordsV3,
    RawIntervalV3,
    _digest,
    _integer,
    _load,
    _Record,
    _sha,
    _snapshot,
    validate_raw_episode_v3,
)

SOURCE_PATH = "src/cloud_edge_robot_arm/research/terminal_transition_v1.py"
BASE_FILES = frozenset(
    {"allocation-ledger.json", "raw-envelope.json", "raw-records.json", "raw-consistency.json"}
)
SCHEMA = "rgbd.terminal-transition.v1"
SNAPSHOT_BUDGET_NS = 5_000_000
StopOutcome = Literal["RETURNED_SUCCESS", "RETURNED_REFUSAL", "RAISED", "UNAVAILABLE"]


@dataclass(frozen=True)
class TerminalSampleV1(_Record):
    start: ClockPairV3
    end: ClockPairV3
    command_seq: int
    operation_cursor: int
    physics: Mapping[str, Any]
    physics_sha256: str

    def __post_init__(self) -> None:
        super().__post_init__()
        _snapshot(self.physics)
        _integer(self.command_seq, 0)
        _integer(self.operation_cursor, 0)
        require(self.physics_sha256 == _digest(self.physics), "sample_digest")

    @property
    def elapsed_ns(self) -> int:
        return self.end.mono_after_ns - self.start.mono_before_ns


@dataclass(frozen=True)
class TerminalTransitionV1(_Record):
    schema_version: Literal["rgbd.terminal-transition.v1"]
    scope: Literal["DEVELOPMENT_SOURCE_ONLY"]
    identity: RawEpisodeIdentityV3
    clock_descriptor_sha256: str
    transition_id: str
    allocated_attempts: int
    parent_interval_id: str | None
    snapshot_budget_ns: int
    pre: TerminalSampleV1 | None
    post: TerminalSampleV1 | None
    stop_outcome: StopOutcome
    stop_exception_type: str | None
    gaps: tuple[str, ...]
    reset_source: Mapping[str, Any]
    reset_source_sha256: str
    base_file_hashes: Mapping[str, str]

    def __post_init__(self) -> None:
        super().__post_init__()
        _integer(self.allocated_attempts, 1)
        require(self.snapshot_budget_ns == SNAPSHOT_BUDGET_NS, "observation_budget")
        _sha(self.clock_descriptor_sha256)
        require(self.reset_source_sha256 == _digest(self.reset_source), "reset_source_digest")
        for digest in self.base_file_hashes.values():
            _sha(digest)
        require(
            len(self.transition_id) == 32
            and all(c in "0123456789abcdef" for c in self.transition_id),
            "allocation_id",
        )


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def manifest_path(raw_directory: Path) -> Path:
    return raw_directory.parent / "terminal_transition_v1" / "manifest.json"


def publish_terminal_transition(raw_directory: Path, record: TerminalTransitionV1) -> None:
    """Publish the sealed manifest atomically and never replace an earlier receipt."""
    destination = manifest_path(raw_directory)
    destination.parent.mkdir(mode=0o700, exist_ok=True)
    require(not destination.parent.is_symlink(), "sidecar_directory_is_symlink")
    encoded = (
        json.dumps(record.to_payload(), sort_keys=True, indent=2, allow_nan=False) + "\n"
    ).encode()
    pending = tempfile.NamedTemporaryFile(dir=destination.parent, prefix=".pending-", delete=False)
    temporary = Path(pending.name)
    try:
        with pending:
            pending.write(encoded)
            pending.flush()
            os.fsync(pending.fileno())
        try:
            os.link(temporary, destination)
        except FileExistsError:
            require(
                not destination.is_symlink() and destination.read_bytes() == encoded,
                "sidecar_already_sealed",
            )
        else:
            fd = os.open(destination.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
    finally:
        temporary.unlink()


def _read_base(raw: Path, record: TerminalTransitionV1) -> tuple[dict, dict[str, str]]:
    path = raw / "raw-artifacts.json"
    require(not path.is_symlink(), "base_symlink")
    payload = path.read_bytes()
    require(
        hashlib.sha256(payload).hexdigest() == record.base_file_hashes[path.name], "base_digest"
    )
    report = _load(payload.decode())
    listed = report["file_hashes"]
    worker = raw / "worker-source.json"
    require(
        worker.name not in listed and not worker.exists() and not worker.is_symlink(),
        "worker_source_mixed_with_offline_diagnostic",
    )
    names = BASE_FILES & listed.keys()
    require(set(record.base_file_hashes) == names | {"raw-artifacts.json"}, "base_inventory")
    data = {}
    for name, expected in listed.items():
        path = raw / name
        require(path.resolve().is_relative_to(raw.resolve()) and not path.is_symlink(), "base_path")
        if name in names:
            require(record.base_file_hashes[name] == expected, "base_manifest_digest")
            payload = path.read_bytes()
            digest = hashlib.sha256(payload).hexdigest()
            data[name] = payload.decode()
        else:
            with path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
        require(digest == expected, "base_digest")
    return report, data


def _verify_ledger(
    records: RawEpisodeRecordsV3,
    envelope: RawEpisodeEnvelopeV3,
    ledger: dict,
    cursor: int,
    listed_files: Mapping[str, str],
) -> None:
    events = ledger["backend_operation_ledger"]
    episode = envelope.identity.episode_id
    event_key = [(r["operation_id"], r["kind"], r["phase"], r["physics_step"]) for r in events]
    reset_begin, reset_end = (1, "RESET", "BEGIN", 0), (1, "RESET", "END", 0)
    if event_key[:2] == [reset_begin, reset_end]:
        operation_keys = event_key[2:]
    elif event_key[:4] == [
        reset_begin,
        (2, "CAPTURE", "BEGIN", 0),
        (2, "CAPTURE", "END", 0),
        reset_end,
    ]:
        intervals = {r.interval_id: r for r in records.intervals}
        capture = intervals["operation-2"]
        settle = next((r for r in records.intervals if r.kind == "SETTLE"), None)
        captures = [frame for frame in records.frames if frame.interval_id == capture.interval_id]
        require(len(captures) == 1, "reset_capture_source")
        frame = captures[0]
        require(
            capture.kind == "ACQUISITION"
            and capture.disposition == "COMPLETE"
            and capture.identity == frame.identity == envelope.identity
            and capture.start_step == capture.end_step == 0
            and capture.start_sim_time_s == capture.end_sim_time_s == 0
            and capture.end is not None
            and settle is not None
            and capture.end.sequence < settle.start.sequence
            and capture.end.mono_after_ns <= settle.start.mono_before_ns
            and frame.acquisition_id == "acquisition-1"
            and frame.input_role == "SOURCE"
            and frame.source_acquisition_id is None
            and frame.transform_payload is None
            and frame.observation_payload is not None
            and frame.joined_physics_observation_hash == _digest(envelope.reset_state_payload)
            and all(join.acquisition_id != frame.acquisition_id for join in records.joins)
            and set(frame.file_hashes)
            == {
                f"frames/acquisition-1/{name}"
                for name in (
                    "depth.f32",
                    "instances.i32",
                    "mask.u8",
                    "rgb.png",
                    "source-frame.json",
                )
            }
            and all(listed_files.get(name) == digest for name, digest in frame.file_hashes.items()),
            "reset_capture_source",
        )
        operation_keys = event_key[1:3] + event_key[4:]
    else:
        raise ValueError("backend_reset_ledger")

    require(
        ledger["actual_observed_reset"] is True
        and ledger["source_binding"] == "BOUND"
        and not ledger["observer_failures"]
        and ledger["backend_operation_allocations"] == cursor
        and events[0]["episode_id"] != episode,
        "backend_reset_ledger",
    )
    kinds = {
        "COMMAND": "COMMAND",
        "CONTROL_APPLY": "CONTROL",
        "PHYSICS_STEP": "PHYSICS",
        "ACQUISITION": "CAPTURE",
    }
    operations = {}
    for interval in records.intervals:
        if interval.kind in kinds:
            match = re.fullmatch(r"operation-([1-9][0-9]*)", interval.interval_id)
            if match is None:
                raise ValueError("backend_operation_identity")
            number = int(match[1])
            require(
                2 <= number <= cursor and number not in operations, "backend_operation_identity"
            )
            operations[number] = interval
    require(sorted(operations) == list(range(2, cursor + 1)), "backend_allocation_order")
    expected = []
    for operation_id, interval in operations.items():
        if interval.end is None:
            raise ValueError("backend_interval_incomplete")
        kind = kinds[interval.kind]
        expected.append((interval.start.sequence, operation_id, kind, "BEGIN", interval.start_step))
        expected.append((interval.end.sequence, operation_id, kind, "END", interval.end_step))
    require(
        operation_keys == [row[1:] for row in sorted(expected)]
        and all(r["episode_id"] == episode for r in events[1:])
        and all(r["error"] is None and r["error_type"] is None for r in events),
        "backend_operation_ledger",
    )


def _check_stop(
    row: TerminalTransitionV1,
    envelope: RawEpisodeEnvelopeV3,
    records: RawEpisodeRecordsV3,
    ledger: dict,
    listed_files: Mapping[str, str],
) -> dict:
    pre, post = row.pre, row.post
    assert pre is not None and post is not None and row.parent_interval_id is not None
    identity = envelope.identity
    require(bool(records.physics), "last_integration_missing")
    last = records.physics[-1]
    require(pre.physics_sha256 == _digest(last.post_state_payload), "pre_not_last_integration")
    require(post.physics_sha256 == _digest(envelope.terminal_state_payload), "post_not_terminal")
    expected = dict(pre.physics)
    require(expected["estop_engaged"] is False, "pre_already_latched")
    expected["estop_engaged"] = True
    require(post.physics_sha256 == _digest(expected), "unexpected_physical_change")
    step, sim_time = expected["physics_step"], expected["sim_time_s"]
    require(expected["episode_id"] == identity.episode_id, "snapshot_episode")

    require(
        post.command_seq == pre.command_seq + 2
        and post.command_seq == len(records.commands) == envelope.terminal_command_seq
        and post.operation_cursor == pre.operation_cursor + 3,
        "stop_cursors",
    )
    intervals = {interval.interval_id: interval for interval in records.intervals}
    require(len(intervals) == len(records.intervals), "duplicate_intervals")
    parent = intervals[row.parent_interval_id]
    require(
        parent.kind == "TERMINATION"
        and ledger["allocated_purpose_interval_ids"].count(parent.interval_id) == 1,
        "termination_parent",
    )
    hold_op, estop_op, apply_op = range(pre.operation_cursor + 1, post.operation_cursor + 1)
    children = []
    for command, kind, operation_id in zip(
        records.commands[-2:],
        ("hold_current_joints", "emergency_stop"),
        (hold_op, estop_op),
        strict=True,
    ):
        payload = command.command_payload
        require(
            command.identity == identity
            and command.parent_interval_id == parent.interval_id
            and command.owner_action_span_id is None
            and command.command_seq == pre.command_seq + operation_id - hold_op + 1
            and payload["type"] == kind
            and payload["episode_id"] == identity.episode_id
            and payload["accepted"] is True
            and payload["after_emergency_stop"] is False
            and (payload["physics_step"], payload["sim_time_s"]) == (step, sim_time)
            and command.effective_from_step == step + 1
            and command.interval_id == f"operation-{operation_id}",
            "stop_command_source",
        )
        children.append(intervals[command.interval_id])
    hold, estop = children
    apply = intervals[f"operation-{apply_op}"]
    require(
        (hold.kind, estop.kind, apply.kind) == ("COMMAND", "COMMAND", "CONTROL_APPLY"),
        "stop_operation_kind",
    )
    for interval in (parent, hold, estop, apply):
        require(
            interval.identity == identity
            and interval.disposition == "COMPLETE"
            and interval.error is None
            and interval.start_step == interval.end_step == step
            and interval.start_sim_time_s == interval.end_sim_time_s == sim_time,
            "stop_interval",
        )
    events = ledger["backend_operation_ledger"]
    expected_events = [
        (hold_op, "COMMAND", "BEGIN"),
        (hold_op, "COMMAND", "END"),
        (estop_op, "COMMAND", "BEGIN"),
        (apply_op, "CONTROL", "BEGIN"),
        (apply_op, "CONTROL", "END"),
        (estop_op, "COMMAND", "END"),
    ]
    require(
        ledger["source_binding"] == "BOUND"
        and not ledger["observer_failures"]
        and ledger["backend_operation_allocations"]
        == len({event["operation_id"] for event in events})
        and [(event["operation_id"], event["kind"], event["phase"]) for event in events[-6:]]
        == expected_events
        and all(event["operation_id"] <= pre.operation_cursor for event in events[:-6])
        and all(
            event["episode_id"] == identity.episode_id
            and event["physics_step"] == step
            and event["error_type"] is None
            and event["error"] is None
            for event in events[-6:]
        ),
        "backend_stop_ledger",
    )

    _verify_ledger(records, envelope, ledger, post.operation_cursor, listed_files)

    def end(interval: RawIntervalV3) -> ClockPairV3:
        if interval.end is None:
            raise ValueError("missing_interval_end")
        return interval.end

    last_interval = intervals[last.physics_interval_id]
    clocks = (
        end(last_interval),
        parent.start,
        pre.start,
        pre.end,
        hold.start,
        end(hold),
        estop.start,
        apply.start,
        end(apply),
        end(estop),
        post.start,
        post.end,
        end(parent),
    )
    require(
        all(
            clock.clock_domain_id == identity.clock_domain_id
            and clock.descriptor_hash == row.clock_descriptor_sha256
            for clock in clocks
        )
        and all(
            left.sequence < right.sequence and left.mono_after_ns <= right.mono_before_ns
            for left, right in pairwise(clocks)
        ),
        "stop_clock_order",
    )
    return {
        "physics_step": step,
        "sim_time_s": sim_time,
        "state_fields_changed": ["estop_engaged"],
        "snapshot_budget_ns": row.snapshot_budget_ns,
        "pre_sample_ns": pre.elapsed_ns,
        "post_sample_ns": post.elapsed_ns,
        "termination_interval_ns": end(parent).mono_after_ns - parent.start.mono_before_ns,
        "command_sequences": [pre.command_seq + 1, post.command_seq],
        "operation_ids": [hold_op, estop_op, apply_op],
    }


def verify_terminal_transition_v1(
    raw_directory: Path, *, expected_reset_source_sha256: str | None = None
) -> dict[str, Any]:
    """Recompute the sidecar result and report the v3 result independently."""
    raw = Path(raw_directory)
    path = manifest_path(raw)
    if not path.parent.exists():
        return {"status": "MISSING", "reasons": ["no_registered_transition"]}
    if not path.exists() and not path.is_symlink():
        return {"status": "INCOMPLETE", "reasons": ["unsealed_manifest"]}
    result: dict[str, Any] = {}
    try:
        require(not path.is_symlink() and not path.parent.is_symlink(), "sidecar_symlink")
        row = TerminalTransitionV1.from_json(path.read_text())
        report, data = _read_base(raw, row)
        result.update(
            base_v3_status=report["source_consistency"], base_v3_reasons=report["reasons"]
        )
        require(row.allocated_attempts == 1, "repeated_stop")
        if not BASE_FILES <= data.keys():
            return dict(result, status="INCOMPLETE", reasons=["incomplete_v3_binding"])
        envelope = RawEpisodeEnvelopeV3.from_json(data["raw-envelope.json"])
        records = RawEpisodeRecordsV3.from_json(data["raw-records.json"])
        view = validate_raw_episode_v3(envelope, records)
        require(view.to_payload() == _load(data["raw-consistency.json"]), "v3_cold_read_mismatch")
        require(
            row.identity == envelope.identity
            and row.clock_descriptor_sha256 == envelope.clock_descriptor.digest()
            and SOURCE_PATH in envelope.identity.source_hashes
            and row.identity.source_kind == "SOFTWARE_ONLY",
            "source_identity",
        )
        if expected_reset_source_sha256 is None:
            return dict(result, status="INCOMPLETE", reasons=["reset_registration_unavailable"])
        require(
            row.reset_source_sha256 == expected_reset_source_sha256
            and set(row.reset_source) == {"config", "scenario", "asset_hash"}
            and row.reset_source["asset_hash"] == row.identity.asset_hash
            and _digest(row.reset_source["config"]) == row.identity.config_hash
            and _digest(row.reset_source["scenario"]) == row.identity.scene_hash,
            "reset_registration_mismatch",
        )
        if (
            row.gaps
            or row.pre is None
            or row.post is None
            or row.stop_outcome != "RETURNED_SUCCESS"
        ):
            return dict(result, status="INCOMPLETE", reasons=list(row.gaps) or ["stop_unproven"])
        require(
            row.stop_exception_type is None and row.parent_interval_id is not None, "stop_outcome"
        )
        require(
            0 <= row.pre.elapsed_ns <= row.snapshot_budget_ns
            and 0 <= row.post.elapsed_ns <= row.snapshot_budget_ns,
            "sample_duration",
        )
        # v1 can certify this one transition only if no independent v3 graph error exists.
        require(
            view.status == "INVALID"
            and list(view.reasons) == ["terminal_snapshot_mismatch"]
            and report["source_consistency"] == view.status
            and report["reasons"] == list(view.reasons),
            "unrelated_v3_failure",
        )
        result.update(
            _check_stop(
                row, envelope, records, _load(data["allocation-ledger.json"]), report["file_hashes"]
            )
        )
    except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError) as exc:
        return dict(result, status="INVALID", reasons=[str(exc)])
    return dict(result, status="COMPLETE", reasons=[])
