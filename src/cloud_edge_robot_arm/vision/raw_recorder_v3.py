"""Record actual visual-worker sources without changing control or authorizing action.

The recorder borrows the existing backend, camera and SkillExecutor. Paired clock
samples only bracket the local calls; external UTC uncertainty remains unknown.
Raw geometry is written for offline evaluation and is never returned to a policy.
"""

from __future__ import annotations

import base64
import fcntl
import hashlib
import json
import math
import os
import struct
import time
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import asdict, dataclass, is_dataclass
from datetime import UTC, datetime
from pathlib import Path
from threading import get_ident
from typing import Any
from uuid import uuid4

from cloud_edge_robot_arm.contracts import ActionResult, TaskContract, TaskStep
from cloud_edge_robot_arm.edge.runtime.skill_executor import SkillExecutor, StepExecutionResult
from cloud_edge_robot_arm.research.raw_episode_v3 import (
    ActionFrameJoinV3,
    ClockDescriptorV3,
    ClockPairV3,
    FrameAcquisitionV3,
    RawCommandV3,
    RawEpisodeEnvelopeV3,
    RawEpisodeIdentityV3,
    RawEpisodeRecordsV3,
    RawIntervalV3,
    RawPhysicsStepV3,
    RawV3ConsistencyView,
    TypedActionSpanV3,
    _replay_transform,
    validate_raw_episode_v3,
)
from cloud_edge_robot_arm.research.raw_episode_v4 import (
    SCHEMA as RAW_V4_SCHEMA,
)
from cloud_edge_robot_arm.research.raw_episode_v4 import (
    V4_SOURCE_PATHS,
    CommandEndV4,
    OriginalFileV4,
    RawV4Manifest,
    RawV4Registration,
    StopReturnV4,
    TerminalReadV4,
    claim_raw_episode_v4,
    publish_raw_episode_v4,
    raw_episode_v4_claimed,
    raw_v3_report_matches,
    read_sealed_original_files,
)
from cloud_edge_robot_arm.research.terminal_transition_v1 import (
    SNAPSHOT_BUDGET_NS,
    StopOutcome,
)
from cloud_edge_robot_arm.research.terminal_transition_v1 import (
    SOURCE_PATH as TERMINAL_TRANSITION_SOURCE_PATH,
)
from cloud_edge_robot_arm.research.workbench_v4_admission import (
    WORKBENCH_V4_SOURCE_PATHS,
    WorkbenchV4SourceAdmission,
)
from cloud_edge_robot_arm.simulation.models import SensorFrame
from cloud_edge_robot_arm.simulation.mujoco.backend import (
    ONLINE_ORIGINAL_SOURCE_LIFECYCLE,
    ORIGINAL_SOURCE_LIFECYCLE,
    BackendOperationBoundary,
    MuJoCoPhysicsBackend,
    PhysicsStepObservation,
)
from cloud_edge_robot_arm.simulation.mujoco.skill_robot import MuJoCoSkillRobot
from cloud_edge_robot_arm.simulation_runtime.sqlite_repository import SQLiteSimulationJobRepository
from cloud_edge_robot_arm.vision.capture import CapturedFrame, MuJoCoCaptureSession
from cloud_edge_robot_arm.vision.observations import RGBDObservation, observation_from_sensor_frame
from cloud_edge_robot_arm.vision.owner_registration import StepGroundingBinding, VisualOriginalPlan
from cloud_edge_robot_arm.vision.worker_owner import (
    pin_worker_source_inventory,
    read_visual_worker_lease,
)

RECORDER_SOURCE_PATHS = frozenset(
    {
        "src/cloud_edge_robot_arm/vision/raw_recorder_v3.py",
        "src/cloud_edge_robot_arm/research/raw_episode_v3.py",
        "src/cloud_edge_robot_arm/vision/capture.py",
        "src/cloud_edge_robot_arm/vision/observations.py",
        "src/cloud_edge_robot_arm/simulation/mujoco/backend.py",
        "src/cloud_edge_robot_arm/simulation/mujoco/camera.py",
        "src/cloud_edge_robot_arm/simulation/mujoco/skill_robot.py",
        "src/cloud_edge_robot_arm/edge/runtime/skill_executor.py",
    }
)
_KINDS = {
    "CONTROL": "CONTROL_APPLY",
    "PHYSICS": "PHYSICS_STEP",
    "COMMAND": "COMMAND",
    "CAPTURE": "ACQUISITION",
}
_PURPOSES = {"SETTLE", "WAIT", "VERIFY_ADVANCE", "HOLD", "TERMINATION"}
TERMINAL_TRANSITION_SOURCE_PATHS = frozenset(
    {TERMINAL_TRANSITION_SOURCE_PATH, "src/cloud_edge_robot_arm/vision/execution.py"}
)


@dataclass(frozen=True, slots=True)
class _LiveTerminalSample:
    start: tuple[int, int, datetime, int]
    end: tuple[int, int, datetime, int]
    command_seq: int
    operation_cursor: int
    physics: PhysicsStepObservation

    @property
    def elapsed_ns(self) -> int:
        return self.end[3] - self.start[1]


@dataclass(slots=True)
class _TerminalLatchSlot:
    transition_id: str
    attempts: int = 0
    parent_id: str | None = None
    pre: _LiveTerminalSample | None = None
    post: _LiveTerminalSample | None = None
    outcome: StopOutcome = "UNAVAILABLE"
    exception_type: str | None = None
    gap: str | None = None


@dataclass(slots=True)
class _RawV4Sources:
    registration: RawV4Registration | None
    sequence: int = 0
    stop_parent: str | None = None
    hold_end: BackendOperationBoundary | None = None
    emergency_end: BackendOperationBoundary | None = None
    stop_return: StopReturnV4 | None = None
    terminal: TerminalReadV4 | None = None
    claimed: bool = False
    sealed_manifest: RawV4Manifest | None = None
    sealed_report: dict[str, Any] | None = None
    gap: str | None = None


