"""Explicit source graph over immutable raw observations and a verified terminal edge."""

from __future__ import annotations

import hashlib
import os
import tempfile
from collections.abc import Mapping
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

from cloud_edge_robot_arm.contracts import ActionResult
from cloud_edge_robot_arm.research.raw_episode_v3 import (
    ClockPairV3,
    RawEpisodeEnvelopeV3,
    RawEpisodeIdentityV3,
    RawEpisodeRecordsV3,
    RawIntervalV3,
    _digest,
    _identifier,
    _integer,
    _json,
    _load,
    _Record,
    _sha,
    _snapshot,
    _sources,
    _TerminalLatchWindow,
    _validate_raw_episode_graph,
    validate_raw_episode_v3,
)
from cloud_edge_robot_arm.research.terminal_transition_v1 import BASE_FILES, _verify_ledger
from cloud_edge_robot_arm.simulation.mujoco.backend import (
    ONLINE_ORIGINAL_SOURCE_LIFECYCLE,
    ORIGINAL_SOURCE_LIFECYCLE,
)

if TYPE_CHECKING:
    from cloud_edge_robot_arm.research.workbench_v4_terminal import WorkbenchV4TerminalInputs

SCHEMA = "rgbd.raw-episode.v4"
V4_SOURCE_PATHS = frozenset(
    {
        "src/cloud_edge_robot_arm/research/raw_episode_v4.py",
        "src/cloud_edge_robot_arm/research/terminal_transition_v1.py",
        "src/cloud_edge_robot_arm/vision/execution.py",
    }
)


@dataclass(frozen=True)
class RawV4Registration(_Record):
    generation_sha256: str
    attempt_id: str
    assignment_id: str
    source_kind: Literal["SOFTWARE_ONLY", "ONLINE_CED"]
    scene_hash: str
    asset_hash: str
    config_hash: str
    source_hashes: Mapping[str, str]

    def __post_init__(self) -> None:
        super().__post_init__()
        _sha(self.generation_sha256)
        _identifier(self.attempt_id)
        _identifier(self.assignment_id)
        for value in (self.scene_hash, self.asset_hash, self.config_hash):
            _sha(value)
        _sources(self.source_hashes)

    def matches(self, identity: RawEpisodeIdentityV3) -> bool:
        return (
            self.attempt_id == identity.attempt_id
            and self.assignment_id == identity.assignment_id
            and self.source_kind == identity.source_kind
            and self.scene_hash == identity.scene_hash
            and self.asset_hash == identity.asset_hash
            and self.config_hash == identity.config_hash
            and self.source_hashes == identity.source_hashes
        )


@dataclass(frozen=True)
class OriginalFileV4(_Record):
    sha256: str
    bytes: int

    def __post_init__(self) -> None:
        super().__post_init__()
        _sha(self.sha256)
        _integer(self.bytes, 0)


@dataclass(frozen=True)
class TerminalReadV4(_Record):
    start: ClockPairV3
    end: ClockPairV3
    operation_before: int
    operation_after: int
    command_before: int
    command_after: int
    physics_sha256: str

    def __post_init__(self) -> None:
        super().__post_init__()
        for value in (
            self.operation_before,
            self.operation_after,
            self.command_before,
            self.command_after,
        ):
            _integer(value, 0)
        _sha(self.physics_sha256)


@dataclass(frozen=True)
class CommandEndV4(_Record):
    operation_id: int
    physics: Mapping[str, Any]
    physics_sha256: str

    def __post_init__(self) -> None:
        super().__post_init__()
        _integer(self.operation_id, 1)
        _snapshot(self.physics)
        if _digest(self.physics) != self.physics_sha256:
            raise ValueError("command_end_digest")


@dataclass(frozen=True)
class StopReturnV4(_Record):
    purpose_id: str
    clock: ClockPairV3
    operation_cursor: int
    command_seq: int
    result: Mapping[str, Any]

    def __post_init__(self) -> None:
        super().__post_init__()
        _identifier(self.purpose_id)
        _integer(self.operation_cursor, 1)
        _integer(self.command_seq, 1)
        action = ActionResult.model_validate(_load(_json(self.result)))
        if (
            set(self.result) != set(ActionResult.model_fields)
            or action.action_type != "SAFE_STOP"
            or self.result["success"] is not True
            or action.state_after.get("estop_engaged") is not True
            or action.state_after.get("stopped") is not True
            or type(action.details.get("physics_steps")) is not int
            or action.details["physics_steps"] != 0
        ):
            raise ValueError("safe_stop_return_unproven")


@dataclass(frozen=True)
class RawV4Manifest(_Record):
    schema_version: Literal["rgbd.raw-episode.v4"]
    scope: Literal["SOURCE_CONSISTENCY_ONLY"]
    registration: RawV4Registration
    identity: RawEpisodeIdentityV3
    reset_source: Mapping[str, Any]
    source_lifecycle: tuple[str, ...]
    attempted_faults: int
    provenance_violations: int
    integration_interval_id: str
    integration_sha256: str
    terminal: TerminalReadV4
    variant: Literal["UNCHANGED", "SAFE_STOP_LATCH"]
    hold_end: CommandEndV4 | None
    emergency_end: CommandEndV4 | None
    stop_return: StopReturnV4 | None
    originals: Mapping[str, OriginalFileV4]

    def __post_init__(self) -> None:
        super().__post_init__()
        _identifier(self.integration_interval_id)
        _sha(self.integration_sha256)
        _integer(self.attempted_faults, 0)
        _integer(self.provenance_violations, 0)
        evidence = (self.hold_end, self.emergency_end, self.stop_return)
        if not (
            self.variant == "UNCHANGED"
            and all(value is None for value in evidence)
            or self.variant == "SAFE_STOP_LATCH"
            and all(value is not None for value in evidence)
        ):
            raise ValueError("closed_terminal_variant")


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def raw_v3_report_matches(report: Mapping[str, Any], view: Mapping[str, Any]) -> bool:
    """Check the original writer's full verdict without using v3 to approve v4."""
    return (
        set(report)
        == {
            "scope",
            "source_consistency",
            "continuous_motion",
            "utc_mapping",
            "reasons",
            "file_hashes",
            "allocated_actions",
            "allocated_acquisitions",
        }
        and report["scope"] == "SOURCE_CONSISTENCY_ONLY"
        and report["continuous_motion"] == "NOT_CERTIFIED"
        and report["utc_mapping"] == "UNAVAILABLE"
        and report["source_consistency"] == view["status"]
        and report["reasons"] == view["reasons"]
        and report["allocated_actions"] == view["counts"]["allocated_actions"]
        and report["allocated_acquisitions"] == view["counts"]["allocated_acquisitions"]
    )


def _end(interval: RawIntervalV3) -> ClockPairV3:
    if interval.end is None:
        raise ValueError("missing_operation_end")
    return interval.end


def _ordered(*pairs: ClockPairV3) -> bool:
    return all(left.mono_after_ns <= right.mono_before_ns for left, right in pairwise(pairs))


def _check_clocks(manifest: RawV4Manifest, envelope: RawEpisodeEnvelopeV3) -> None:
    terminal = manifest.terminal
    digest = envelope.clock_descriptor.digest()
    clocks = [terminal.start, terminal.end]
    if manifest.stop_return is not None:
        clocks.insert(0, manifest.stop_return.clock)
    _require(
        _ordered(*clocks)
        and all(left.sequence < right.sequence for left, right in pairwise(clocks))
        and all(
            c.clock_domain_id == envelope.identity.clock_domain_id and c.descriptor_hash == digest
            for c in clocks
        ),
        "terminal_read_clocks",
    )