def _plain(value: Any) -> Any:
    if is_dataclass(value) and not isinstance(value, type):
        return _plain(asdict(value))
    if hasattr(value, "model_dump"):
        return _plain(value.model_dump(mode="json"))
    if isinstance(value, Mapping):
        return {str(key): _plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(item) for item in value]
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def _digest(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(_plain(value), sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()


def _error(error: BaseException) -> str:
    try:
        message = str(error)
    except BaseException:
        message = "exception message unavailable"
    return f"{type(error).__name__}: {message}"


class VisualRawRecorderV3:
    """One owner-thread source recorder; never a third executor or safety gate."""

    def __init__(
        self,
        backend: MuJoCoPhysicsBackend,
        capture: MuJoCoCaptureSession,
        executor: SkillExecutor,
        *,
        directory: Path,
        source_root: Path,
        source_hashes: Mapping[str, str],
        terminal_snapshot_budget_ns: int | None = None,
        terminal_reset_source_sha256: str | None = None,
        raw_v4_registration: RawV4Registration | None = None,
        workbench_v4_admission: WorkbenchV4SourceAdmission | None = None,
        preplan_originals: Any = None,
    ) -> None:
        if (
            not isinstance(backend, MuJoCoPhysicsBackend)
            or not isinstance(capture, MuJoCoCaptureSession)
            or not isinstance(executor, SkillExecutor)
        ):
            raise TypeError(
                "concrete existing backend, borrowed capture and SkillExecutor required"
            )
        if (
            capture._owns_backend
            or capture._backend is not backend
            or not isinstance(executor._robot, MuJoCoSkillRobot)
            or executor._robot._backend is not backend
        ):
            raise ValueError("recorder must borrow the same backend for capture and sole executor")
        self.backend, self.capture_session, self.executor = backend, capture, executor
        self.directory, self.source_root = Path(directory), Path(source_root)
        self._required_sources = RECORDER_SOURCE_PATHS
        self._workbench_v4_admission = workbench_v4_admission
        witness = backend._original_source_witness
        if workbench_v4_admission is not None:
            if (
                type(workbench_v4_admission) is not WorkbenchV4SourceAdmission
                or type(backend) is not MuJoCoPhysicsBackend
                or witness is None
                or witness.lifecycle != ONLINE_ORIGINAL_SOURCE_LIFECYCLE
                or raw_v4_registration is not None
                or terminal_snapshot_budget_ns is not None
            ):
                raise ValueError("online v4 requires the registered Workbench source mode")
            self._required_sources |= V4_SOURCE_PATHS | WORKBENCH_V4_SOURCE_PATHS
        if raw_v4_registration is not None:
            if (
                type(raw_v4_registration) is not RawV4Registration
                or type(backend) is not MuJoCoPhysicsBackend
                or witness is None
                or witness.lifecycle != ORIGINAL_SOURCE_LIFECYCLE
                or raw_v4_registration.source_kind != "SOFTWARE_ONLY"
                or dict(raw_v4_registration.source_hashes) != dict(source_hashes)
                or terminal_snapshot_budget_ns is not None
            ):
                raise ValueError("v4 requires one registered concrete MuJoCo source mode")
            self._required_sources |= V4_SOURCE_PATHS
        self._raw_v4 = (
            _RawV4Sources(raw_v4_registration)
            if raw_v4_registration is not None or workbench_v4_admission is not None
            else None
        )
        self.raw_v4_publication_error: str | None = None
        if terminal_snapshot_budget_ns is not None:
            if (
                type(terminal_snapshot_budget_ns) is not int
                or terminal_snapshot_budget_ns != SNAPSHOT_BUDGET_NS
            ):
                raise ValueError("offline diagnostic uses the fixed 5 ms observation budget")
            if terminal_reset_source_sha256 is None:
                raise ValueError("offline diagnostic requires a pre-registered reset source digest")
            self._required_sources = self._required_sources | TERMINAL_TRANSITION_SOURCE_PATHS
        elif terminal_reset_source_sha256 is not None:
            raise ValueError("terminal source digest requires the offline diagnostic budget")
        self.source_hashes = pin_worker_source_inventory(
            self.source_root, source_hashes, required_paths=self._required_sources
        )
        self._terminal_snapshot_budget_ns = terminal_snapshot_budget_ns
        self._terminal_reset_source_sha256 = terminal_reset_source_sha256
        self._terminal_latch_slot: _TerminalLatchSlot | None = None
        self._terminal_registration_gap: str | None = None
        self._terminal_unrecorded_attempts = 0
        self.terminal_transition_publication_error: str | None = None
        self._thread_id = get_ident()
        self._open = False
        self._entered = False
        self._observer_context: Any = None
        self._identity: RawEpisodeIdentityV3 | None = None
        self._original: VisualOriginalPlan | None = None
        self._descriptor: ClockDescriptorV3 | None = None
        self._record_seq = self._clock_seq = self._purpose_seq = 0
        self._intervals: list[dict[str, Any]] = []
        self._operations: dict[int, dict[str, Any]] = {}
        self._purpose_stack: list[str] = []
        self._preplan_originals = preplan_originals
        self._preplan_purposes: list[str] = []
        self._purpose_allocations: list[str] = []
        self._action_stack: list[str] = []
        self._physics: list[dict[str, Any]] = []
        self._commands: list[dict[str, Any]] = []
        self._actions: list[dict[str, Any]] = []
        self._frames: list[dict[str, Any]] = []
        self._frame_aux: dict[str, dict[str, Any]] = {}
        self._joins: list[dict[str, Any]] = []
        self._allocated_actions: list[str] = []
        self._allocated_frames: list[str] = []
        self._controls: dict[int, tuple[str, dict[str, Any]]] = {}
        self._reset_result: dict[str, Any] | None = None
        self._reset_metadata: dict[str, Any] | None = None
        self._reset_count = 0
        self._clock_domain_id = f"clock-{os.getpid()}-{uuid4().hex}"
        self._worker_source_metadata: dict[str, Any] | None = None
        self._previous_state: dict[str, Any] | None = None
        self._explicit_capture = False
        self._derived_capture = False
        self._last_online_id: str | None = None
        self._last_returned_span: str | None = None
        self._audit_failures: list[str] = []
        self.last_captured_frame: CapturedFrame | None = None

    @property
    def allocated_action_span_ids(self) -> tuple[str, ...]:
        return tuple(self._allocated_actions)

    @property
    def allocated_acquisition_ids(self) -> tuple[str, ...]:
        return tuple(self._allocated_frames)

    def _require_open(self) -> None:
        if not self._open or get_ident() != self._thread_id:
            raise RuntimeError("recorder requires its active actual owner thread")

    def __enter__(self) -> VisualRawRecorderV3:
        if self._entered or get_ident() != self._thread_id:
            raise RuntimeError("recorder lifetime cannot be reused or transferred")
        self._observer_context = self.backend.observe_operation_boundaries(self._on_boundary)
        self._observer_context.__enter__()
        self._entered = self._open = True
        # A missing observed RESET remains INCOMPLETE, but subsequent partial
        # calls can still be recorded against their actual available state.
        if self.backend._episode_id is not None:
            try:
                self._previous_state = _plain(self.backend.current_physics_observation())
            except BaseException as audit_error:
                self._audit_failures.append(_error(audit_error))
        return self

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        try:
            self.flush()
        except BaseException as audit_error:
            self._audit_failures.append(_error(audit_error))
        finally:
            if self._workbench_v4_admission is not None:
                self.backend.abandon_online_original_source_witness()
            self._observer_context.__exit__(exc_type, exc, traceback)
            self._open = False

    def bind_source(
        self, identity: RawEpisodeIdentityV3, original_plan: VisualOriginalPlan
    ) -> None:
        self._require_open()
        if self._identity is not None:
            raise RuntimeError("recorder source is already bound")
        if (
            type(identity) is not RawEpisodeIdentityV3
            or type(original_plan) is not VisualOriginalPlan
        ):
            raise TypeError("typed detached original episode and plan source required")
        identity = RawEpisodeIdentityV3.from_json(json.dumps(identity.to_payload()))
        original_plan = VisualOriginalPlan(**{**original_plan.__dict__})
        if (
            identity.episode_id != self.backend._episode_id
            or identity.owner_identity != original_plan.identity
            or identity.role_bundle_hash != original_plan.role_bundle_hash
        ):
            raise ValueError("actual episode, original owner and role source must match")
        if dict(identity.source_hashes) != dict(self.source_hashes) or any(
            self.source_hashes.get(name) != digest
            for name, digest in original_plan.source_hashes.items()
        ):
            raise ValueError("complete current recorder/original source inventory must match")
        pin_worker_source_inventory(
            self.source_root, self.source_hashes, required_paths=self._required_sources
        )
        if self._raw_v4 is not None:
            metadata = self._reset_metadata
            admission = self._workbench_v4_admission
            registration = self._raw_v4.registration
            if admission is None:
                registered_source = registration is not None and registration.matches(identity)
            else:
                registered_source = (
                    identity.source_kind == "ONLINE_CED"
                    and identity.assignment_id == admission.run_id
                    and identity.owner_identity.job_id == admission.job_id
                    and identity.role_bundle_hash == admission.role_bundle_sha256
                )
            if (
                self._reset_count != 1
                or metadata is None
                or not registered_source
                or identity.clock_domain_id != self._clock_domain_id
                or metadata["asset_hash"] != self._current_asset_hash()
                or metadata["asset_hash"] != identity.asset_hash
                or _digest(metadata["config"]) != identity.config_hash
                or _digest(metadata["scenario"]) != identity.scene_hash
            ):
                raise ValueError("v4 source differs from registered native reset")
        info = time.get_clock_info("monotonic")
        self._descriptor = ClockDescriptorV3(
            identity.clock_domain_id,
            identity.owner_identity.owner_epoch,
            "python.time.monotonic_ns",
            "python.datetime.now.UTC",
            max(1, math.ceil(info.resolution * 10**9)),
            1000,
            None,
            self.source_hashes,
        )
        if self._terminal_snapshot_budget_ns is not None:
            self._check_terminal_source(identity)
            try:
                self._terminal_latch_slot = _TerminalLatchSlot(uuid4().hex)
            except Exception as error:
                self._terminal_registration_gap = type(error).__name__
        self._identity, self._original = identity, original_plan

    def _is_native_terminal_backend(self) -> bool:
        import mujoco

        return (
            self.backend._mujoco is mujoco
            and isinstance(self.backend._model, mujoco.MjModel)
            and isinstance(self.backend._data, mujoco.MjData)
        )

    def _check_terminal_source(self, identity: RawEpisodeIdentityV3) -> None:
        metadata = self._reset_metadata
        if (
            identity.source_kind != "SOFTWARE_ONLY"
            or identity.clock_domain_id != self._clock_domain_id
            or not self._is_native_terminal_backend()
            or self._reset_count != 1
            or metadata is None
            or metadata["config"] != _plain(self.backend._config)
            or metadata["scenario"] != _plain(self.backend._scenario)
            or identity.asset_hash != metadata["asset_hash"]
            or identity.asset_hash != self._current_asset_hash()
            or identity.config_hash != _digest(metadata["config"])
            or identity.scene_hash != _digest(metadata["scenario"])
            or _digest(metadata) != self._terminal_reset_source_sha256
        ):
            raise ValueError(
                "terminal diagnostic requires the registered native SOFTWARE_ONLY reset"
            )

    @property
    def terminal_transition_requested(self) -> bool:
        return self._terminal_snapshot_budget_ns is not None

    @property
    def terminal_transition_enabled(self) -> bool:
        return self._terminal_latch_slot is not None or self._terminal_registration_gap is not None

    def _sample_terminal(self) -> _LiveTerminalSample:
        start = self._clock_pair()
        command_seq = len(self.backend._command_records)
        operation_cursor = self.backend._operation_sequence
        # The concrete backend returns a frozen snapshot made of detached scalars and tuples.
        physics = self.backend.current_physics_observation()
        return _LiveTerminalSample(
            start, self._clock_pair(), command_seq, operation_cursor, physics
        )

    def begin_terminal_latch(self, parent_id: str) -> _TerminalLatchSlot | None:
        self._require_open()
        slot = self._terminal_latch_slot
        if slot is None:
            self._terminal_unrecorded_attempts += 1
            return None
        slot.attempts += 1
        if slot.attempts != 1:
            return None
        if (
            self._purpose_stack != [parent_id]
            or self._action_stack
            or self._reset_count != 1
            or self._identity is None
            or self.backend._episode_id != self._identity.episode_id
            or not self._intervals
            or self._intervals[-1]["interval_id"] != parent_id
            or self._intervals[-1]["kind"] != "TERMINATION"
        ):
            slot.gap = "unavailable_termination_parent"
            return None
        slot.parent_id = parent_id
        slot.pre = self._sample_terminal()
        assert self._terminal_snapshot_budget_ns is not None
        if slot.pre.elapsed_ns > self._terminal_snapshot_budget_ns:
            slot.gap = "pre_sample_budget_exceeded"
        return slot

    def finish_terminal_latch(
        self,
        slot: _TerminalLatchSlot,
        result: ActionResult | None,
        stop_error: BaseException | None,
    ) -> None:
        self._require_open()
        if slot is not self._terminal_latch_slot or slot.post is not None:
            raise RuntimeError("original terminal transition slot required")
        if stop_error is not None:
            slot.outcome = "RAISED"
            slot.exception_type = type(stop_error).__name__
        elif result is not None:
            slot.outcome = "RETURNED_SUCCESS" if result.success else "RETURNED_REFUSAL"
        slot.post = self._sample_terminal()
        assert self._terminal_snapshot_budget_ns is not None
        if slot.post.elapsed_ns > self._terminal_snapshot_budget_ns:
            slot.gap = slot.gap or "post_sample_budget_exceeded"

    def mark_terminal_latch_gap(self, reason: str, *, missed_parent: bool = False) -> None:
        slot = self._terminal_latch_slot
        if slot is not None:
            slot.attempts = max(1, slot.attempts + int(missed_parent))
            slot.gap = slot.gap or reason
        elif self._terminal_registration_gap is not None:
            self._terminal_unrecorded_attempts = max(
                1, self._terminal_unrecorded_attempts + int(missed_parent)
            )

    def _publish_terminal_latch(self, hashes: Mapping[str, str]) -> None:
        slot = self._terminal_latch_slot
        if slot is None and self._terminal_unrecorded_attempts:
            slot = _TerminalLatchSlot(
                self._clock_domain_id.rsplit("-", 1)[-1],
                attempts=self._terminal_unrecorded_attempts,
                gap=f"slot_registration_failed:{self._terminal_registration_gap}",
            )
        if slot is None or not slot.attempts:
            return
        from cloud_edge_robot_arm.research.terminal_transition_v1 import (
            BASE_FILES,
            SCHEMA,
            TerminalSampleV1,
            TerminalTransitionV1,
            publish_terminal_transition,
        )

        def freeze(sample: _LiveTerminalSample | None) -> TerminalSampleV1 | None:
            if sample is None:
                return None
            state = _plain(sample.physics)
            return TerminalSampleV1(
                self._paired(sample.start),
                self._paired(sample.end),
                sample.command_seq,
                sample.operation_cursor,
                state,
                _digest(state),
            )

        assert self._identity is not None and self._descriptor is not None
        assert self._terminal_snapshot_budget_ns is not None
        assert self._terminal_reset_source_sha256 is not None and self._reset_metadata is not None
        names = BASE_FILES | {"raw-artifacts.json", "worker-source.json"}
        record = TerminalTransitionV1(
            SCHEMA,
            "DEVELOPMENT_SOURCE_ONLY",
            self._identity,
            self._descriptor.digest(),
            slot.transition_id,
            slot.attempts,
            slot.parent_id,
            self._terminal_snapshot_budget_ns,
            freeze(slot.pre),
            freeze(slot.post),
            slot.outcome,
            slot.exception_type,
            (slot.gap,) if slot.gap else (),
            self._reset_metadata,
            self._terminal_reset_source_sha256,
            {name: hashes[name] for name in names & hashes.keys()},
        )
        publish_terminal_transition(self.directory, record)

    def bind_worker_source(self, runtime: Any) -> RawEpisodeIdentityV3:
        """Derive source IDs from the current concrete job/attempt and actual reset.

        The simulation-job join and event publication are rechecked separately.
        This does not claim a transaction spanning their separate repositories.
        """
        if self._terminal_snapshot_budget_ns is not None:
            raise ValueError("terminal snapshot diagnostics are unavailable to workers")
        from cloud_edge_robot_arm.vision.worker_runtime import VisualWorkerRuntime

        self._require_open()
        if type(runtime) is not VisualWorkerRuntime:
            raise TypeError("concrete adopted VisualWorkerRuntime required")
        if self._reset_count != 1 or self._reset_result is None or self._reset_metadata is None:
            raise RuntimeError(
                "single actual observed reset and full scene/config/asset source required"
            )
        source = runtime.source
        original = runtime.original
        definition = runtime.bootstrap.definition
        registration = None
        if (
            self._reset_metadata["config"] != _plain(self.backend._config)
            or self._reset_metadata["scenario"] != _plain(self.backend._scenario)
            or self._reset_metadata["asset_hash"] != self._current_asset_hash()
        ):
            raise ValueError("actual scene/config/asset source changed since observed reset")
        if runtime.episode_id != self.backend._episode_id or dict(source.source_hashes) != dict(
            self.source_hashes
        ):
            raise ValueError("actual worker episode and original recorder source inventory differ")
        with source.job_repository.publication_guard():
            lease = read_visual_worker_lease(
                source.job_repository,
                job_id=source.job_id,
                run_id=source.run_id,
                worker_id=source.worker_id,
                lease_id=source.lease_id,
            )
            current_owner = lease.identity(
                episode_id=self.backend._episode_id,
                task_id=original.contract.task_id,
                plan_id=source.plan_id,
                robot_id=source.robot_id,
            )
            if current_owner != original.identity:
                raise ValueError(
                    "current actual worker lease/attempt differs from adopted original"
                )
            job = SQLiteSimulationJobRepository.get_job(source.job_repository, source.job_id)
            attempts = [
                row
                for row in SQLiteSimulationJobRepository.list_attempts(
                    source.job_repository, source.run_id
                )
                if row.job_id == source.job_id
                and row.attempt == lease.attempt
                and row.ended_at is None
            ]
            if len(attempts) != 1:
                raise ValueError("unique actual open attempt source required")
            attempt = attempts[0]
            assignment = {
                name: getattr(job, name)
                for name in (
                    "job_id",
                    "run_id",
                    "batch_id",
                    "backend",
                    "scenario_id",
                    "control_mode",
                    "seed",
                    "manifest_id",
                    "reproducibility_hash",
                    "draft",
                    "manifest",
                )
            }
            if (
                job.scenario_id != self._reset_metadata["scenario"]["scenario_id"]
                or job.seed != self._reset_metadata["scenario"]["seed"]
                or job.backend != "MUJOCO"
            ):
                raise ValueError("actual job assignment differs from observed reset scenario")
            attempt_source = {
                "attempt": _plain(attempt),
                "lease_id": source.lease_id,
                "lease_acquired_at": lease.acquired_at.isoformat(),
            }
            identity = RawEpisodeIdentityV3(
                "attempt-" + _digest(attempt_source),
                job.run_id,
                _digest(assignment),
                self.backend._episode_id,
                "ONLINE_CED",
                current_owner,
                _digest(self._reset_metadata["scenario"]),
                self._reset_metadata["asset_hash"],
                _digest(self._reset_metadata["config"]),
                definition.role_bundle_hash,
                definition.model_snapshot_hash,
                self.source_hashes,
                self._clock_domain_id,
            )
            admission = self._workbench_v4_admission
            if admission is not None:
                admission.validate_active_job(
                    job, lease_id=source.lease_id, worker_id=source.worker_id
                )
                if identity.role_bundle_hash != admission.role_bundle_sha256 or lease.attempt != 1:
                    raise ValueError(
                        "online raw graph source differs from its role or first attempt"
                    )
                assert self._raw_v4 is not None
                if self._raw_v4.registration is not None:
                    raise ValueError("online raw graph source may be bound only once")
                registration = RawV4Registration(
                    admission.generation_sha256,
                    identity.attempt_id,
                    identity.assignment_id,
                    "ONLINE_CED",
                    identity.scene_hash,
                    identity.asset_hash,
                    identity.config_hash,
                    self.source_hashes,
                )
        self.bind_source(identity, original)
        after = read_visual_worker_lease(
            source.job_repository,
            job_id=source.job_id,
            run_id=source.run_id,
            worker_id=source.worker_id,
            lease_id=source.lease_id,
        )
        if (
            after.identity(
                episode_id=self.backend._episode_id,
                task_id=original.contract.task_id,
                plan_id=source.plan_id,
                robot_id=source.robot_id,
            )
            != original.identity
        ):
            self._audit_failures.append("worker source changed across recorder binding")
            raise ValueError("current worker changed across source binding")
        self._worker_source_metadata = {
            "scope": "SOURCE_CONSISTENCY_ONLY",
            "assignment_hash_basis": "simulation_job_assignment.v1",
            "attempt_id_basis": "sha256.unique_open_simulation_attempt_and_lease.v1",
            "assignment": _plain(assignment),
            "attempt_source": attempt_source,
            "reset_metadata": self._reset_metadata,
            "identity": identity.to_payload(),
            "cross_repository_atomicity": False,
        }
        if registration is not None:
            assert self._raw_v4 is not None
            self._raw_v4.registration = registration
        return identity

    def _current_asset_hash(self) -> str:
        if self.backend._mjspec_xml_sha256:
            return self.backend._mjspec_xml_sha256
        assert self.backend._config is not None
        path = Path(self.backend._config.model_path)
        if any(part.is_symlink() for part in (path.absolute(), *path.absolute().parents)):
            raise ValueError("actual model source lexical symlink rejected")
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def _next_seq(self) -> int:
        self._record_seq += 1
        return self._record_seq

    def _clock_pair(self) -> tuple[int, int, datetime, int]:
        self._clock_seq += 1
        before = time.monotonic_ns()
        utc_at = datetime.now(UTC)
        after = time.monotonic_ns()
        return self._clock_seq, before, utc_at, after

    def _v4_clock(self, source: _RawV4Sources) -> ClockPairV3:
        source.sequence += 1
        before = time.monotonic_ns()
        utc_at = datetime.now(UTC)
        after = time.monotonic_ns()
        return self._paired((source.sequence, before, utc_at, after))

    @property
    def raw_v4_enabled(self) -> bool:
        return self._raw_v4 is not None

    @property
    def raw_v4_source_bound(self) -> bool:
        return (
            self._raw_v4 is not None
            and self._raw_v4.registration is not None
            and self._identity is not None
            and (self._workbench_v4_admission is None or self._worker_source_metadata is not None)
        )

    def record_raw_v4_stop_return(self, parent_id: str | None, result: ActionResult | None) -> None:
        source = self._raw_v4
        if source is None or not self.raw_v4_source_bound:
            return
        self._require_open()
        if (
            parent_id is None
            or source.stop_parent != parent_id
            or source.stop_return is not None
            or result is None
        ):
            source.gap = "safe_stop_return_unavailable"
            return
        source.stop_return = StopReturnV4(
            parent_id,
            self._v4_clock(source),
            self.backend._operation_sequence,
            len(self.backend._command_records),
            result.model_dump(mode="json"),
        )

    def _new_interval(
        self, interval_id: str, kind: str, step: int, sim_time: float
    ) -> dict[str, Any]:
        row = dict(
            interval_id=interval_id,
            record_seq=self._next_seq(),
            kind=kind,
            start=self._clock_pair(),
            end=None,
            start_step=step,
            end_step=None,
            start_sim_time_s=sim_time,
            end_sim_time_s=None,
            disposition="PARTIAL",
            error="return boundary unavailable",
        )
        self._intervals.append(row)
        return row

    def _close_interval(self, row: dict[str, Any], error: str | None = None) -> None:
        row.update(
            end=self._clock_pair(),
            end_step=self.backend.total_physics_steps,
            end_sim_time_s=self.backend.get_sim_time(),
            disposition="ABORTED" if error else "COMPLETE",
            error=error,
        )

    @contextmanager
    def purpose(self, kind: str) -> Iterator[str]:
        self._require_open()
        if kind not in _PURPOSES:
            raise ValueError(
                "explicit existing settle/wait/verify/hold/termination purpose required"
            )
        self._purpose_seq += 1
        interval_id = f"purpose-{self._purpose_seq}"
        self._purpose_allocations.append(interval_id)
        row = None
        try:
            row = self._new_interval(
                interval_id, kind, self.backend.total_physics_steps, self.backend.get_sim_time()
            )
        except BaseException as audit_error:
            self._audit_failures.append(_error(audit_error))
        self._purpose_stack.append(interval_id)
        if self._preplan_originals is not None:
            self._preplan_purposes.append(kind)
        if kind == "TERMINATION" and self._raw_v4 is not None:
            if self._raw_v4.stop_parent is None:
                self._raw_v4.stop_parent = interval_id
            else:
                self._raw_v4.gap = "multiple_stop_intervals"
        error = None
        try:
            yield interval_id
        except BaseException as operation_error:
            error = _error(operation_error)
            raise
        finally:
            self._purpose_stack.pop()
            if self._preplan_originals is not None:
                self._preplan_purposes.pop()
            try:
                if row is not None:
                    self._close_interval(row, error)
            except BaseException as audit_error:
                self._audit_failures.append(_error(audit_error))

    def _on_boundary(self, event: BackendOperationBoundary) -> None:
        self._record_boundary(event)
        originals = self._preplan_originals
        if originals is None:
            return
        try:
            operation = self._operations.get(event.operation_id) or {}
            payload: Any = None
            if event.phase == "END":
                if event.kind == "CAPTURE":
                    hashes = (event.result or {}).get("pass_state_hashes", ())
                    payload = {"pass_state_hashes": _plain(hashes)}
                elif event.kind == "PHYSICS" and self._physics:
                    recorded = self._physics[-1]
                    if recorded["physics_interval_id"] == f"operation-{event.operation_id}":
                        payload = {
                            "physics_state": recorded["post_state_payload"],
                            "previous_state_sha256": recorded["previous_state_hash"],
                        }
                else:
                    payload = _plain(event.result)
            if event.kind == "RESET" and event.phase == "END" and payload is not None:
                payload["reset_metadata"] = self._reset_metadata
            purpose = self._preplan_purposes[-1] if self._preplan_purposes else None
            originals.observe(event, payload, purpose, operation.get("acquisition_id"))
        except (ValueError, TypeError, RuntimeError, OverflowError):
            originals.overflow = True

    def _record_boundary(self, event: BackendOperationBoundary) -> None:
        if event.kind == "RESET":
            if event.phase == "BEGIN":
                self._reset_count += 1
                self._reset_metadata = {
                    "config": _plain(self.backend._config),
                    "scenario": _plain(event.parameters.get("requested")),
                    "asset_hash": self._current_asset_hash(),
                }
            if event.phase == "END" and event.result is not None and event.error_type is None:
                self._reset_result = _plain(event.result)
                self._previous_state = self._reset_result["physics_state"]
                if (
                    self._reset_metadata is None
                    or self._reset_metadata["asset_hash"] != self._current_asset_hash()
                    or self._reset_metadata["config"] != _plain(self.backend._config)
                    or self._reset_metadata["scenario"] != _plain(self.backend._scenario)
                ):
                    self._reset_metadata = None
                    self._audit_failures.append(
                        "actual reset scene/config/asset changed across boundaries"
                    )
            return
        if event.phase == "BEGIN":
            # Allocation precedes clock, conversion or persistence work.
            acquisition_id = None
            if event.kind == "CAPTURE":
                acquisition_id = f"acquisition-{len(self._allocated_frames) + 1}"
                self._allocated_frames.append(acquisition_id)
            allocated_operation: dict[str, Any] = dict(
                parameters=event.parameters,
                acquisition_id=acquisition_id,
                parent=self._purpose_stack[-1] if self._purpose_stack else "unbracketed-operations",
                action=self._action_stack[-1] if self._action_stack else None,
                input_role=(
                    "ONLINE" if self._explicit_capture and not self._derived_capture else "SOURCE"
                ),
                row=None,
            )
            self._operations[event.operation_id] = allocated_operation
            allocated_operation["row"] = self._new_interval(
                f"operation-{event.operation_id}",
                _KINDS[event.kind],
                event.physics_step,
                event.sim_time_s or 0.0,
            )
            return
        operation = self._operations.get(event.operation_id)
        if operation is None or operation["row"] is None:
            return
        row = operation["row"]
        self._close_interval(
            row, f"{event.error_type}: {event.error}" if event.error_type else None
        )
        result = event.result or {}
        if event.kind == "CONTROL" and "control_state" in result:
            payload = _plain(result["control_state"])
            self._controls[payload["physics_step"]] = (row["interval_id"], payload)
        elif event.kind == "PHYSICS" and "physics_state" in result:
            payload = _plain(result["physics_state"])
            control = self._controls.get(payload["physics_step"])
            if control is not None and self._previous_state is not None:
                self._physics.append(
                    dict(
                        record_seq=self._next_seq(),
                        physics_step=payload["physics_step"],
                        previous_state_hash=_digest(self._previous_state),
                        post_state_payload=payload,
                        control_payload=control[1],
                        physics_interval_id=row["interval_id"],
                        control_interval_id=control[0],
                        purpose_interval_id=operation["parent"],
                    )
                )
            self._previous_state = payload
        elif event.kind == "COMMAND":
            source = self._raw_v4
            if (
                source is not None and source.stop_parent == operation["parent"]
                and event.error_type is None
            ):
                commands = result.get("command_records", ())
                if (
                    len(commands) == 1 and commands[0]["accepted"] is True
                    and "physics_state" in result
                ):
                    if commands[0]["type"] == "hold_current_joints" and source.hold_end is None:
                        source.hold_end = event
                    elif commands[0]["type"] == "emergency_stop" and source.emergency_end is None:
                        source.emergency_end = event
            known = {command["command_seq"] for command in self._commands}
            for command in result.get("command_records", ()):
                if command["command_seq"] in known:
                    continue
                payload = _plain(command)
                effective = None
                if payload["accepted"]:
                    effective = payload["physics_step"] + 1
                    if payload["type"] == "joint_target" and payload["reason"].startswith(
                        "queued_until_physics_step="
                    ):
                        effective = max(effective, int(payload["reason"].split("=", 1)[1]) + 1)
                self._commands.append(
                    dict(
                        record_seq=self._next_seq(),
                        command_seq=payload["command_seq"],
                        command_payload=payload,
                        interval_id=row["interval_id"],
                        parent_interval_id=operation["parent"],
                        owner_action_span_id=operation["action"],
                        effective_from_step=effective,
                    )
                )
        elif event.kind == "CAPTURE":
            self._record_frame(event, operation)

    def _record_frame(self, event: BackendOperationBoundary, operation: dict[str, Any]) -> None:
        result = event.result or {}
        self._frame_aux[operation["acquisition_id"]] = {
            "instance_ids": tuple(result.get("instance_ids", ())),
            "instance_labels": _plain(result.get("instance_labels", {})),
        }
        observation = None
        if result.get("sensor_frame") is not None:
            try:
                observation = observation_from_sensor_frame(
                    _sensor_frame(result["sensor_frame"]), source="mujoco_camera"
                ).model_dump(mode="json")
            except BaseException as source_error:
                operation["row"].update(disposition="ABORTED", error=_error(source_error))
        camera_state = operation["parameters"].get("camera_state")
        physics = operation["parameters"].get("physics_state")
        self._frames.append(
            dict(
                record_seq=self._next_seq(),
                acquisition_id=operation["acquisition_id"],
                interval_id=operation["row"]["interval_id"],
                observation_payload=observation,
                camera_state_payload=_plain(camera_state) if camera_state else None,
                joined_physics_observation_hash=_digest(physics) if physics else None,
                pass_state_hashes=tuple(result.get("pass_state_hashes", ())),
                file_hashes={},
                input_role=operation["input_role"],
                source_acquisition_id=None,
                transform_payload=None,
                transform_source_hashes={},
            )
        )
        if observation is not None and operation["input_role"] == "ONLINE":
            self._last_online_id = operation["acquisition_id"]
            span = operation["action"] or self._last_returned_span
            if span is not None:
                self._add_join(
                    span,
                    self._frames[-1],
                    "DURING_ACTION" if operation["action"] else "AFTER_RETURN",
                )
                if operation["action"] is None:
                    self._last_returned_span = None

    def initial_frame_capture_source(
        self, original: VisualOriginalPlan, observation: RGBDObservation, *, refresh: bool
    ) -> tuple[RawEpisodeIdentityV3, str, str]:
        """Return the actual bound, stationary acquisition without exporting geometry."""
        self._require_open()
        identity = self._identity
        if (
            identity is None
            or self._worker_source_metadata is None
            or self._original is None
            or self._original.digest() != original.digest()
            or identity.owner_identity != original.identity
            or identity.episode_id != self.backend._episode_id
            or identity.asset_hash != self._current_asset_hash()
            or self._reset_count != 1
            or self._reset_metadata is None
            or self._reset_metadata["config"] != _plain(self.backend._config)
            or self._reset_metadata["scenario"] != _plain(self.backend._scenario)
            or self.backend.total_physics_steps != 120
            or self._allocated_actions
            or self._commands
            or self.backend.command_records
            or self._audit_failures
            or self.backend.operation_observer_failures
            or not self._frames
        ):
            raise RuntimeError("capture-only requires the still stationary bound worker recorder")
        frame = self._frames[-1]
        interval = next(
            (
                row for row in reversed(self._intervals)
                if row["interval_id"] == frame["interval_id"]
            ),
            None,
        )
        if (
            frame["input_role"] != ("SOURCE" if refresh else "ONLINE")
            or observation.source != "mujoco_camera"
            or frame["observation_payload"] != observation.model_dump(mode="json")
            or frame["joined_physics_observation_hash"] != _digest(self._previous_state)
            or len(frame["pass_state_hashes"]) != 3
            or len(set(frame["pass_state_hashes"])) != 1
            or interval is None
            or interval["disposition"] != "COMPLETE"
            or interval["start_step"] != 120
            or interval["end_step"] != 120
        ):
            raise RuntimeError("capture-only requires its actual original camera boundary")
        source = {key: value for key, value in frame.items() if key != "file_hashes"}
        return identity, frame["acquisition_id"], _digest(source)

    def capture(self, *, source_only: bool = False) -> RGBDObservation:
        self._require_open()
        if self._explicit_capture:
            raise RuntimeError("nested acquisition forbidden")
        transform = getattr(self.capture_session, "transform_observation", None)
        self._explicit_capture = not source_only
        self._derived_capture = callable(transform) and not source_only
        try:
            frame = self.capture_session.capture_with_instances()
            self.last_captured_frame = frame
            if self._derived_capture:
                return self._record_transformed_observation(frame.observation, transform)
            return frame.observation
        finally:
            self._explicit_capture = False
            self._derived_capture = False

    def _record_transformed_observation(
        self, observation: RGBDObservation, transform: Any
    ) -> RGBDObservation:
        """Keep the one actual camera source and its replayable online derivative."""
        if not self._frames or self._frames[-1]["observation_payload"] != observation.model_dump(
            mode="json"
        ):
            raise RuntimeError("derived input requires the recorded exact camera source")
        source = self._frames[-1]
        acquisition_id = f"acquisition-{len(self._allocated_frames) + 1}"
        self._allocated_frames.append(acquisition_id)
        row = {
            **source,
            "record_seq": self._next_seq(),
            "acquisition_id": acquisition_id,
            "input_role": "ONLINE",
            "observation_payload": None,
            "file_hashes": {},
            "source_acquisition_id": None,
            "transform_payload": None,
            "transform_source_hashes": {},
        }
        self._frames.append(row)
        self._last_online_id = None
        try:
            before = (
                self.backend._episode_id,
                self.backend.total_physics_steps,
                len(self.backend.command_records),
            )
            derived, policy, hashes = transform(observation.model_copy(deep=True))
            if (
                type(derived) is not RGBDObservation
                or not isinstance(hashes, Mapping)
                or not hashes
            ):
                raise ValueError("typed derived observation and pinned transform sources required")
            if any(self.source_hashes.get(name) != value for name, value in hashes.items()):
                raise ValueError("transform source differs from original pinned inventory")
            verified = pin_worker_source_inventory(
                self.source_root, hashes, required_paths=frozenset(hashes)
            )
            policy = _plain(policy)
            expected = _replay_transform(observation.model_dump(mode="json"), policy)
            if derived.model_dump(mode="json") != expected:
                raise ValueError("derived online pixels differ from the fixed corruption recipe")
            after = (
                self.backend._episode_id,
                self.backend.total_physics_steps,
                len(self.backend.command_records),
            )
            if after != before:
                raise RuntimeError(
                    "sensor transform changed the actual camera episode or control state"
                )
            pin_worker_source_inventory(
                self.source_root, verified, required_paths=frozenset(verified)
            )
            row.update(
                observation_payload=derived.model_dump(mode="json"),
                source_acquisition_id=source["acquisition_id"],
                transform_payload=policy,
                transform_source_hashes=verified,
            )
            self._frame_aux[acquisition_id] = dict(
                self._frame_aux.get(source["acquisition_id"], {})
            )
            self._last_online_id = acquisition_id
            span = self._action_stack[-1] if self._action_stack else self._last_returned_span
            if span is not None:
                self._add_join(span, row, "DURING_ACTION" if self._action_stack else "AFTER_RETURN")
                if not self._action_stack:
                    self._last_returned_span = None
            return derived
        except BaseException as transform_error:
            self._audit_failures.append(_error(transform_error))
            raise

    def execute_attempt(
        self,
        *,
        contract: TaskContract,
        step: TaskStep,
        attempt: int,
        grounding: StepGroundingBinding | None = None,
    ) -> StepExecutionResult:
        self._require_open()
        if self._original is None:
            raise RuntimeError("executor recording requires adopted original plan source")
        span_id = f"action-span-{len(self._allocated_actions) + 1}"
        self._allocated_actions.append(span_id)
        interval_id = f"attempt-{len(self._allocated_actions)}"
        start_step = self.backend.total_physics_steps
        row = None
        try:
            row = self._new_interval(
                interval_id, "EXECUTOR_ATTEMPT", start_step, self.backend.get_sim_time()
            )
        except BaseException as audit_error:
            self._audit_failures.append(_error(audit_error))
        command_start = len(self.backend.command_records) + 1
        self._purpose_stack.append(interval_id)
        self._action_stack.append(span_id)
        if self._last_online_id is not None:
            try:
                before = next(
                    frame
                    for frame in self._frames
                    if frame["acquisition_id"] == self._last_online_id
                )
                self._add_join(span_id, before, "BEFORE_SUBMIT")
            except BaseException as audit_error:
                self._audit_failures.append(_error(audit_error))
        result = None
        error = None
        try:
            result = self.executor.execute_attempt(contract=contract, step=step, attempt=attempt)
            return result
        except BaseException as operation_error:
            error = _error(operation_error)
            raise
        finally:
            self._action_stack.pop()
            self._purpose_stack.pop()
            if row is not None:
                try:
                    self._close_interval(row, error)
                except BaseException as audit_error:
                    self._audit_failures.append(_error(audit_error))
            try:
                action_result = result.action_result if result is not None else None
                changed = (
                    self.backend.total_physics_steps != start_step
                    or len(self.backend.command_records) + 1 != command_start
                )
                disposition = (
                    "PARTIAL"
                    if error is not None and changed
                    else "ABORTED"
                    if error is not None
                    else "RETURNED"
                    if action_result is not None
                    else "PARTIAL"
                    if changed
                    else "REJECTED"
                )
                reason = (
                    error
                    or (result.error_code if result is not None else None)
                    or ("actual action result unavailable" if action_result is None else None)
                )
                self._actions.append(
                    dict(
                        record_seq=self._next_seq(),
                        span_id=span_id,
                        original_plan=self._original,
                        step_id=step.step_id,
                        attempt=attempt,
                        grounding=grounding,
                        interval_id=interval_id,
                        command_seq_start=command_start,
                        command_seq_end=len(self.backend.command_records) + 1,
                        returned_result=action_result.model_dump(mode="json")
                        if action_result is not None
                        else None,
                        disposition=disposition,
                        error=reason,
                        executed_step_payload=step.model_dump(mode="json"),
                    )
                )
                self._last_returned_span = span_id
            except BaseException as audit_error:
                self._audit_failures.append(_error(audit_error))

    def _add_join(self, span_id: str, frame: dict[str, Any], relation: str) -> None:
        observation = frame["observation_payload"]
        self._joins.append(
            dict(
                record_seq=self._next_seq(),
                span_id=span_id,
                acquisition_id=frame["acquisition_id"],
                relation=relation,
                observation_id=observation["observation_id"],
                checksum_sha256=observation["checksum_sha256"],
            )
        )

    def join_frame(self, span_id: str, observation: RGBDObservation, relation: str) -> None:
        self._require_open()
        if span_id not in self._allocated_actions or relation not in {
            "BEFORE_SUBMIT",
            "DURING_ACTION",
            "AFTER_RETURN",
            "TERMINAL",
        }:
            raise ValueError("existing actual span and explicit frame relation required")
        frame = next(
            (
                item
                for item in self._frames
                if item["observation_payload"] is not None
                and item["observation_payload"]["observation_id"] == observation.observation_id
                and item["observation_payload"]["checksum_sha256"] == observation.checksum_sha256
            ),
            None,
        )
        if frame is None:
            raise ValueError("join requires exact original captured observation")
        self._add_join(span_id, frame, relation)

    def _paired(self, value: tuple[int, int, datetime, int]) -> ClockPairV3:
        assert self._identity is not None and self._descriptor is not None
        return ClockPairV3(self._identity.clock_domain_id, self._descriptor.digest(), *value)

    def _save_frames(self) -> dict[str, str]:
        inventory = {}
        for frame in self._frames:
            if frame["observation_payload"] is None:
                continue
            observation = RGBDObservation.model_validate(frame["observation_payload"])
            blobs = {
                "rgb.png": base64.b64decode(observation.rgb_png_base64),
                "depth.f32": base64.b64decode(observation.depth_float32_base64),
                "mask.u8": observation.valid_mask_bytes(),
            }
            aux = self._frame_aux.get(frame["acquisition_id"], {})
            ids = aux.get("instance_ids", ())
            blobs["instances.i32"] = struct.pack(f"<{len(ids)}i", *ids)
            metadata = {
                "scope": "OFFLINE_SOURCE_ONLY",
                "online_geometry_source": False,
                "observation": frame["observation_payload"],
                "camera_state": frame["camera_state_payload"],
                "pass_state_hashes": frame["pass_state_hashes"],
                "instance_labels": aux.get("instance_labels", {}),
                "instances_available": len(ids) == observation.width * observation.height,
                "instance_id_count": len(ids),
            }
            blobs["source-frame.json"] = (
                json.dumps(metadata, sort_keys=True, allow_nan=False) + "\n"
            ).encode()
            hashes = {}
            for filename, content in blobs.items():
                name = f"frames/{frame['acquisition_id']}/{filename}"
                target = self.directory / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content)
                hashes[name] = hashlib.sha256(content).hexdigest()
            frame["file_hashes"] = hashes
            inventory.update(hashes)
        return inventory

    def build_records(self) -> RawEpisodeRecordsV3:
        self._require_open()
        if self._identity is None:
            raise RuntimeError("typed records require bound actual episode source")
        intervals = tuple(
            RawIntervalV3(
                identity=self._identity,
                **{
                    **row,
                    "start": self._paired(row["start"]),
                    "end": self._paired(row["end"]) if row["end"] else None,
                },
            )
            for row in self._intervals
        )
        return RawEpisodeRecordsV3(
            intervals,
            tuple(RawPhysicsStepV3(identity=self._identity, **row) for row in self._physics),
            tuple(RawCommandV3(identity=self._identity, **row) for row in self._commands),
            tuple(TypedActionSpanV3(identity=self._identity, **row) for row in self._actions),
            tuple(FrameAcquisitionV3(identity=self._identity, **row) for row in self._frames),
            tuple(ActionFrameJoinV3(identity=self._identity, **row) for row in self._joins),
        )

    def build_envelope(self, original_file_hashes: Mapping[str, str]) -> RawEpisodeEnvelopeV3:
        self._require_open()
        if (
            self._identity is None
            or self._descriptor is None
            or self._original is None
            or self._reset_result is None
        ):
            raise RuntimeError("complete bound source and actual observed RESET required")
        source = self._raw_v4
        if source is None:
            terminal = _plain(self.backend.current_physics_observation())
        else:
            operation_before = self.backend._operation_sequence
            command_before = len(self.backend._command_records)
            start = self._v4_clock(source)
            observed = self.backend.current_physics_observation()
            end = self._v4_clock(source)
            operation_after = self.backend._operation_sequence
            command_after = len(self.backend._command_records)
            terminal = _plain(observed)
            source.terminal = TerminalReadV4(
                start,
                end,
                operation_before,
                operation_after,
                command_before,
                command_after,
                _digest(terminal),
            )
        return RawEpisodeEnvelopeV3(
            self._identity,
            self._descriptor,
            self._reset_result["physics_state"],
            terminal,
            120,
            self._reset_result["physics_dt_s"],
            len(self.backend.command_records),
            self.allocated_action_span_ids,
            self.allocated_acquisition_ids,
            original_file_hashes,
            self._original.task_deadline_at,
            self._original.verification_deadline_at,
            self._original.contract.valid_until,
            self._reset_result["initial_controller_targets"],
            self._reset_result["actuator_delay_steps"],
        )

    def _write_json(self, name: str, value: Any) -> str:
        content = (
            json.dumps(_plain(value), ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
            + "\n"
        ).encode()
        (self.directory / name).write_bytes(content)
        return hashlib.sha256(content).hexdigest()

    def _publish_raw_v4(
        self,
        hashes: dict[str, str],
        report: dict[str, Any],
        original_view: RawV3ConsistencyView | None,
        ledger: Mapping[str, Any],
    ) -> None:
        source = self._raw_v4
        assert source is not None
        if (
            self._identity is None
            or source.registration is None
            or not self.raw_v4_source_bound
            or self._reset_count != 1
            or self._reset_metadata is None
            or source.terminal is None
            or not self._physics
            or source.gap is not None
        ):
            raise ValueError(source.gap or "v4_originals_unavailable")
        if self._workbench_v4_admission is not None:
            metadata = self._worker_source_metadata
            published = self.directory / "worker-source.json"
            if (
                metadata is None
                or metadata.get("identity") != self._identity.to_payload()
                or published.name not in hashes
                or published.is_symlink()
                or not published.is_file()
                or hashlib.sha256(published.read_bytes()).hexdigest() != hashes[published.name]
            ):
                raise ValueError("v4 writer lacks its bound native worker source")
        if (
            original_view is None
            or not raw_v3_report_matches(report, original_view.to_payload())
            or ledger["observer_failures"]
            or (source.stop_parent is None and original_view.status != "COMPLETE")
        ):
            raise ValueError("v4 writer preserved an original source rejection")

        def command_end(event: BackendOperationBoundary | None) -> CommandEndV4 | None:
            if event is None or event.result is None:
                return None
            physics = _plain(event.result["physics_state"])
            return CommandEndV4(event.operation_id, physics, _digest(physics))

        last = self._physics[-1]
        witness = self.backend.seal_original_source_witness()
        if witness["attempted_faults"] or witness["provenance_violations"]:
            raise ValueError("original_source_mutation_or_lifecycle")
        manifest = RawV4Manifest(
            RAW_V4_SCHEMA,
            "SOURCE_CONSISTENCY_ONLY",
            source.registration,
            self._identity,
            self._reset_metadata,
            witness["lifecycle"],
            witness["attempted_faults"],
            witness["provenance_violations"],
            last["physics_interval_id"],
            _digest(last["post_state_payload"]),
            source.terminal,
            "UNCHANGED" if source.stop_parent is None else "SAFE_STOP_LATCH",
            command_end(source.hold_end),
            command_end(source.emergency_end),
            source.stop_return,
            {
                name: OriginalFileV4(digest, (self.directory / name).stat().st_size)
                for name, digest in hashes.items()
            },
        )
        publish_raw_episode_v4(self.directory, manifest)
        source.sealed_manifest = manifest
        source.sealed_report = _plain(report)

    def flush(self) -> dict[str, Any]:
        self._require_open()
        source = self._raw_v4
        if (
            source is not None
            and source.sealed_manifest is not None
            and source.sealed_report is not None
        ):
            sealed = source.sealed_manifest
            read_sealed_original_files(self.directory, sealed.originals)
            witness = self.backend._original_source_witness
            assert witness is not None
            if (
                self.backend._operation_sequence != sealed.terminal.operation_after
                or witness.attempted_faults != sealed.attempted_faults
                or witness.provenance_violations != sealed.provenance_violations
            ):
                self.raw_v4_publication_error = "post_seal_activity_outside_originals"
            return _plain(source.sealed_report)
        if source is not None and source.claimed:
            raise RuntimeError("v4 original run already claimed without a complete seal")
        self.directory.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(self.directory.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return self._flush_originals(source)
        finally:
            os.close(fd)

    def _flush_originals(self, source: _RawV4Sources | None) -> dict[str, Any]:
        if source is not None:
            source.claimed = True
            claim_raw_episode_v4(self.directory)
        else:
            if raw_episode_v4_claimed(self.directory):
                raise RuntimeError("cannot overwrite originals claimed by a v4 source")
            self.directory.mkdir(parents=True, exist_ok=True)
        ledger = {
            "scope": "SOURCE_CONSISTENCY_ONLY",
            "source_binding": "BOUND" if self._identity else "UNBOUND",
            "allocated_action_span_ids": list(self._allocated_actions),
            "allocated_acquisition_ids": list(self._allocated_frames),
            "allocated_purpose_interval_ids": list(self._purpose_allocations),
            "backend_operation_allocations": len(
                {row["operation_id"] for row in self.backend.operation_ledger}
            ),
            "backend_operation_ledger": _plain(self.backend.operation_ledger),
            "observer_failures": [
                *_plain(self.backend.operation_observer_failures),
                *self._audit_failures,
            ],
            "observer_overhead_ns": self.backend.operation_observer_overhead_ns,
            "actual_observed_reset": self._reset_result is not None,
            "monotonic_implementation": time.get_clock_info("monotonic").implementation,
            "continuous_motion": "NOT_CERTIFIED",
            "utc_mapping": "UNAVAILABLE",
        }
        hashes = {"allocation-ledger.json": self._write_json("allocation-ledger.json", ledger)}
        if self._worker_source_metadata is not None:
            hashes["worker-source.json"] = self._write_json(
                "worker-source.json", self._worker_source_metadata
            )
        status, reasons = "INCOMPLETE", []
        view: RawV3ConsistencyView | None = None
        try:
            pin_worker_source_inventory(
                self.source_root, self.source_hashes, required_paths=self._required_sources
            )
        except (ValueError, TypeError, OSError) as source_error:
            status = "INVALID"
            reasons.append("source_inventory: " + _error(source_error))
        try:
            frame_hashes = self._save_frames()
            hashes.update(frame_hashes)
            if self._identity is not None:
                records = self.build_records()
                hashes["raw-records.json"] = self._write_json(
                    "raw-records.json", records.to_payload()
                )
                envelope = self.build_envelope(frame_hashes)
                hashes["raw-envelope.json"] = self._write_json(
                    "raw-envelope.json", envelope.to_payload()
                )
                view = validate_raw_episode_v3(envelope, records)
                hashes["raw-consistency.json"] = self._write_json(
                    "raw-consistency.json", view.to_payload()
                )
                if status != "INVALID":
                    status = view.status
                reasons.extend(view.reasons)
                if ledger["observer_failures"] and status == "COMPLETE":
                    status, reasons = "INCOMPLETE", ["actual_observer_failure"]
        except BaseException as source_error:
            reasons.append(_error(source_error))
        report = {
            "scope": "SOURCE_CONSISTENCY_ONLY",
            "source_consistency": status,
            "continuous_motion": "NOT_CERTIFIED",
            "utc_mapping": "UNAVAILABLE",
            "reasons": reasons,
            "file_hashes": hashes,
            "allocated_actions": len(self._allocated_actions),
            "allocated_acquisitions": len(self._allocated_frames),
        }
        report_hash = self._write_json("raw-artifacts.json", report)
        if self._raw_v4 is not None:
            try:
                self._publish_raw_v4(
                    {**hashes, "raw-artifacts.json": report_hash}, report, view, ledger
                )
            except BaseException as error:
                self.raw_v4_publication_error = _error(error)
        if self.terminal_transition_enabled:
            try:
                self._publish_terminal_latch({**hashes, "raw-artifacts.json": report_hash})
            except BaseException as error:
                self.terminal_transition_publication_error = _error(error)
        return report


def _sensor_frame(payload: Mapping[str, Any]) -> SensorFrame:
    return SensorFrame(**dict(payload))