def _verify_stop(
    manifest: RawV4Manifest,
    envelope: RawEpisodeEnvelopeV3,
    records: RawEpisodeRecordsV3,
    intervals: Mapping[str, RawIntervalV3],
    anchor: RawIntervalV3,
) -> _TerminalLatchWindow:
    hold_end, emergency_end, returned = (
        manifest.hold_end,
        manifest.emergency_end,
        manifest.stop_return,
    )
    assert hold_end is not None and emergency_end is not None and returned is not None
    hold_id, emergency_id = hold_end.operation_id, emergency_end.operation_id
    terminal = manifest.terminal
    parent = intervals[returned.purpose_id]
    hold, emergency, control = (
        intervals[f"operation-{i}"] for i in (hold_id, emergency_id, emergency_id + 1)
    )
    post = envelope.terminal_state_payload
    step, sim_time = post["physics_step"], post["sim_time_s"]
    _require(
        parent.kind == "TERMINATION"
        and returned.operation_cursor == emergency_id + 1
        and returned.command_seq == terminal.command_after
        and emergency_id == hold_id + 1
        and (hold.kind, emergency.kind, control.kind) == ("COMMAND", "COMMAND", "CONTROL_APPLY")
        and all(
            row.disposition == "COMPLETE"
            and row.error is None
            and row.start_step == row.end_step == step
            and row.start_sim_time_s == row.end_sim_time_s == sim_time
            for row in (parent, hold, emergency, control)
        )
        and _ordered(
            _end(anchor),
            parent.start,
            hold.start,
            _end(hold),
            emergency.start,
            control.start,
            _end(control),
            _end(emergency),
            returned.clock,
            _end(parent),
            terminal.start,
        ),
        "safe_stop_operation_order",
    )
    commands = records.commands[-2:]
    _require(len(commands) == 2, "safe_stop_command_count")
    for index, (command, interval, name) in enumerate(
        zip(commands, (hold, emergency), ("hold_current_joints", "emergency_stop"), strict=True)
    ):
        row = command.command_payload
        _require(
            command.interval_id == interval.interval_id
            and command.parent_interval_id == parent.interval_id
            and command.owner_action_span_id is None
            and command.effective_from_step == step + 1
            and command.command_seq == returned.command_seq - 1 + index
            and row["type"] == name
            and row["accepted"] is True
            and row["after_emergency_stop"] is False
            and row["episode_id"] == envelope.identity.episode_id
            and (row["physics_step"], row["sim_time_s"]) == (step, sim_time),
            "safe_stop_command_source",
        )
    _require(
        len([row for row in records.intervals if row.kind == "TERMINATION"]) == 1
        and len(
            [cmd for cmd in records.commands if cmd.command_payload["type"] == "emergency_stop"]
        )
        == 1,
        "multiple_terminal_stops",
    )
    expected = dict(hold_end.physics)
    _require(
        hold_end.physics_sha256 == manifest.integration_sha256
        and expected["estop_engaged"] is False,
        "hold_end_not_integration",
    )
    expected["estop_engaged"] = True
    _require(
        emergency_end.physics_sha256 == terminal.physics_sha256 == _digest(expected),
        "emergency_end_not_terminal_latch",
    )
    return _TerminalLatchWindow(hold.start.mono_before_ns, _end(parent).mono_after_ns)


def _verify_graph(
    manifest: RawV4Manifest,
    envelope: RawEpisodeEnvelopeV3,
    records: RawEpisodeRecordsV3,
    ledger: dict,
    listed: Mapping[str, str],
) -> dict[str, Any]:
    terminal = manifest.terminal
    post = envelope.terminal_state_payload
    _require(
        manifest.identity == envelope.identity
        and manifest.registration.matches(envelope.identity)
        and V4_SOURCE_PATHS <= envelope.identity.source_hashes.keys()
        and manifest.reset_source["asset_hash"] == envelope.identity.asset_hash
        and _digest(manifest.reset_source["config"]) == envelope.identity.config_hash
        and _digest(manifest.reset_source["scenario"]) == envelope.identity.scene_hash,
        "original_source_registration",
    )
    lifecycle = (
        ONLINE_ORIGINAL_SOURCE_LIFECYCLE
        if envelope.identity.source_kind == "ONLINE_CED"
        else ORIGINAL_SOURCE_LIFECYCLE
    )
    _require(
        manifest.source_lifecycle == lifecycle[: lifecycle.index("SEAL") + 1]
        and manifest.attempted_faults == manifest.provenance_violations == 0,
        "original_source_mutation_or_lifecycle",
    )
    _require(
        terminal.operation_before == terminal.operation_after
        and terminal.command_before == terminal.command_after
        and terminal.command_after == envelope.terminal_command_seq
        and terminal.physics_sha256 == _digest(post),
        "terminal_read_state_or_cursor",
    )
    _check_clocks(manifest, envelope)
    _require(bool(records.physics), "integration_anchor_unavailable")
    last = records.physics[-1]
    _require(
        manifest.integration_interval_id == last.physics_interval_id
        and manifest.integration_sha256 == _digest(last.post_state_payload)
        and last.physics_step == post["physics_step"]
        and last.post_state_payload["sim_time_s"] == post["sim_time_s"],
        "last_integration_anchor",
    )
    intervals = {row.interval_id: row for row in records.intervals}
    _require(len(intervals) == len(records.intervals), "ambiguous_intervals")
    anchor = intervals[manifest.integration_interval_id]
    _require(
        all(_ordered(_end(row), terminal.start) for row in records.intervals),
        "terminal_read_precedes_operation_close",
    )
    _verify_ledger(records, envelope, ledger, terminal.operation_after, listed)
    _require(
        set(ledger["allocated_purpose_interval_ids"])
        == {
            r.interval_id
            for r in records.intervals
            if r.kind in {"SETTLE", "WAIT", "VERIFY_ADVANCE", "HOLD", "TERMINATION"}
        }
        and len(ledger["allocated_purpose_interval_ids"])
        == len(set(ledger["allocated_purpose_interval_ids"]))
        and ledger["allocated_acquisition_ids"] == list(envelope.allocated_acquisition_ids)
        and ledger["allocated_action_span_ids"] == list(envelope.allocated_action_span_ids),
        "operation_allocation_inventory",
    )
    after_integration = [
        r
        for r in records.intervals
        if r.start.mono_before_ns >= _end(anchor).mono_after_ns
        and r.kind in {"COMMAND", "CONTROL_APPLY", "PHYSICS_STEP"}
    ]
    if manifest.variant == "UNCHANGED":
        _require(
            not after_integration
            and not any(r.kind == "TERMINATION" for r in records.intervals)
            and post["estop_engaged"] is False
            and not any(
                cmd.command_payload["type"] == "emergency_stop" for cmd in records.commands
            ),
            "unexplained_terminal_operation",
        )
        latch = None
    else:
        latch = _verify_stop(manifest, envelope, records, intervals, anchor)
        assert manifest.hold_end is not None and manifest.emergency_end is not None
        expected_ids = [
            manifest.hold_end.operation_id,
            manifest.emergency_end.operation_id,
            manifest.emergency_end.operation_id + 1,
        ]
        _require(
            [r.interval_id for r in after_integration] == [f"operation-{i}" for i in expected_ids],
            "foreign_terminal_mutation",
        )
    view = _validate_raw_episode_graph(envelope, records, latch=latch).to_payload()
    return {
        **view,
        "schema_version": SCHEMA,
        "source_digest": manifest.digest(),
        "terminal_variant": manifest.variant,
    }


def _manifest_path(raw: Path) -> Path:
    return raw.parent / "raw_episode_v4" / "manifest.json"


def raw_episode_v4_claimed(raw: Path) -> bool:
    directory = _manifest_path(raw).parent
    return directory.exists() or directory.is_symlink()


def claim_raw_episode_v4(raw: Path) -> None:
    directory = _manifest_path(raw).parent
    directory.mkdir(mode=0o700, exist_ok=False)
    raw.mkdir(mode=0o700, exist_ok=False)


def read_sealed_original_files(
    raw: Path, expected: Mapping[str, OriginalFileV4]
) -> dict[str, bytes]:
    files = {}
    for name, seal in expected.items():
        relative = Path(name)
        _require(
            not relative.is_absolute()
            and ".." not in relative.parts
            and relative.as_posix() == name,
            "foreign_original_path",
        )
        path = raw / relative
        _require(
            path.resolve() == raw.resolve() / relative and path.is_file(), "missing_original_file"
        )
        with path.open("rb") as stream:
            _require(os.fstat(stream.fileno()).st_size == seal.bytes, "original_length_changed")
            if name in BASE_FILES or name in {"raw-artifacts.json", "worker-source.json"}:
                data = stream.read()
                digest = hashlib.sha256(data).hexdigest()
                files[name] = data
            else:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
        _require(digest == seal.sha256, "original_digest_changed")
    return files


def verify_raw_episode_v4(
    raw_directory: Path,
    *,
    expected_registration: RawV4Registration,
    source_root: Path,
    online_terminal: WorkbenchV4TerminalInputs | None = None,
) -> dict[str, Any]:
    """Read a new sealed graph. Existing v3 and v1 directories never claim v4 registration."""
    raw = Path(raw_directory)
    path = _manifest_path(raw)
    if not path.parent.exists():
        return {"status": "MISSING", "reasons": ["v4_not_registered"]}
    if not path.exists():
        return {"status": "INCOMPLETE", "reasons": ["v4_manifest_unsealed"]}
    try:
        _require(not path.is_symlink() and not path.parent.is_symlink(), "foreign_manifest_path")
        manifest_bytes = path.read_bytes()
        manifest = RawV4Manifest.from_json(manifest_bytes.decode())
        _require(manifest.registration == expected_registration, "unexpected_source_registration")
        from cloud_edge_robot_arm.vision.worker_owner import pin_worker_source_inventory

        pin_worker_source_inventory(
            source_root, manifest.registration.source_hashes, required_paths=V4_SOURCE_PATHS
        )
        files = read_sealed_original_files(raw, manifest.originals)
        report = _load(files["raw-artifacts.json"].decode())
        listed = report["file_hashes"]
        _require(
            BASE_FILES <= listed.keys()
            and set(manifest.originals) == listed.keys() | {"raw-artifacts.json"}
            and all(manifest.originals[name].sha256 == digest for name, digest in listed.items()),
            "incomplete_original_inventory",
        )
        envelope = RawEpisodeEnvelopeV3.from_json(files["raw-envelope.json"].decode())
        records = RawEpisodeRecordsV3.from_json(files["raw-records.json"].decode())
        v3_view = validate_raw_episode_v3(envelope, records).to_payload()
        _require(
            v3_view == _load(files["raw-consistency.json"].decode()),
            "v3_original_report_not_reproducible",
        )
        _require(
            raw_v3_report_matches(report, v3_view)
            and (
                manifest.variant != "UNCHANGED"
                or (v3_view["status"], v3_view["reasons"]) == ("COMPLETE", [])
            ),
            "base_source_verdict_not_accepted",
        )
        ledger = _load(files["allocation-ledger.json"].decode())
        _require(not ledger["observer_failures"], "original_operation_observer_failed")
        _require(
            envelope.original_file_hashes
            == {
                name: sha
                for name, sha in listed.items()
                if name not in BASE_FILES | {"worker-source.json"}
            },
            "original_media_inventory",
        )
        if manifest.registration.source_kind == "ONLINE_CED":
            if online_terminal is None:
                return {
                    "status": "INCOMPLETE",
                    "reasons": ["independent_live_worker_originals_unavailable"],
                }
            from cloud_edge_robot_arm.research.workbench_v4_terminal import (
                WorkbenchV4TerminalInputs,
                verify_workbench_v4_terminal,
            )

            _require(
                type(online_terminal) is WorkbenchV4TerminalInputs
                and "worker-source.json" in files
                and hashlib.sha256(manifest_bytes).hexdigest() == online_terminal.manifest_sha256,
                "missing_or_foreign_live_worker_source",
            )
            graph = _verify_graph(manifest, envelope, records, ledger, listed)
            if graph["status"] != "COMPLETE":
                return graph
            graph["online_terminal"] = verify_workbench_v4_terminal(
                online_terminal,
                manifest,
                _load(files["worker-source.json"].decode()),
                records=records,
            )
            return graph
        _require(
            online_terminal is None
            and "worker-source.json" not in files
            and not (raw / "worker-source.json").exists(),
            "mixed_worker_source_domain",
        )
        return _verify_graph(manifest, envelope, records, ledger, listed)
    except (AttributeError, IndexError, KeyError, OSError, TypeError, ValueError) as error:
        return {"status": "INVALID", "reasons": [str(error)]}


def publish_raw_episode_v4(raw: Path, manifest: RawV4Manifest) -> None:
    """Publish one immutable registration without replacing another trial or older raw files."""
    path = _manifest_path(raw)
    _require(path.parent.is_dir() and not path.parent.is_symlink(), "foreign_manifest_path")
    encoded = (_json(manifest) + "\n").encode()
    staging = tempfile.NamedTemporaryFile(dir=path.parent, prefix=".pending-", delete=False)
    temp = Path(staging.name)
    try:
        with staging:
            staging.write(encoded)
            staging.flush()
            os.fsync(staging.fileno())
        try:
            os.link(temp, path)
        except FileExistsError:
            _require(not path.is_symlink() and path.read_bytes() == encoded, "v4_already_sealed")
        else:
            fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
    finally:
        temp.unlink()
