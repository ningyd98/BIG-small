"""Private, one-assignment teacher collector entered only by the actual SQLite worker.

No descriptor, public result or finite diagnostic confers online/native authority.
The operational origin is created before enqueue; legacy UTC lease vetoes remain.
"""

from __future__ import annotations

import atexit
import hashlib
import json
import os
import resource
import shutil
import sys
import threading
import time
from collections.abc import Callable
from contextlib import ExitStack, contextmanager, nullcontext
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any, NoReturn, SupportsIndex
from uuid import uuid4

from cloud_edge_robot_arm.edge.evidence.conditions import (
    ConditionSpec,
    OnlineEvidenceSnapshot,
    evaluate_conditions,
)
from cloud_edge_robot_arm.research.native_action_timing import (
    ActionTiming,
    mark_timing,
    timed,
    timed_call,
    use_action_timing,
)
from cloud_edge_robot_arm.research.native_calibration_collection import (
    REGISTERED_COLLECTION_SCHEMA,
    REGISTERED_OCCLUSION_SCHEMA,
    REGISTERED_STEP_SCHEMAS,
    REGISTERED_TEACHER_SCHEMA,
    REGISTERED_TEACHER_V10_SCHEMA,
    PHYSICS_WINDOW_SCHEMAS,
    TRAINING_MEASUREMENT_SCHEMA,
    REGISTERED_V2_STEP_SCHEMAS,
    ROOT,
    canonical,
    check_sources,
    digest,
    fresh_directory,
    read_protocol,
    save_exclusive,
)
from cloud_edge_robot_arm.research.native_calibration_collection import detached as _plain
from cloud_edge_robot_arm.research.native_checkpoint_diagnostic import (
    CLAIM_FILE,
    DIAGNOSTIC_ASSIGNMENT,
    DIAGNOSTIC_SCOPE,
    WHOLE_ACTION_BEGIN_FILE,
    WHOLE_ACTION_SCOPE,
    _CheckpointDiagnostic,
    _diagnostic_recipe,
    _read_registration,
    _require_egl_source,
)
from cloud_edge_robot_arm.research.native_collection_grounding import (
    bootstrap_collection_tracker,
    build_collection_contract,
    collection_grounding_inputs,
    collection_unknown_row,
    grounded_collection_step,
    validate_registration_handoff,
)
from cloud_edge_robot_arm.research.operational_time_v1 import open_operational_clock
from cloud_edge_robot_arm.vision.raw_recorder_v3 import _error
from cloud_edge_robot_arm.vision.worker_owner import (
    grounded_worker_effect_conditions,
    read_visual_worker_lease,
)

_ISSUER = object()


def _check_protocol_sources(protocol: dict[str, Any]) -> None:
    scope = protocol.get("scope")
    if protocol.get("schema_version") == TRAINING_MEASUREMENT_SCHEMA:
        from scripts.graduation.g1_formal_runtime import check_tree
        from scripts.graduation.perception_io import pinned
        lock = pinned(ROOT / "runtime-build.json", protocol["runtime_build_sha256"])
        if (protocol["source_hashes"] != lock["runtime_files_sha256"]
                or protocol["source_generation"] != digest(protocol["source_hashes"])):
            raise ValueError("training recipe source inventory differs from runtime")
        check_tree(ROOT, lock["runtime_files_sha256"])
    elif scope in {DIAGNOSTIC_SCOPE, WHOLE_ACTION_SCOPE}:
        if canonical(protocol) != canonical(
            _diagnostic_recipe(whole_action=scope == WHOLE_ACTION_SCOPE)
        ):
            raise ValueError("registered diagnostic source or recipe changed")
    elif protocol.get("schema_version") in (
        REGISTERED_TEACHER_SCHEMA, REGISTERED_TEACHER_V10_SCHEMA,
    ):
        from cloud_edge_robot_arm.research.native_calibration_collection import (
            _registered_teacher_protocol,
            _registered_teacher_v10_protocol,
        )

        registered = (
            _registered_teacher_v10_protocol
            if protocol["schema_version"] == REGISTERED_TEACHER_V10_SCHEMA
            else _registered_teacher_protocol
        )
        if canonical(protocol) != canonical(registered()):
            raise ValueError("registered teacher source or recipe changed")
    elif protocol.get("schema_version") == REGISTERED_OCCLUSION_SCHEMA:
        from cloud_edge_robot_arm.research.native_calibration_collection import (
            _registered_collection_protocol_v2,
        )

        if canonical(protocol) != canonical(_registered_collection_protocol_v2()):
            raise ValueError("registered occlusion source or recipe changed")
    elif protocol.get("schema_version") == REGISTERED_COLLECTION_SCHEMA:
        from cloud_edge_robot_arm.research.native_calibration_collection import (
            _registered_collection_protocol,
        )

        if canonical(protocol) != canonical(_registered_collection_protocol()):
            raise ValueError("registered collection source or recipe changed")
    elif "marker_family" not in protocol:
        check_sources(protocol["source_hashes"])
    else:
        check_sources(
            protocol["source_hashes"],
            marker_family_id=protocol["marker_family"],
            protocol_schema=protocol["schema_version"],
        )


if TYPE_CHECKING:
    from cloud_edge_robot_arm.simulation_runtime.sqlite_repository import (
        SQLiteSimulationJobRepository,
        _TeacherCheckpointDatabase,
    )
    from cloud_edge_robot_arm.simulation_runtime.worker import SimulationWorker


@dataclass
class _Live:
    repository: Any
    worker: Any
    output: Path
    protocol_path: Path
    protocol_json: bytes
    assignment_id: str
    pid: int
    thread: int
    application_id: str = field(default_factory=lambda: uuid4().hex)
    prepared: bool = False
    executed: bool = False
    entered: bool = False
    closed: bool = False
    job_id: str | None = None
    job_basis: bytes | None = None
    checkpoint_database: _TeacherCheckpointDatabase | None = None
    guard_limits: tuple[bytes, int, int] | None = None
    diagnostic: _CheckpointDiagnostic | None = None
    action_timing: ActionTiming | None = None
    worker_origin: tuple[Any, ...] | None = None
    fencing: tuple[Any, ...] | None = None
    owner: Any = None
    origin_token: Any = None
    origin: Any = None
    deadline: Any = None
    issued_at: datetime | None = None
    backend: Any = None
    capture: Any = None
    robot: Any = None
    executor: Any = None
    recorder: Any = None
    original: Any = None
    tracker: Any = None
    registered_tracker: Any = None
    grounding_evidence: Any = None
    session: Any = None
    next_index: int = 0
    completed: list[Any] = field(default_factory=list)
    executed_steps: list[Any] = field(default_factory=list)
    checks: list[Any] = field(default_factory=list)
    failures: list[Any] = field(default_factory=list)
    result: dict[str, Any] | None = None
    startup_resources: Any = None
    config_json: bytes | None = None
    pending: tuple[int, str, str] | None = None
    registered_dispatch: dict[str, Any] | None = None
    registered_pre: dict[str, Any] | None = None
    registered_attempted_indices: set[int] = field(default_factory=set)
    registered_execution: dict[str, Any] | None = None
    progress: dict[str, bool] = field(default_factory=dict)
    consumptions: list[Any] = field(default_factory=list)


_REGISTRY: dict[Any, _Live] = {}


def _registered_lease(repository, identity):
    return read_visual_worker_lease(
        repository,
        job_id=identity.job_id,
        run_id=identity.run_id,
        worker_id=identity.worker_id,
        lease_id=identity.lease_id,
    )


def _registered_context_payload(values):
    return {key: _plain(value) for key, value in values.items()}


def registered_preparation_context(payload):
    """严格解码准备上下文，不创建任务、租约或完成记录。"""
    from cloud_edge_robot_arm.contracts import ExecutionCheckpoint, RobotState
    from cloud_edge_robot_arm.repositories.event_autonomy.visual_owner import original_from_payload
    from cloud_edge_robot_arm.vision.observations import RGBDObservation
    from cloud_edge_robot_arm.vision.owner_registration import VisualOriginalPlan, _model_json

    names = {
        "original",
        "source_checkpoint",
        "reference_observation",
        "observation",
        "robot_state",
        "owner_revision",
        "state_generation",
    }
    if type(payload) is not dict or set(payload) != names:
        raise ValueError("exact registered preparation context required")
    original = original_from_payload(payload["original"])
    if type(original) is not VisualOriginalPlan:
        raise TypeError("registered preparation does not implement local runtime authority")
    result = {"original": original}
    for name, model in (
        ("source_checkpoint", ExecutionCheckpoint),
        ("robot_state", RobotState),
        ("reference_observation", RGBDObservation),
        ("observation", RGBDObservation),
    ):
        supplied = payload[name]
        if type(supplied) is not dict:
            raise ValueError("complete typed context source required")
        typed = model.model_validate(supplied)
        if json.loads(_model_json(typed, model)) != supplied:
            raise ValueError("context source coercion or extra fields rejected")
        result[name] = typed
    for name in ("owner_revision", "state_generation"):
        if type(payload[name]) is not int or payload[name] < 0:
            raise ValueError("strict preparation revision required")
        result[name] = payload[name]
    return result


def registered_preparation_admission(
    original, online, inputs, binding, *, step_id, now, reason=None
):
    """保留旧条件判断；姿态可用只决定候选是否齐备，永不授予执行。"""
    from cloud_edge_robot_arm.edge.evidence.conditions import (
        ConditionStatus,
        ConditionVerdict,
        evaluate_registered_pose_available,
    )

    requirement = original.requirements[step_id]
    target_id = original.contract.task_target.object_id
    pose = (
        evaluate_registered_pose_available(inputs, online.observation, target_id=target_id, now=now)
        if inputs is not None
        else ConditionVerdict(
            ConditionStatus.UNKNOWN,
            "registered_object_pose_available",
            online.observation.observation_id,
            reasons=(reason or "registered_geometry_unavailable",),
        )
    )
    return RegisteredPreparationAdmission(
        {
            "schema_version": "registered.grounding.preparation-admission.v1",
            "candidate_ready": binding is not None and pose.status == ConditionStatus.PASS,
            "execution_admitted": False,
            "native_authority": "UNAVAILABLE",
            "unknown_allowance_rows": [],
            "pose_verdict": _plain(pose),
            "preconditions": _plain(
                evaluate_conditions(requirement.preconditions, online, now=now)
            ),
            "postconditions": _plain(
                evaluate_conditions(requirement.postconditions, online, now=now)
            ),
            "condition_scope": "CURRENT_STATE_ONLY_NO_EFFECT_HORIZON",
            "blockers": [
                "protocol_prepare_only_not_released",
                "metric_geometry_uncalibrated",
                "object_surface_visibility_unknown",
                "clock_authority_unavailable",
                "full_horizon_effect_evidence_unavailable",
                "runtime_dispatch_not_integrated",
                *([reason] if reason else []),
            ],
        }
    )


@dataclass(frozen=True, slots=True)
class RegisteredPreparationAdmission:
    """不可变的准备判定，候选齐备与执行准入始终分开。"""

    _payload_json: bytes

    def __init__(self, payload):
        required = {
            "schema_version",
            "candidate_ready",
            "execution_admitted",
            "native_authority",
            "unknown_allowance_rows",
            "pose_verdict",
            "preconditions",
            "postconditions",
            "condition_scope",
            "blockers",
        }
        if (
            type(payload) is not dict
            or set(payload) != required
            or payload["schema_version"] != "registered.grounding.preparation-admission.v1"
            or type(payload["candidate_ready"]) is not bool
            or payload["execution_admitted"] is not False
            or payload["native_authority"] != "UNAVAILABLE"
            or payload["unknown_allowance_rows"] != []
            or payload["condition_scope"] != "CURRENT_STATE_ONLY_NO_EFFECT_HORIZON"
            or "protocol_prepare_only_not_released" not in payload["blockers"]
        ):
            raise ValueError("registered preparation admission cannot authorize execution")
        object.__setattr__(self, "_payload_json", canonical(payload))

    @classmethod
    def from_payload(cls, payload):
        """重建严格准备判定；独立reader仍需重算所有字段。"""
        return cls(payload)

    def to_payload(self):
        """导出独立JSON值，保留所有未知条件和阻断原因。"""
        return json.loads(self._payload_json)

    def digest(self):
        """散列完整非授权判定。"""
        return hashlib.sha256(self._payload_json).hexdigest()


@dataclass(frozen=True, slots=True)
class RegisteredGroundingPreparationApplication:
    """独立的当前帧准备入口，不启动worker或配置动作执行器。"""

    protocol_path: Path
    source_root: Path
    _protocol_json: bytes

    @classmethod
    def from_protocol(cls, protocol: Path, *, source_root: Path):
        """读取固定v6零释放协议并校验完整本地来源。"""
        from cloud_edge_robot_arm.research.native_calibration_collection import (
            REGISTERED_PREPARATION_SCHEMA,
        )
        from cloud_edge_robot_arm.vision.worker_owner import pin_worker_source_inventory

        if cls is not RegisteredGroundingPreparationApplication:
            raise TypeError("exact registered preparation application required")
        registration = read_protocol(protocol)
        if registration["schema_version"] != REGISTERED_PREPARATION_SCHEMA:
            raise ValueError("v6 registered preparation protocol required")
        pin_worker_source_inventory(
            source_root,
            registration["source_hashes"],
            required_paths=frozenset(registration["source_hashes"]),
        )
        return cls(protocol.absolute(), source_root.absolute(), canonical(registration))

    def prepare_step(
        self,
        *,
        repository,
        original,
        source_checkpoint,
        reference_observation,
        observation,
        robot_state,
        owner_revision,
        state_generation,
        output: Path,
    ):
        """准备并保留一个当前待执行步骤；任何输出均不释放实际动作。"""
        started = datetime.now(UTC)
        from cloud_edge_robot_arm.contracts import ExecutionCheckpoint, RobotState
        from cloud_edge_robot_arm.research.native_collection_grounding import (
            bootstrap_registered_collection_tracker_v1,
            registered_collection_grounding_preview_v1,
        )
        from cloud_edge_robot_arm.vision.native_calibration import NativeGeometryRegistration
        from cloud_edge_robot_arm.vision.observations import RGBDObservation
        from cloud_edge_robot_arm.vision.owner_registration import (
            RegisteredGroundingFrameInputs,
            RegisteredGroundingPolicy,
            VisualOriginalPlan,
            _current_grounding_context,
            _registered_preparation_deadline,
            prepare_registered_step_binding,
        )
        from cloud_edge_robot_arm.vision.worker_owner import pin_worker_source_inventory

        if type(self) is not RegisteredGroundingPreparationApplication:
            raise TypeError("exact preparation application required")
        if (
            type(original) is not VisualOriginalPlan
            or type(source_checkpoint) is not ExecutionCheckpoint
            or type(reference_observation) is not RGBDObservation
            or type(observation) is not RGBDObservation
            or type(robot_state) is not RobotState
        ):
            raise TypeError("exact registered preparation context types required")
        protocol = read_protocol(self.protocol_path)
        if canonical(protocol) != self._protocol_json:
            raise ValueError("registered preparation protocol changed")
        context = registered_preparation_context(
            _registered_context_payload(
                {
                    "original": original,
                    "source_checkpoint": source_checkpoint,
                    "reference_observation": reference_observation,
                    "observation": observation,
                    "robot_state": robot_state,
                    "owner_revision": owner_revision,
                    "state_generation": state_generation,
                }
            )
        )
        original = context["original"]
        source_checkpoint, reference_observation, observation, robot_state = (
            context[n]
            for n in ("source_checkpoint", "reference_observation", "observation", "robot_state")
        )
        if dict(original.source_hashes) != protocol["source_hashes"]:
            raise ValueError("original and v6 preparation source generations differ")
        if source_checkpoint.robot_state != robot_state.model_dump(mode="json"):
            raise ValueError("checkpoint/current proprioceptive state mismatch")
        step_id = source_checkpoint.current_step_id
        initial_deadline = _registered_preparation_deadline(
            original,
            original_step_id=step_id,
            observation=observation,
        )
        if not original.registered_at <= observation.captured_at <= started < initial_deadline:
            raise ValueError("registered preparation entry frame future or deadline expired")
        lease_before = _registered_lease(repository, original.identity)
        after_first_join = datetime.now(UTC)
        if (
            not lease_before.observed_at
            <= after_first_join
            < min(initial_deadline, lease_before.expires_at)
        ):
            raise ValueError("registered preparation initial lease/frame deadline expired")
        online = OnlineEvidenceSnapshot(
            observation,
            robot_state,
            {},
            original.contract.plan_version,
            original.contract.command_seq,
            source_checkpoint.checkpoint_hash,
        )
        _current_grounding_context(
            original,
            original_step_id=step_id,
            online=online,
            source_checkpoint=source_checkpoint,
            current_identity=original.identity,
            owner_revision=owner_revision,
            state_generation=state_generation,
            now=started,
        )
        if (
            lease_before.identity(
                episode_id=original.identity.episode_id,
                task_id=original.identity.task_id,
                plan_id=original.identity.plan_id,
                robot_id=original.identity.robot_id,
            )
            != original.identity
        ):
            raise ValueError("current live lease epoch differs from original")
        registration = NativeGeometryRegistration(protocol["geometry"])
        tracker = bootstrap_registered_collection_tracker_v1(
            reference_observation,
            registration,
            source_root=self.source_root,
            source_hashes=protocol["source_hashes"],
        )
        preview = registered_collection_grounding_preview_v1(tracker, observation, robot_state)
        inputs = (
            RegisteredGroundingFrameInputs.from_preview(preview, observation, registration)
            if preview.status == "DERIVED"
            else None
        )
        policy = RegisteredGroundingPolicy.for_original(original, protocol["source_hashes"])
        pin_worker_source_inventory(
            self.source_root,
            protocol["source_hashes"],
            required_paths=frozenset(protocol["source_hashes"]),
        )
        reason, _ = tracker._provider._recheck_current(observation)
        if reason:
            raise ValueError("registered preparation final frame stale/invalid: " + reason)
        lease_after = _registered_lease(repository, original.identity)
        evaluated = datetime.now(UTC)
        if (
            lease_after.identity(
                episode_id=original.identity.episode_id,
                task_id=original.identity.task_id,
                plan_id=original.identity.plan_id,
                robot_id=original.identity.robot_id,
            )
            != original.identity
        ):
            raise ValueError("registered preparation live lease changed")
        expires = _registered_preparation_deadline(
            original,
            original_step_id=step_id,
            observation=observation,
            lease_source=lease_after,
        )
        if not original.registered_at <= observation.captured_at <= evaluated < expires:
            raise ValueError(
                "registered preparation original/frame deadline stale/expired or future"
            )
        binding = (
            prepare_registered_step_binding(
                original,
                original_step_id=step_id,
                online=online,
                source_checkpoint=source_checkpoint,
                current_identity=original.identity,
                owner_revision=owner_revision,
                state_generation=state_generation,
                lease_source=lease_after,
                grounding_inputs=inputs,
                grounding_policy=policy,
                now=evaluated,
            )
            if inputs is not None
            else None
        )
        admission = registered_preparation_admission(
            original,
            online,
            inputs,
            binding,
            step_id=step_id,
            now=evaluated,
            reason=None if binding is not None else preview.reason,
        )
        content = dict(
            protocol_sha256=digest(protocol),
            source_generation=protocol["source_generation"],
            context=_registered_context_payload(context),
            started_at=started.isoformat(),
            evaluated_at=evaluated.isoformat(),
            lease_before=lease_before.to_payload(),
            lease_after=lease_after.to_payload(),
            preview=preview.to_payload(),
            inputs=None if inputs is None else inputs.to_payload(),
            policy=policy.to_payload(),
            binding=None if binding is None else binding.to_payload(),
            admission=admission.to_payload(),
        )
        reason, finished = tracker._provider._recheck_current(observation)
        if (
            reason
            or not (
                observation.captured_at
                <= started
                <= lease_before.observed_at
                <= lease_after.observed_at
                <= evaluated
                <= finished
                < expires
            )
            or (binding is not None and finished >= binding.valid_until)
        ):
            raise ValueError(
                "registered preparation final source/frame/lease deadline stale or expired"
            )
        content["finished_at"] = finished.isoformat()
        envelope = dict(
            schema_version="native.registered.prepared-record.v1",
            content=content,
            content_sha256=digest(content),
        )
        record_sha256 = digest(envelope)
        binding_sha256 = None if binding is None else binding.digest()
        publication_check = datetime.now(UTC)
        if not finished <= publication_check < expires:
            raise ValueError("registered preparation publication deadline expired")
        if binding is not None and publication_check >= binding.valid_until:
            raise ValueError("registered preparation publication binding expired")
        destination = fresh_directory(output)
        save_exclusive(destination / "prepared-step.json", envelope)
        return dict(
            status="PREPARED_CANDIDATE" if binding is not None else "PREPARATION_UNKNOWN",
            record_path=str(destination / "prepared-step.json"),
            record_sha256=record_sha256,
            binding_sha256=binding_sha256,
            execution_admitted=False,
            formal="NOT_ACCEPTED",
        )


def _live(app: Any) -> _Live:
    if type(app) is not NativeCollectionApplication or app not in _REGISTRY:
        raise RuntimeError("exact live collection application required")
    live = _REGISTRY[app]
    if (
        live.closed
        or os.getpid() != live.pid
        or threading.get_ident() != live.thread
        or app.worker is not live.worker
        or app.repository is not live.repository
        or live.worker.repository is not live.repository
        or app.output != live.output
        or live.worker._native_collection_application is not app
        or live.worker.planner_factory is not None
        or live.worker.visual_role_binding is not None
        or getattr(live.worker, "_operational_prefix_application", None) is not None
        or live.worker._native_clock_prefix_application is not None
    ):
        raise RuntimeError("collection lifecycle, thread or exclusive worker identity changed")
    return live


def _job_basis(job: Any) -> bytes:
    return canonical(
        {
            name: getattr(job, name)
            for name in (
                "job_id",
                "run_id",
                "backend",
                "scenario_id",
                "control_mode",
                "seed",
                "draft",
                "timeout_seconds",
                "max_attempts",
                "manifest_id",
                "reproducibility_hash",
                "artifact_root",
                "source_commit",
                "source_tree_hash",
            )
        }
    )


def _remember(live: _Live, phase: str, error: BaseException, *, secondary: bool = False) -> None:
    has_primary = any(row["role"] == "PRIMARY" for row in live.failures)
    live.failures.append(
        dict(
            phase=phase,
            error_type=type(error).__name__,
            error=_error(error),
            role="SECONDARY" if secondary or has_primary else "PRIMARY",
        )
    )


def _tracker_clock_record(
    live: _Live,
    observation: Any,
    protocol: dict[str, Any],
    *,
    purpose: str,
    started_at: datetime,
    evaluated_at: datetime,
    finished_at: datetime,
    consumption_before: dict[str, Any],
    consumption_after: dict[str, Any],
    index: int | None = None,
    step_id: str | None = None,
) -> dict[str, Any]:
    """Retain source readings; none of these timestamps is an inferred replacement."""
    return dict(
        schema_version="native.tracker.clock.v1",
        purpose=purpose,
        index=index,
        step_id=step_id,
        acquisition=live.recorder.acquisition_source(),
        observation_id=observation.observation_id,
        checksum_sha256=observation.checksum_sha256,
        source_generation=protocol["source_generation"],
        started_at=started_at.isoformat(),
        evaluated_at=evaluated_at.isoformat(),
        finished_at=finished_at.isoformat(),
        consumption_before=consumption_before,
        consumption_after=consumption_after,
    )


def _record_bootstrap_tracker(
    live: _Live,
    observation: Any,
    protocol: dict[str, Any],
    *,
    purpose: str,
    name: str,
    consume_capture: Callable[[], dict[str, Any]],
) -> tuple[Any, dict[str, Any]]:
    before = consume_capture()
    started = datetime.now(UTC)
    tracker, evidence = bootstrap_collection_tracker(observation, protocol["geometry"])
    finished = datetime.now(UTC)
    after = consume_capture()
    record = _tracker_clock_record(
        live,
        observation,
        protocol,
        purpose=purpose,
        started_at=started,
        evaluated_at=tracker.last_binding_evaluated_at,
        finished_at=finished,
        consumption_before=before,
        consumption_after=after,
    )
    live.recorder._write_original(name, record)
    return tracker, evidence


def _collect_grounded_step(
    live: _Live,
    index: int,
    observation: Any,
    protocol: dict[str, Any],
    *,
    consume_capture: Callable[[], dict[str, Any]],
) -> Any:
    registered = protocol.get("schema_version") in REGISTERED_STEP_SCHEMAS
    if registered:
        _check_protocol_sources(protocol)
        if dict(live.original.source_hashes) != protocol["source_hashes"]:
            raise ValueError("registered collection original source generation differs")
    before = consume_capture()
    started = datetime.now(UTC)

    def record(data: dict[str, Any]) -> None:
        finished = datetime.now(UTC)
        after = consume_capture()
        if registered:
            _registered_lease(live.repository, live.original.identity)
            reason, _ = live.registered_tracker._provider._recheck_current(observation)
            finished = datetime.now(UTC)
            until = datetime.fromisoformat(data["binding"]["prepared"]["valid_until"])
            if reason or not observation.captured_at <= started <= finished < until:
                raise ValueError("registered collection publication expired or changed")
            data["final_validation_at"] = finished.isoformat()
            if protocol["schema_version"] in REGISTERED_V2_STEP_SCHEMAS:
                after = consume_capture()
                if not datetime.now(UTC) < until:
                    raise ValueError("registered collection publication expired after sampling")
        data["tracker_clock"] = _tracker_clock_record(
            live,
            observation,
            protocol,
            purpose="GROUNDING",
            index=index,
            step_id=data["step_id"],
            started_at=started,
            evaluated_at=datetime.fromisoformat(data["tracker_evaluated_at"]),
            finished_at=finished,
            consumption_before=before,
            consumption_after=after,
        )
        live.recorder.record_grounding(data)

    if registered:
        from cloud_edge_robot_arm.research.native_collection_grounding import (
            registered_collection_step,
        )

        if protocol["schema_version"] in REGISTERED_V2_STEP_SCHEMAS:
            from cloud_edge_robot_arm.research.native_collection_grounding import (
                registered_collection_step_v2,
            )

            producer = registered_collection_step_v2
        else:
            producer = registered_collection_step
        return producer(
            live.original,
            index=index,
            observation=observation,
            state=live.robot.get_state(),
            tracker=live.registered_tracker,
            lease_source=_registered_lease(live.repository, live.original.identity),
            evidence_sink=record,
        )
    return grounded_collection_step(
        live.original,
        index=index,
        observation=observation,
        state=live.robot.get_state(),
        tracker=live.tracker,
        evidence=live.grounding_evidence,
        geometry=protocol["geometry"],
        evidence_sink=record,
    )


def _handoff_registered_capture(
    live: _Live,
    bootstrap: Any,
    lease: Any,
    protocol: dict[str, Any],
    *,
    consume_capture: Callable[[], dict[str, Any]],
) -> Any:
    """One actual post-registration capture, with both original trackers retained."""
    recorder = live.recorder
    before = live.backend.total_physics_steps
    bootstrap_source = recorder.acquisition_source()
    _, _, bootstrap_bracket = recorder.current_capture()
    dispatch = recorder.capture()
    after = live.backend.total_physics_steps
    checked_at = datetime.now(UTC)
    validate_registration_handoff(
        live.original,
        lease.to_payload(),
        bootstrap,
        dispatch,
        step_before=before,
        step_after=after,
        now=checked_at,
    )
    dispatch_source = recorder.acquisition_source()
    _, _, dispatch_bracket = recorder.current_capture()
    if bootstrap_source["acquisition_id"] == dispatch_source["acquisition_id"]:
        raise ValueError("new actual acquisition required after registration")
    tracker, evidence = _record_bootstrap_tracker(
        live,
        dispatch,
        protocol,
        purpose="BOOTSTRAP_E",
        name="tracker-clock/dispatch.json",
        consume_capture=consume_capture,
    )
    dispatch_sha = recorder._write_original("dispatch-bootstrap.json", evidence)

    def source_row(
        observation: Any, source: Any, bracket: Any, name: str, sha: str, clock_name: str
    ) -> dict[str, Any]:
        return dict(
            acquisition=source,
            observation_id=observation.observation_id,
            checksum_sha256=observation.checksum_sha256,
            captured_at=observation.captured_at.isoformat(),
            sim_time_s=observation.sim_time_s,
            bracket=_plain(bracket),
            bootstrap=dict(path=name, sha256=sha),
            tracker_clock=dict(path=clock_name, sha256=recorder.inventory[clock_name]["sha256"]),
        )

    timeline = dict(
        schema_version="native.registration.handoff.v1",
        original_plan_sha256=live.original.digest(),
        registered_at=live.original.registered_at.isoformat(),
        identity=live.original.identity.to_payload(),
        contract_issued_at=live.original.contract.issued_at.isoformat(),
        task_deadline_at=live.original.task_deadline_at.isoformat(),
        verification_deadline_at=live.original.verification_deadline_at.isoformat(),
        origin=_plain(live.origin),
        deadline=_plain(live.deadline),
        lease=lease.to_payload(),
        checked_at=checked_at.isoformat(),
        step_before=before,
        step_after=after,
        source_generation=protocol["source_generation"],
        bootstrap=source_row(
            bootstrap,
            bootstrap_source,
            bootstrap_bracket,
            "bootstrap.json",
            recorder.inventory["bootstrap.json"]["sha256"],
            "tracker-clock/bootstrap.json",
        ),
        dispatch=source_row(
            dispatch,
            dispatch_source,
            dispatch_bracket,
            "dispatch-bootstrap.json",
            dispatch_sha,
            "tracker-clock/dispatch.json",
        ),
        active_tracker_reference_acquisition_id=dispatch_source["acquisition_id"],
        tracker_transition="BOOTSTRAP_TO_DISPATCH_BEFORE_FIRST_ACTION",
    )
    recorder._write_original("registration-timeline.json", timeline)
    live.tracker, live.grounding_evidence = tracker, evidence
    return dispatch


@contextmanager
def _collection_guard(
    live: _Live,
    callback: Any,
    event_limit: int,
    *,
    diagnostic: _CheckpointDiagnostic | None = None,
) -> Any:
    """Attach the recorder to the first guard close, including closes inside the sampler."""

    @contextmanager
    def termination_scope(primary: BaseException | None) -> Any:
        try:
            purpose = live.recorder.purpose("TERMINATION", require_interval=True)
            purpose.__enter__()
        except BaseException as error:
            _remember(live, "termination_entry", error, secondary=primary is not None)
            raise
        cause: tuple[Any, Any, Any] = (None, None, None)
        try:
            yield
        except BaseException:
            cause = sys.exc_info()
            raise
        finally:
            try:
                purpose.__exit__(*cause)
            except BaseException as error:
                _remember(live, "termination_exit", error, secondary=cause[1] is not None)
                raise

    guard = live.backend.enforce_execution_guard(
        callback, event_limit=event_limit, termination_scope=termination_scope
    )
    guard.__enter__()
    live.progress["guard_entered"] = True
    cause: tuple[Any, Any, Any] = (None, None, None)
    try:
        yield
    except BaseException:
        cause = sys.exc_info()
        raise
    finally:
        try:
            guard.__exit__(*cause)
        except BaseException as error:
            _remember(live, "guard_exit", error, secondary=cause[1] is not None)
            if cause[1] is None:
                raise
        finally:
            if live.backend.guard_stop_settled:
                live.progress["guard_exited"] = True
                if diagnostic is not None:
                    diagnostic.guard_exit_monotonic_ns = time.monotonic_ns()
            else:
                live.progress["guard_stop_pending"] = True


def _settle_body_guard(live: _Live, primary: BaseException | None) -> BaseException | None:
    if live.progress.get("guard_entered"):
        try:
            live.backend.finish_guard_stop()
        except BaseException as error:
            _remember(live, "guard_teardown", error, secondary=primary is not None)
            primary = primary or error
        if live.backend.guard_stop_settled:
            live.progress["guard_exited"] = True
            live.progress.pop("guard_stop_pending", None)
        else:
            live.progress["guard_stop_pending"] = True
    return primary


def _close_body_resources(
    live: _Live,
    primary: BaseException | None,
    *,
    diagnostic: _CheckpointDiagnostic | None = None,
    action_timing: ActionTiming | None = None,
) -> BaseException | None:
    primary = _settle_body_guard(live, primary)
    if live.progress.get("guard_stop_pending"):
        return primary
    recorder = live.recorder
    operations: list[tuple[str, Any]] = []
    if live.progress.get("recorder_entered"):

        def freeze() -> None:
            recorder._write_original("active-checks.json", live.checks)
            recorder._write_original("capture-consumptions.json", live.consumptions)
            if diagnostic is not None:
                recorder._write_original(
                    diagnostic.receipt_key.replace("_", "-") + ".json",
                    diagnostic.payload(prefix_complete=len(live.completed) == 1),
                )
            if action_timing is not None:
                recorder._write_original("whole-action-timing.json", action_timing.payload())
            recorder.freeze()

        operations.extend(
            [
                ("freeze", freeze),
                (
                    "recorder_close",
                    lambda: recorder.__exit__(
                        type(primary) if primary else None,
                        primary,
                        primary.__traceback__ if primary else None,
                    ),
                ),
            ]
        )
    if live.progress.get("capture_entered"):
        operations.append(("capture_close", lambda: live.capture.__exit__(None, None, None)))
    if live.progress.get("backend_initialization_attempted"):
        operations.append(("backend_shutdown", live.backend.shutdown))
    for phase, operation in operations:
        if live.progress.get(phase + "_completed"):
            continue
        live.progress[phase + "_attempted"] = True
        try:
            operation()
            live.progress[phase + "_completed"] = True
        except BaseException as error:
            _remember(live, phase, error, secondary=primary is not None)
            primary = primary or error
    return primary


@dataclass(frozen=True, slots=True)
class CollectionAdmissionDecision:
    phase: str
    step_id: str
    allowed: bool
    retained_unknown_conditions: tuple[str, ...]
    whitelist_rows: tuple[str, ...]
    reasons: tuple[str, ...]
    original_inputs_sha256: str
    schema_version: str = "teacher.collection.admission.v1"
    execution_admitted: bool = False
    native_qualification: str = "UNKNOWN"


class NativeCollectionApplication:
    __slots__ = ("repository", "worker", "output")
    repository: SQLiteSimulationJobRepository
    worker: SimulationWorker
    output: Path

    def __init__(self, *, _token: object | None = None) -> None:
        if _token is not _ISSUER:
            raise TypeError("use the exclusive collection startup factory")

    def __copy__(self) -> NoReturn:
        raise RuntimeError("live collection capability cannot be copied")

    def __deepcopy__(self, memo: dict[int, object]) -> NoReturn:
        raise RuntimeError("live collection capability cannot be copied")

    def __reduce_ex__(self, protocol: SupportsIndex) -> NoReturn:
        raise RuntimeError("live collection capability cannot be serialized")

    @classmethod
    def from_startup(
        cls, protocol: Path, *, assignment_id: str, output: Path
    ) -> NativeCollectionApplication:
        if cls is not NativeCollectionApplication:
            raise TypeError("exact collection factory required")
        registration = read_protocol(protocol)
        if registration.get("execution_release") == "PREPARE_ONLY_NOT_RELEASED":
            raise ValueError("prepare-only marker family has no execution release")
        if assignment_id != registration["settings"]["released_assignment"]:
            raise ValueError("only the first preregistered assignment is released")
        if "registered_training_execution_request" in registration["settings"]:
            from scripts.graduation.g1_training_execution_contract import preflight_before_claim
            preflight_before_claim(registration, output)
        claim = protocol / "claims" / (assignment_id + ".json")
        if claim.exists():
            raise RuntimeError("assignment already claimed; no retry or restart")
        from . import training_execution_release
        if registration.get("schema_version") == training_execution_release.SCHEMA:
            training_execution_release.consume(registration, output)
        return cls._create(protocol, assignment_id, output, registration)

    @classmethod
    def from_checkpoint_diagnostic(cls, protocol: Path) -> NativeCollectionApplication:
        if cls is not NativeCollectionApplication:
            raise TypeError("exact collection factory required")
        registration = _read_registration(protocol)
        claim = protocol / CLAIM_FILE
        if claim.exists() or claim.is_symlink():
            raise RuntimeError("diagnostic assignment already claimed; no retry or restart")
        _require_egl_source()
        return cls._create(
            protocol,
            DIAGNOSTIC_ASSIGNMENT,
            Path(registration["output"]),
            registration["recipe"],
            diagnostic=_CheckpointDiagnostic(registration_sha256=digest(registration)),
        )

    @classmethod
    def from_whole_action_diagnostic(cls, protocol: Path) -> NativeCollectionApplication:
        if cls is not NativeCollectionApplication:
            raise TypeError("exact collection factory required")
        registration = _read_registration(protocol, whole_action=True)
        path = Path(registration["registration_directory"])
        claim = path / CLAIM_FILE
        begin = path.parent / WHOLE_ACTION_BEGIN_FILE
        if any(p.exists() or p.is_symlink() for p in (claim, begin, path / "run")):
            raise RuntimeError("whole-action diagnostic already began; no retry or restart")
        _require_egl_source()
        registration_sha256 = digest(registration)
        save_exclusive(
            begin,
            dict(
                assignment_id=registration["assignment_id"],
                scope=WHOLE_ACTION_SCOPE,
                registration_sha256=registration_sha256,
                pid=os.getpid(),
                began_at=datetime.now(UTC).isoformat(),
            ),
        )
        return cls._create(
            path,
            registration["assignment_id"],
            Path(registration["output"]),
            registration["recipe"],
            diagnostic=_CheckpointDiagnostic(
                registration_sha256=registration_sha256, whole_action=True
            ),
        )

    @classmethod
    def _create(
        cls,
        protocol: Path,
        assignment_id: str,
        output: Path,
        recipe: dict[str, Any],
        *,
        diagnostic: _CheckpointDiagnostic | None = None,
    ) -> NativeCollectionApplication:
        destination = fresh_directory(output)
        from cloud_edge_robot_arm.simulation_runtime.sqlite_repository import (
            SQLiteSimulationJobRepository,
        )
        from cloud_edge_robot_arm.simulation_runtime.worker import SimulationWorker

        app = cls(_token=_ISSUER)
        app.output = destination
        app.repository = SQLiteSimulationJobRepository(destination / "runtime.db")
        app.worker = SimulationWorker(
            worker_id="native-collection-" + uuid4().hex,
            backend="MUJOCO",
            repository=app.repository,
            artifact_root=destination,
        )
        app.worker._native_collection_application = app
        protocol_json = canonical(recipe)
        settings = recipe.get("settings")
        rss_bytes = settings.get("rss_bytes") if type(settings) is dict else None
        physical_budget = recipe.get("physical_budget")
        guard_limits = (
            (protocol_json, rss_bytes, physical_budget)
            if type(rss_bytes) is int and type(physical_budget) is int else None
        )
        _REGISTRY[app] = _Live(
            app.repository,
            app.worker,
            destination,
            protocol.absolute(),
            protocol_json,
            assignment_id,
            os.getpid(),
            threading.get_ident(),
            checkpoint_database=app.repository._teacher_checkpoint_database(),
            guard_limits=guard_limits,
            diagnostic=diagnostic,
            action_timing=(
                ActionTiming() if diagnostic is not None and diagnostic.whole_action else None
            ),
        )
        return app

    @property
    def protocol(self) -> dict[str, Any]:
        value: object = json.loads(_live(self).protocol_json)
        if not isinstance(value, dict) or any(not isinstance(key, str) for key in value):
            raise ValueError("registered protocol must be a string-keyed JSON object")
        return value

    @property
    def policy(self) -> dict[str, Any]:
        value: object = self.protocol["settings"]
        if not isinstance(value, dict) or any(not isinstance(key, str) for key in value):
            raise ValueError("registered settings must be a string-keyed JSON object")
        return value

    def prepare_once(self) -> Any:
        from cloud_edge_robot_arm.simulation_runtime.models import RuntimeJobStatus

        live = _live(self)
        if live.prepared:
            raise RuntimeError("collection assignment may be prepared once")
        live.prepared = True
        claim = dict(
            assignment_id=live.assignment_id,
            output=str(live.output),
            application_id=live.application_id,
        )
        diagnostic = live.diagnostic
        if diagnostic is None:
            protocol = read_protocol(live.protocol_path)
            claim_path = live.protocol_path / "claims" / (live.assignment_id + ".json")
            claim["protocol_sha256"] = digest(protocol)
        else:
            registration = _read_registration(
                live.protocol_path, whole_action=diagnostic.whole_action
            )
            if digest(registration) != diagnostic.registration_sha256:
                raise ValueError("diagnostic preregistration changed")
            protocol = registration["recipe"]
            claim_path = live.protocol_path / CLAIM_FILE
            claim.update(
                scope=diagnostic.scope,
                registration_sha256=diagnostic.registration_sha256,
                seed=registration["seed"],
            )
        if canonical(protocol) != live.protocol_json:
            raise ValueError("original preregistration changed")
        training_job = None
        if "registered_training_execution_request" in protocol["settings"]:
            from scripts.graduation.g1_training_execution_contract import preflight_before_claim
            training_job = preflight_before_claim(protocol, live.output)
        save_exclusive(claim_path, claim)
        live.owner = open_operational_clock()
        live.origin_token = live.owner.begin_event("COLLECTION_TASK_ORIGIN")
        live.owner.mark_event(live.origin_token)
        live.origin = live.owner.end_event(live.origin_token)
        live.deadline = live.owner.start_deadline(
            task_key=live.assignment_id,
            origin=live.origin,
            budget_ns=self.policy["task_timeout_s"] * 10**9,
        )
        live.issued_at = datetime.now(UTC)
        assignment = next(
            row for row in protocol["assignments"] if (row["id"] if training_job else row["assignment_id"]) == live.assignment_id
        )
        draft = dict(
            input_mode="RGBD",
            execution_scope="VISION_CLOSED_LOOP",
            backend="MUJOCO",
            scenarios=[training_job.scenario_id if training_job else "S01_NORMAL_STATIC"],
            control_modes=["PCSC"],
            seeds=[assignment["seed"]],
            user_instruction=("Measure the first near-target eight-step training window." if training_job
                              else protocol["role"]["instruction"]),
        )
        job = live.repository.create_job(
            run_id=training_job.run_id if training_job else "native-collection-" + uuid4().hex,
            batch_id="",
            backend="MUJOCO",
            scenario_id=training_job.scenario_id if training_job else "S01_NORMAL_STATIC",
            control_mode="PCSC",
            seed=assignment["seed"],
            manifest_id=training_job.manifest_id if training_job else (protocol["schema_version"] if diagnostic is None else diagnostic.schema),
            reproducibility_hash=training_job.reproducibility_hash if training_job else digest(assignment),
            draft=draft,
            timeout_seconds=self.policy["task_timeout_s"],
            max_attempts=1,
            artifact_root="worker-attempt",
            source_commit="CURRENT_REGISTERED_SOURCE_BYTES",
            source_tree_hash=protocol["source_generation"],
            provenance=dict(
                scope=("DEVELOPMENT_TRAINING_MEASUREMENT" if training_job else "TEACHER_COLLECTION")
                if diagnostic is None else diagnostic.scope,
                protocol_sha256=digest(protocol),
            ),
        )
        live.job_id, live.job_basis = job.job_id, _job_basis(job)
        save_exclusive(
            live.output / "startup.json",
            dict(
                assignment=assignment,
                protocol_sha256=digest(protocol),
                application_id=live.application_id,
                job_basis=json.loads(live.job_basis),
                origin=_plain(live.origin),
                deadline=_plain(live.deadline),
                issued_at=live.issued_at.isoformat(),
                role=protocol["role"],
                legacy_lease_clock="UTC_LEGACY_VETO",
                native_qualification="UNKNOWN",
                **(
                    dict(
                        scope=diagnostic.scope,
                        registration_sha256=diagnostic.registration_sha256,
                        qualification_credit=0,
                    )
                    if diagnostic is not None else {}
                ),
            ),
        )
        queued = live.repository.update_status_cas(
            job.job_id,
            expected=RuntimeJobStatus.CREATED,
            next_status=RuntimeJobStatus.QUEUED,
            reason_code="native_collection_startup",
            worker_id="",
            lease_id="",
        )
        if queued is None:
            raise RuntimeError("sole assignment enqueue failed")
        return live.repository.get_job(job.job_id)

    def execute_once(self) -> dict[str, Any]:
        live = _live(self)
        if live.executed:
            raise RuntimeError("collection application cannot execute twice")
        live.executed = True
        primary: BaseException | None = None
        worker_snapshot: dict[str, Any] = {}
        closure = dict(attempted=False, completed=False)
        try:
            with (
                use_action_timing(live.action_timing)
                if live.action_timing is not None
                else nullcontext()
            ):
                if not live.prepared:
                    self.prepare_once()
                with live.repository._teacher_checkpoint_lifecycle(live.checkpoint_database):
                    if not live.worker.poll_once():
                        raise RuntimeError("sole worker did not acquire the assignment")
        except BaseException as error:
            _remember(live, "prepare_or_worker_poll", error)
            primary = error
        finally:
            if live.job_id is not None and live.job_basis is not None:
                run_id = json.loads(live.job_basis)["run_id"]
                queries = {
                    "job": lambda: live.repository.get_job(live.job_id),
                    "attempts": lambda: [
                        r
                        for r in live.repository.list_attempts(run_id)
                        if r.job_id == live.job_id and r.attempt == 1
                    ],
                    "events": lambda: [
                        r for r in live.repository.list_events(run_id) if r.job_id == live.job_id
                    ],
                }
                for name, query in queries.items():
                    try:
                        worker_snapshot[name] = _plain(query())
                    except BaseException as error:
                        _remember(live, "repository_" + name, error, secondary=primary is not None)
                        primary = primary or error
                job = worker_snapshot.get("job", {})
                if job.get("status") != "SUCCEEDED":
                    terminal_error = RuntimeError(
                        "worker terminal outcome: "
                        + json.dumps(worker_snapshot, ensure_ascii=False)
                    )
                    _remember(
                        live, "worker_terminal", terminal_error, secondary=primary is not None
                    )
                    primary = primary or terminal_error
            if live.result is None:
                missing_body_error = RuntimeError(
                    "worker returned without a collection body receipt"
                )
                _remember(live, "missing_body", missing_body_error, secondary=primary is not None)
                primary = primary or missing_body_error
            try:
                if live.progress.get("guard_stop_pending"):
                    primary = _close_body_resources(
                        live, primary, diagnostic=live.diagnostic, action_timing=live.action_timing
                    )
                if live.owner is not None and not live.progress.get("guard_stop_pending"):
                    closure["attempted"] = True
                    live.owner.close()
                    closure["completed"] = True
            except BaseException as error:
                _remember(live, "owner_close", error, secondary=primary is not None)
                primary = primary or error
            finally:
                live.closed = not live.progress.get("guard_stop_pending", False)
        body = dict(live.result or {})
        links: dict[str, Any] = {}
        for name in ("collection-body-result.json", "originals/inventory.json"):
            try:
                path = live.output / name
                if path.is_file():
                    links[name] = hashlib.sha256(path.read_bytes()).hexdigest()
            except BaseException as error:
                _remember(live, "final_links", error, secondary=primary is not None)
                primary = primary or error
        live.result = dict(
            body,
            assignment_id=live.assignment_id,
            worker_snapshot=worker_snapshot,
            owner_closure=closure,
            progress=dict(live.progress),
            lifecycle_links=links,
            failures=list(live.failures),
            source_generation=json.loads(live.protocol_json)["source_generation"],
            status="COLLECTION_PARTIAL"
            if primary or live.failures
            else body.get("status", "COLLECTION_PARTIAL"),
            teacher_collection_admitted=not (primary or live.failures)
            and body.get("teacher_collection_admitted", False),
            online_effect_status="UNKNOWN",
            native_qualification="UNKNOWN",
            execution_admitted=False,
            joint_bound_m=None,
            qualified_group_score=None,
            final_lifecycle_receipt=True,
            **(
                {"cleanup_status": "PENDING_OWNER_GUARD_STOP"}
                if live.progress.get("guard_stop_pending") else {}
            ),
            **(
                live.diagnostic.result_fields(prefix_complete=len(live.completed) == 1)
                if live.diagnostic is not None else {}
            ),
        )
        try:
            save_exclusive(live.output / "collection-result.json", live.result)
        except BaseException as error:
            _remember(live, "final_save", error, secondary=primary is not None)
            live.result.update(
                status="COLLECTION_PARTIAL",
                teacher_collection_admitted=False,
                failures=list(live.failures),
                final_receipt_persisted=False,
            )
            primary = primary or error
        if live.progress.get("guard_stop_pending"):
            if primary is None:
                primary = RuntimeError("collection guard cleanup is still pending")
            BaseException.__setattr__(
                primary, "finish_pending_cleanup", self.finish_pending_cleanup
            )
            BaseException.add_note(
                primary, "Collection cleanup is pending. Call this exception's "
                "finish_pending_cleanup() on the original owner thread to complete it."
            )
            if threading.current_thread() is threading.main_thread():
                atexit.register(self._finish_cleanup_at_exit)
        if primary is not None:
            raise primary
        return dict(live.result)

    def _finish_cleanup_at_exit(self) -> None:
        try:
            self.finish_pending_cleanup()
        except BaseException as error:
            print(f"Collection cleanup at process exit: {type(error).__name__}: {error}",
                  file=sys.stderr)

    def finish_pending_cleanup(self) -> dict[str, Any]:
        """Finish a deferred brake on its actual owner, then release the collection resources."""
        live = _live(self)
        if not live.executed or not live.progress.get("guard_stop_pending"):
            raise RuntimeError("collection has no deferred guard cleanup")
        error = _settle_body_guard(live, None)
        if live.progress.get("guard_stop_pending"):
            assert error is not None
            raise error
        steps = render_accounting = None
        try:
            steps = live.backend.total_physics_steps
            render_accounting = live.recorder.render_accounting
        except BaseException as counter_error:
            _remember(live, "counter_snapshot", counter_error, secondary=error is not None)
            error = error or counter_error
        error = _close_body_resources(
            live, error, diagnostic=live.diagnostic, action_timing=live.action_timing
        )
        closure = dict(attempted=True, completed=False)
        try:
            live.owner.close()
            closure["completed"] = True
        except BaseException as close_error:
            _remember(live, "owner_close", close_error, secondary=error is not None)
            error = error or close_error
        finally:
            live.closed = True
            atexit.unregister(self._finish_cleanup_at_exit)
        result = dict(
            progress=dict(live.progress), owner_closure=closure, physics_steps=steps,
            render_accounting=render_accounting, failures=list(live.failures),
        )
        save_exclusive(live.output / "collection-cleanup-result.json", result)
        if error is not None:
            raise error
        return result

    @timed_call("owner_check")
    def check_active(self) -> dict[str, Any]:
        live = _live(self)
        if live.worker_origin is None or live.job_id is None:
            raise RuntimeError("actual running worker origin required")
        mode = live.worker._frozen_operational_time_mode
        read_scope = (
            live.repository._teacher_checkpoint_read(live.checkpoint_database)
            if mode == "UTC_LEGACY_VETO"
            else nullcontext()
        )
        if live.diagnostic is not None:
            read_scope = live.diagnostic.measure_sqlite(read_scope, live.repository, mode)
        with timed("sqlite"), read_scope:
            job = live.repository.get_job(live.job_id)
            if (
                _job_basis(job) != live.job_basis
                or live.worker._active_task_origin != live.worker_origin
                or live.worker.active_job_id != live.job_id
                or job.max_attempts != 1
            ):
                raise RuntimeError("original assignment/worker origin changed")
            live.worker._raise_if_cancelled_or_timed_out(job.job_id, job, live.worker_origin[1])
            lease = read_visual_worker_lease(
                live.repository,
                job_id=job.job_id,
                run_id=job.run_id,
                worker_id=live.worker.worker_id,
                lease_id=job.lease_id,
            )
        fencing = (
            job.job_id,
            job.run_id,
            lease.worker_id,
            lease.lease_id,
            lease.attempt,
            lease.acquired_at,
        )
        if lease.attempt != 1 or live.fencing is not None and live.fencing != fencing:
            raise RuntimeError("original lease/attempt changed")
        live.fencing = fencing
        current = live.owner.read_current(after=live.origin_token)
        if not live.owner.before_deadline(live.deadline, current):
            raise RuntimeError("original operational deadline expired")
        limits = live.guard_limits
        original_limits = (
            limits if limits is not None and limits[0] is live.protocol_json else None
        )
        if resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024 > (
            original_limits[1] if original_limits is not None else self.policy["rss_bytes"]
        ):
            raise RuntimeError("registered process RSS budget exhausted")
        if live.backend is not None and live.config_json is not None:
            if canonical(live.backend._config.model_dump(mode="json")) != live.config_json:
                raise RuntimeError("backend configuration changed")
            if live.backend.total_physics_steps > (
                original_limits[2]
                if original_limits is not None
                else self.protocol["physical_budget"]
            ):
                raise RuntimeError("registered physical budget exhausted")
        snapshot = dict(
            lease=lease.to_payload(),
            task_origin=_plain(live.worker_origin),
            current=_plain(current),
            original_deadline_ns=live.deadline.deadline_ns,
        )
        return snapshot

    @timed_call("guard")
    def _guard(self, checkpoint: Any) -> None:
        live = _live(self)
        snapshot = self.check_active()
        state = live.robot.get_state()
        if not state.connected or state.estop_engaged or state.collision_detected:
            raise RuntimeError("current robot hard safety stop")
        # Boundary receipts are originals, not cached permission booleans.
        row = dict(
            checkpoint=_plain(checkpoint),
            step=live.backend.total_physics_steps,
            current=snapshot["current"],
            lease_id=snapshot["lease"]["lease_id"],
        )
        if (
            live.diagnostic is not None
            and live.diagnostic.first_action_started_monotonic_ns is not None
        ):
            now = time.monotonic_ns()
            live.diagnostic.authorize(checkpoint, now)
            row["diagnostic_authorized_monotonic_ns"] = now
            row["guard_sequence"] = len(live.backend._execution_guard_events)
        live.checks.append(row)

    def _consume_capture(self) -> dict[str, Any]:
        live = _live(self)
        state = self.check_active()
        aid, token, bracket = live.recorder.current_capture()
        current = live.owner.read_current(after=token)
        if not live.owner.within_age(
            bracket, current, max_age_ns=self.policy["ordinary_max_age_ns"]
        ):
            raise RuntimeError("original acquisition TTL exceeded")
        frame = live.recorder.last_captured_frame.observation
        if round(frame.sim_time_s * 240) != live.backend.total_physics_steps:
            raise RuntimeError("capture and dispatch physics step differ")
        original = dict(
            acquisition_id=aid,
            capture=_plain(bracket),
            consumed=_plain(current),
            step=live.backend.total_physics_steps,
            live_owner=state,
        )
        live.consumptions.append(original)
        return original

    def recorder_source(self, recorder: Any) -> dict[str, Any]:
        live = _live(self)
        source = self.check_active()
        if (
            recorder is not live.recorder
            or recorder.backend is not live.backend
            or recorder.executor is not live.executor
            or recorder.capture_session is not live.capture
            or recorder.owner is not live.owner
            or recorder._reset_count != 1
            or live.original is None
        ):
            raise RuntimeError("same actual source and original plan required")
        job = live.repository.get_job(live.job_id)
        attempts = [
            row
            for row in live.repository.list_attempts(job.run_id)
            if row.job_id == job.job_id and row.ended_at is None
        ]
        if len(attempts) != 1:
            raise RuntimeError("unique current original attempt required")
        assignment_basis = dict(
            registered_assignment=self.protocol["assignments"][0],
            simulation_job_assignment={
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
            },
        )
        attempt_basis = dict(
            attempt=_plain(attempts[0]),
            lease_id=source["lease"]["lease_id"],
            lease_acquired_at=source["lease"]["acquired_at"],
        )
        return dict(
            assignment_basis=assignment_basis,
            attempt_basis=attempt_basis,
            control_source=(
                "PIXELS_PROPRIO_REGISTERED_MODEL"
                if self.protocol["schema_version"]
                in REGISTERED_STEP_SCHEMAS
                else "PIXELS_PROPRIO_REGISTERED_CONSTANTS"
            ),
            truth="OFFLINE_LABELS_ONLY",
            session_id=live.application_id,
            assignment_id=live.assignment_id,
            protocol_sha256=digest(self.protocol),
            source_generation=self.protocol["source_generation"],
            asset_sha256=self.policy["marked_asset_sha256"],
            original=live.original,
            scope="TEACHER_COLLECTION" if live.diagnostic is None else live.diagnostic.scope,
            source=source,
            origin=_plain(live.origin),
            deadline=_plain(live.deadline),
            geometry=self.protocol["geometry"],
            native_qualification="UNKNOWN",
        )

    def _nominal_release(self, observation: Any, state: Any) -> bool:
        live = _live(self)
        if (
            not live.completed
            or live.completed[-1].skill != "PLACE"
            or not live.completed[-1].complete
        ):
            return False
        target, _ = live.tracker._geometry(observation, live.tracker.target_color, target=True)
        region, _ = live.tracker._geometry(
            observation, live.tracker.destination_color, target=False, occlusion_geometry=target
        )
        if target is None or region is None:
            return False
        inside = all(
            target["min"][i] >= region["inner_min"][i]
            and target["max"][i] <= region["inner_max"][i]
            for i in (0, 1)
        )
        initial = live.tracker.initial
        height = abs(
            target["center"][2]
            - initial["center"][2]
            - region["center"][2]
            + live.tracker.support_z
        )
        from math import dist

        destination = live.executed_steps[-1].parameters["target_pose"]
        tcp = dist(
            (state.tcp_pose.x, state.tcp_pose.y, state.tcp_pose.z), [destination[k] for k in "xyz"]
        )
        return bool(inside and height <= 0.012 and tcp <= 0.02)

    def _evaluate_collection_admission(
        self,
        *,
        phase: str,
        step: Any,
        conditions: Any,
        observation: Any,
        shield: Any,
        receipt: Any = None,
        binding: Any = None,
        shield_source: Any = None,
    ) -> CollectionAdmissionDecision:
        if self.protocol["schema_version"] in REGISTERED_V2_STEP_SCHEMAS:
            return self._evaluate_registered_admission_v2(
                phase=phase,
                step=step,
                conditions=conditions,
                observation=observation,
                shield=shield,
                receipt=receipt,
                binding=binding,
                shield_source=shield_source,
            )
        from cloud_edge_robot_arm.vision.native_calibration import NativeGeometryRegistration
        from cloud_edge_robot_arm.vision.owner_registration import (
            RegisteredCollectionStepBinding,
            StepGroundingBinding,
        )
        from cloud_edge_robot_arm.vision.pose_markers import detect_pose_marker
        from cloud_edge_robot_arm.vision.tracking import _CONDITIONS, OpenCVTargetTracker

        live = _live(self)
        registered = self.protocol["schema_version"] == REGISTERED_COLLECTION_SCHEMA
        expected_type = RegisteredCollectionStepBinding if registered else StepGroundingBinding
        if type(binding) is not expected_type:
            raise TypeError(
                "registered" if registered else "exact legacy collection binding required"
            )
        consumed = self._consume_capture()
        registered_preview = registered_inputs = registered_verdict = None
        registered_evaluated_at = None
        if registered:
            from cloud_edge_robot_arm.edge.evidence.conditions import (
                evaluate_registered_pose_available,
            )
            from cloud_edge_robot_arm.research.native_collection_grounding import (
                registered_collection_grounding_preview_v1,
            )
            from cloud_edge_robot_arm.vision.owner_registration import (
                RegisteredCollectionStepBinding,
                RegisteredGroundingFrameInputs,
            )

            if type(binding) is not RegisteredCollectionStepBinding:
                raise TypeError("v7 requires its distinct collection source binding")
            registered_preview = registered_collection_grounding_preview_v1(
                live.registered_tracker, observation, live.robot.get_state()
            )
            if registered_preview.status == "DERIVED":
                registered_inputs = RegisteredGroundingFrameInputs.from_preview(
                    registered_preview,
                    observation,
                    NativeGeometryRegistration(self.protocol["geometry"]),
                )
            registered_evaluated_at = datetime.now(UTC)
            registered_verdict = evaluate_registered_pose_available(
                registered_inputs,
                observation,
                target_id=live.original.contract.task_target.object_id,
                now=registered_evaluated_at,
            )
        tracker_started = datetime.now(UTC)
        state = live.robot.get_state()
        if type(live.tracker) is not OpenCVTargetTracker:
            raise RuntimeError("exact original pixel tracker required")
        facts = live.tracker.facts(observation, state)
        tracker_evaluated = live.tracker.last_binding_evaluated_at
        snapshot = OnlineEvidenceSnapshot(observation, state, facts, 1, 1, live.original.digest())
        evaluated_at = datetime.now(UTC)
        verdicts = evaluate_conditions(conditions, snapshot, now=evaluated_at)
        supplemental = evaluate_conditions(
            [
                ConditionSpec("target_visible", "object"),
                ConditionSpec("gripper_holding", "object"),
                ConditionSpec("gripper_released", "object"),
                ConditionSpec("robot_in_safe_pose", "object", {"minimum_safe_height": 0.0}),
            ],
            snapshot,
            now=evaluated_at,
        )
        status = {v.condition_name: v.status.value for v in [*verdicts, *supplemental]}
        reasons: list[str] = []
        if registered_verdict is not None and registered_verdict.status.value != "PASS":
            reasons.append("registered_model_pose_unavailable")
        # Current, complete marker/colour geometry comes from the same RGB-D frame.
        marker = detect_pose_marker(
            observation, NativeGeometryRegistration(self.protocol["geometry"]).pose_marker
        )
        if marker.status != "OBSERVED":
            reasons.append("registered_marker_unavailable")
        try:
            collection_grounding_inputs(
                observation,
                state,
                self.protocol["geometry"],
                tracker=live.tracker,
                evidence=live.grounding_evidence,
                source_hashes=live.original.source_hashes,
            )
        except ValueError as error:
            reasons.append(_error(error))
        if (
            status["target_visible"] != "PASS"
            or not state.connected
            or state.estop_engaged
            or state.collision_detected
            or not shield.allowed
            or shield.limited_parameters
            and shield.limited_parameters != step.parameters
        ):
            reasons.append("common_geometry_proprioception_or_shield_gate")
        if phase == "TERMINAL" and (
            status["gripper_released"] != "PASS" or status["robot_in_safe_pose"] != "PASS"
        ):
            reasons.append("terminal_proprioception_unconfirmed")
        full = bool(receipt is not None and receipt.complete and not receipt.reasons)
        nominal = (
            self._nominal_release(observation, state)
            if phase == "PRE" and step.skill.value == "RELEASE"
            else False
        )
        rows: list[str] = []
        unknowns: list[str] = []
        for verdict in verdicts:
            if verdict.status.value == "PASS":
                continue
            unknowns.append(verdict.condition_name)
            row = collection_unknown_row(
                phase=phase,
                skill=step.skill.value,
                condition=verdict.condition_name,
                verdict=_plain(verdict),
                facts=facts,
                holding=status["gripper_holding"] == "PASS",
                tcp_reached=status.get("tcp_at_resolved_target") == "PASS",
                full_horizon=full,
                nominal_release=nominal,
                released=status["gripper_released"] == "PASS",
                tracker_has_no_held="object_held" not in _CONDITIONS,
                depth_bound_missing=live.tracker.depth_error_bound_m is None,
            )
            if row is None:
                reasons.append("condition_not_admitted:" + verdict.condition_name)
            else:
                rows.append(row)
        tracker_finished = datetime.now(UTC)
        consumed_after = self._consume_capture()
        if registered:
            final_lease = _registered_lease(live.repository, live.original.identity)
            reason, _ = live.registered_tracker._provider._recheck_current(observation)
            tracker_finished = datetime.now(UTC)
            # POST consumes a new frame; the original PRE binding is historical.
            # Each current frame still obeys the original condition TTL/deadline.
            from cloud_edge_robot_arm.vision.owner_registration import (
                _registered_preparation_deadline,
            )

            deadline = _registered_preparation_deadline(
                live.original, original_step_id=step.step_id, observation=observation
            )
            if reason or not observation.captured_at <= tracker_finished < min(
                deadline, final_lease.expires_at
            ):
                reasons.append("registered_admission_final_frame_expired")
        tracker_clock = _tracker_clock_record(
            live,
            observation,
            self.protocol,
            purpose="ADMISSION_" + phase,
            index=next(
                i for i, s in enumerate(live.original.contract.steps) if s.step_id == step.step_id
            ),
            step_id=step.step_id,
            started_at=tracker_started,
            evaluated_at=tracker_evaluated,
            finished_at=tracker_finished,
            consumption_before=consumed,
            consumption_after=consumed_after,
        )
        original_inputs = dict(
            phase=phase,
            skill=step.skill.value,
            step=step.model_dump(mode="json"),
            conditions=_plain(conditions),
            verdicts=_plain(verdicts),
            supplemental=_plain(supplemental),
            facts=facts,
            robot_state=state.model_dump(mode="json"),
            shield=_plain(shield),
            shield_source=shield_source,
            capture=consumed,
            tracker_clock=tracker_clock,
            source_generation=self.protocol["source_generation"],
            original_plan_sha256=live.original.digest(),
            nominal_collection_position_check=nominal,
            complete_horizon=full,
            receipt=_plain(receipt) if receipt is not None else None,
            grounding=binding.to_payload() if binding is not None else None,
            marker=_plain(marker),
            evaluation_at=evaluated_at.isoformat(),
        )
        if registered:
            original_inputs.update(
                registered_preview=registered_preview.to_payload(),
                registered_inputs=registered_inputs.to_payload()
                if registered_inputs is not None
                else None,
                registered_pose_verdict=_plain(registered_verdict),
                registered_pose_evaluated_at=registered_evaluated_at.isoformat(),
            )
        decision = CollectionAdmissionDecision(
            phase,
            step.step_id,
            not reasons,
            tuple(unknowns),
            tuple(rows),
            tuple(reasons),
            digest(_plain(original_inputs)),
            schema_version=(
                "teacher.registered.collection.admission.v1"
                if registered
                else "teacher.collection.admission.v1"
            ),
        )
        live.recorder.decisions.append(
            dict(
                inputs=_plain(original_inputs),
                decision=asdict(decision),
                decision_kind="CONTINUE_EXPERIMENT" if decision.allowed else "STOP",
                semantic_effect_status="UNKNOWN" if unknowns else "PASS",
            )
        )
        if not decision.allowed:
            raise RuntimeError("collection admission stopped: " + ";".join(reasons))
        if phase == "PRE":
            live.pending = (live.next_index, digest(step.model_dump(mode="json")), binding.digest())
        return decision

    def _evaluate_registered_admission_v2(
        self,
        *,
        phase,
        step,
        conditions,
        observation,
        shield,
        receipt=None,
        binding=None,
        shield_source=None,
    ):
        """私有 v8 准入核验原件、当帧模型、真实反馈及实验例外。"""
        from dataclasses import replace

        from cloud_edge_robot_arm.edge.evidence.conditions import evaluate_registered_conditions_v2
        from cloud_edge_robot_arm.research.native_collection_grounding import (
            collection_unknown_row_v2,
            registered_collection_grounding_preview_v2,
            registered_expected_conditions_v2,
        )
        from cloud_edge_robot_arm.research.native_full_horizon_recorder import _v2_utc
        from cloud_edge_robot_arm.vision.native_calibration import NativeGeometryRegistration
        from cloud_edge_robot_arm.vision.owner_registration import (
            RegisteredCollectionStepBindingV2,
            RegisteredGroundingFrameInputsV2,
            _registered_preparation_deadline,
        )

        live = _live(self)
        live.pending = None
        live.registered_pre = None
        if phase not in {"PRE", "POST", "TERMINAL"}:
            raise ValueError("registered admission phase invalid")
        if type(binding) is not RegisteredCollectionStepBindingV2:
            raise TypeError("exact v8 collection source binding required")
        expected = registered_expected_conditions_v2(live.original, binding, phase)
        if _plain(conditions) != _plain(expected) or binding.grounded_step != step:
            raise RuntimeError("complete original phase requirements required")
        if phase == "PRE" and (
            live.next_index in live.registered_attempted_indices
            or live.next_index != len(live.completed)
            or step.step_id != live.original.contract.steps[live.next_index].step_id
        ):
            raise RuntimeError("ordered original PRE required")
        before = self._consume_capture()
        started = datetime.now(UTC)
        capture_identity = live.recorder.current_capture()
        if (
            observation is not live.recorder.last_captured_frame.observation
            or observation.episode_id != live.original.identity.episode_id
        ):
            raise RuntimeError("registered admission requires owned current observation")
        state = live.robot.get_state()
        feedback_source = live.recorder.captured_feedback()
        if feedback_source["robot_state"] != state.model_dump(mode="json"):
            raise RuntimeError("registered feedback differs from current acquisition")
        full = self._registered_current_receipt_v2(
            phase=phase,
            step=step,
            binding=binding,
            receipt=receipt,
        )
        preview = registered_collection_grounding_preview_v2(
            live.registered_tracker, observation, state
        )
        inputs = (
            RegisteredGroundingFrameInputsV2.from_preview(
                preview, observation, NativeGeometryRegistration(self.protocol["geometry"])
            )
            if preview.status == "DERIVED"
            else None
        )
        proof = inputs.to_payload()["region_evidence"] if inputs is not None else None
        facts = live.tracker.facts(observation, state)
        tracker_evaluated = live.tracker.last_binding_evaluated_at
        snapshot = OnlineEvidenceSnapshot(observation, state, facts, 1, 1, live.original.digest())
        evaluated = datetime.now(UTC)
        verdicts = evaluate_registered_conditions_v2(
            expected, snapshot, grounding_inputs=inputs, now=evaluated
        )
        supplemental = evaluate_conditions(
            [
                ConditionSpec("gripper_holding", "object"),
                ConditionSpec("gripper_released", "object"),
                ConditionSpec("robot_in_safe_pose", "object", {"minimum_safe_height": 0.0}),
            ],
            snapshot,
            now=evaluated,
        )
        status = {v.condition_name: v.status.value for v in [*verdicts, *supplemental]}
        reasons = []
        nominal = (
            self._nominal_registered_release_v2(inputs, state)
            if phase == "PRE" and step.skill.value == "RELEASE"
            else False
        )
        if (
            proof is None
            or proof.get("status") not in {"FULL_NOMINAL", "PARTIAL_REGISTERED_NOMINAL"}
            or proof.get("nominal_policy") != self.protocol["region_policy"]
        ):
            reasons.append("current_nominal_registered_region_unavailable")
        if (
            not state.connected
            or state.estop_engaged
            or state.collision_detected
            or not shield.allowed
            or shield.limited_parameters
            and shield.limited_parameters != step.parameters
        ):
            reasons.append("common_proprioception_or_shield_gate")
        from cloud_edge_robot_arm.research.training_measurement_contract import MeasurementReturn
        if phase != "PRE" and not full and type(receipt) is not MeasurementReturn:
            reasons.append("complete_ordered_horizon_required")
        if phase == "TERMINAL" and (
            status["gripper_released"] != "PASS" or status["robot_in_safe_pose"] != "PASS"
        ):
            reasons.append("terminal_proprioception_unconfirmed")
        rows, unknowns = [], []
        for index, (condition, verdict) in enumerate(zip(expected, verdicts, strict=True)):
            if verdict.status.value == "PASS":
                continue
            legacy = facts.get(condition.name, {})
            colour_identity_unknown = (
                tuple(verdict.reasons) == ("target_identity_uncertain",)
                and legacy.get("source") == "rgbd_estimate"
                and legacy.get("observation_id") == observation.observation_id
                and legacy.get("observation_sha256") == observation.checksum_sha256
                and legacy.get("target_id") == live.original.contract.task_target.object_id
                and legacy.get("identity_confirmed") is False
                and tuple(legacy.get("reasons", ()))
                in {
                    ("target_missing",),
                    ("target_extent_missing",),
                    ("target_extent_changed_or_partially_occluded",),
                }
            )
            if (
                verdict.status.value == "UNKNOWN"
                and nominal
                and phase == "PRE"
                and step.skill.value == "RELEASE"
                and condition.name == "object_inside_target_region"
                and condition.tolerances.get("requirement_origin") == "DEFAULT_PRECONDITION"
                and status["gripper_holding"] == "PASS"
                and (
                    tuple(verdict.reasons)
                    in {("visual_fact_not_boolean",), ("visual_fact_missing_or_untrusted_source",)}
                    or colour_identity_unknown
                )
            ):
                verdict = replace(verdict, reasons=("registered_nominal_inside_only",))
                verdicts[index] = verdict
            unknowns.append(verdict.condition_name)
            row = collection_unknown_row_v2(
                original=live.original,
                phase=phase,
                step=step,
                condition=condition,
                verdict=_plain(verdict),
                proof=proof,
                feedback=state,
                receipt=receipt,
                nominal_release=nominal,
                facts=facts,
                holding=status["gripper_holding"] == "PASS",
                tcp_reached=status.get("tcp_at_resolved_target") == "PASS",
                full_horizon=full,
                released=status["gripper_released"] == "PASS",
                tracker_has_no_held=True,
                depth_bound_missing=live.tracker.depth_error_bound_m is None,
            )
            if row is None:
                reasons.append("condition_not_admitted:" + verdict.condition_name)
            else:
                rows.append(row)
        lease = _registered_lease(live.repository, live.original.identity)
        _check_protocol_sources(self.protocol)
        reason, _ = live.registered_tracker._provider._recheck_current(observation)
        if live.robot.get_state().model_dump(mode="json") != state.model_dump(mode="json"):
            reasons.append("feedback_changed_during_admission")
        finished = datetime.now(UTC)
        after = self._consume_capture()
        if (
            live.recorder.current_capture() != capture_identity
            or observation is not live.recorder.last_captured_frame.observation
            or live.recorder.captured_feedback() != feedback_source
            or live.robot.get_state().model_dump(mode="json") != state.model_dump(mode="json")
        ):
            reasons.append("registered_admission_acquisition_changed")
        until = min(
            lease.expires_at,
            _registered_preparation_deadline(
                live.original, original_step_id=step.step_id, observation=observation
            ),
        )
        preview_track = _v2_utc(preview.to_payload()["track"]["evaluated_at"])
        preview_finish = _v2_utc(preview.to_payload()["evaluated_at"])
        if (
            reason
            or not observation.captured_at
            <= _v2_utc(feedback_source["observed_at"])
            <= started
            <= preview_track
            <= preview_finish
            <= tracker_evaluated
            <= evaluated
            <= finished
            < until
            or not datetime.now(UTC) < until
        ):
            reasons.append("registered_admission_final_frame_expired")
        clock = _tracker_clock_record(
            live,
            observation,
            self.protocol,
            purpose="ADMISSION_" + phase,
            index=next(
                i for i, s in enumerate(live.original.contract.steps) if s.step_id == step.step_id
            ),
            step_id=step.step_id,
            started_at=started,
            evaluated_at=tracker_evaluated,
            finished_at=finished,
            consumption_before=before,
            consumption_after=after,
        )
        recorded = dict(
            phase=phase,
            skill=step.skill.value,
            step=step.model_dump(mode="json"),
            conditions=_plain(expected),
            verdicts=_plain(verdicts),
            supplemental=_plain(supplemental),
            facts=facts,
            robot_state=state.model_dump(mode="json"),
            shield=_plain(shield),
            shield_source=shield_source,
            capture=before,
            tracker_clock=clock,
            source_generation=self.protocol["source_generation"],
            original_plan_sha256=live.original.digest(),
            nominal_collection_position_check=nominal,
            complete_horizon=full,
            receipt=_plain(receipt),
            grounding=binding.to_payload(),
            feedback_source=feedback_source,
            evaluation_at=evaluated.isoformat(),
            registered_preview=preview.to_payload(),
            registered_inputs=inputs.to_payload() if inputs is not None else None,
        )
        decision = CollectionAdmissionDecision(
            phase,
            step.step_id,
            not reasons,
            tuple(unknowns),
            tuple(rows),
            tuple(reasons),
            digest(recorded),
            schema_version="teacher.registered.collection.admission.v2",
        )
        live.recorder.decisions.append(
            dict(
                inputs=recorded,
                decision=asdict(decision),
                decision_kind="CONTINUE_EXPERIMENT" if decision.allowed else "STOP",
                semantic_effect_status="UNKNOWN" if unknowns else "PASS",
            )
        )
        if reasons:
            raise RuntimeError("collection admission stopped: " + ";".join(reasons))
        if phase == "PRE":
            live.pending = (live.next_index, digest(step.model_dump(mode="json")), binding.digest())
            live.registered_pre = dict(
                proof=proof,
                feedback=state.model_dump(mode="json"),
                capture=live.recorder.current_capture(),
                original_sha256=live.original.digest(),
                step_id=step.step_id,
                lease_identity=lease.identity(
                    episode_id=live.original.identity.episode_id,
                    task_id=live.original.identity.task_id,
                    plan_id=live.original.identity.plan_id,
                    robot_id=live.original.identity.robot_id,
                ).to_payload(),
            )
        return decision

    def _nominal_registered_release_v2(self, inputs, state):
        """注册方块名义包含及高度/TCP比较；不输出物理净空 PASS。"""
        from math import dist

        import numpy as np

        live = _live(self)
        if (
            inputs is None
            or not live.completed
            or live.completed[-1].skill != "PLACE"
            or not live.completed[-1].complete
            or not live.executed_steps
            or live.executed_steps[-1].skill.value != "PLACE"
        ):
            return False
        p = inputs.to_payload()
        region = live.registered_tracker._region_tracker.destination
        boxes = live.registered_tracker._primitives.to_payload()["boxes"]
        cube = next(b for b in boxes if b["name"] == "object_geom")
        half = np.asarray(cube["half_extent_m"])
        center = np.asarray(p["object_center_world_m"])
        r = np.asarray(p["rotation_object_to_world"]).reshape(3, 3)
        vertices = np.asarray(list(__import__("itertools").product((-1, 1), repeat=3))) * half
        vertices = (vertices + np.asarray(cube["center_object_m"])) @ r.T + center
        inside = all(
            vertices[:, i].min() >= region["inner_min"][i]
            and vertices[:, i].max() <= region["inner_max"][i]
            for i in (0, 1)
        )
        height = abs(center[2] - p["destination_world_m"][2] - half[2])
        pose = live.executed_steps[-1].parameters["target_pose"]
        tcp = dist((state.tcp_pose.x, state.tcp_pose.y, state.tcp_pose.z), [pose[k] for k in "xyz"])
        return bool(inside and height <= 0.012 and tcp <= 0.020)

    def _registered_current_receipt_v2(self, *, phase, step, binding, receipt):
        from cloud_edge_robot_arm.research.native_full_horizon_recorder import _v2_receipt
        from cloud_edge_robot_arm.simulation.mujoco.native_horizon import (
            FullHorizonExecutionReceipt,
        )

        live = _live(self)
        if phase == "PRE":
            if receipt is not None:
                raise ValueError("registered PRE must not carry a receipt")
            return False
        owned = live.registered_execution
        from cloud_edge_robot_arm.research.training_measurement_contract import MeasurementReturn
        measured = type(receipt) is MeasurementReturn
        if (type(receipt) is not FullHorizonExecutionReceipt and not measured) or owned is None:
            raise RuntimeError("registered current execution receipt required")
        value = _plain(receipt)
        if measured:
            if (phase != "POST" or receipt.skill != "MOVE_ABOVE"
                    or getattr(live.robot, "_training_approach_context", None) is None
                    or live.robot._training_approach_context[1].measurement_sha256 != receipt.measurement_sha256
                    or receipt.measurement_sha256 != (live.original.contract.metadata or {}).get("measurement_sha256")
                    or receipt.controller_return_step != receipt.terminal_step
                    or not 0 <= receipt.terminal_step - receipt.dispatch_step <= 960):
                raise RuntimeError("invalid measurement return source or interval")
        else:
            _v2_receipt(
                value,
                self.protocol["actions"][owned["index"]],
                task_id=live.original.contract.task_id,
                step=step,
            )
        if (
            owned["receipt"] is not receipt
            or canonical(value) != owned["receipt_json"]
            or owned["original_sha256"] != live.original.digest()
            or owned["step_sha256"] != digest(step.model_dump(mode="json"))
            or owned["binding_sha256"] != binding.digest()
            or receipt.step_id != step.step_id
            or receipt.skill != step.skill.value
            or receipt.original_plan_sha256 != live.original.digest()
            or receipt.executed_step_sha256 != owned["step_sha256"]
            or receipt.dispatch_step != owned["dispatch_step"]
            or owned["terminal_capture"] != live.recorder.current_capture()
            or receipt.terminal_acquisition_id != live.recorder.current_capture()[0]
            or receipt.terminal_step != live.backend.total_physics_steps
            or receipt.terminal_step != live.recorder.captured_feedback()["physics_step"]
            or (not measured and sum(canonical(_plain(r)) == canonical(value) for r in live.recorder.horizons) != 1)
        ):
            raise RuntimeError("registered receipt differs from owned execution")
        if phase == "POST" and owned["index"] != live.next_index:
            raise RuntimeError("registered receipt is not current ordered POST")
        if phase == "TERMINAL" and (
            owned["index"] != len(live.original.contract.steps) - 1
            or live.next_index != len(live.original.contract.steps)
            or not live.completed
            or live.completed[-1] is not receipt
        ):
            raise RuntimeError("registered TERMINAL requires final accepted POST receipt")
        return not measured

    def _complete_collection_step(self, *, index, step, receipt, optical_post=None):
        """成功 POST 后推进唯一顺序；线上与软件边界测试使用同一实现。"""
        live = _live(self)
        last = live.recorder.decisions[-1] if live.recorder.decisions else None
        owned = live.registered_execution
        if (
            index != live.next_index
            or index != len(live.completed)
            or not receipt.complete
            or receipt.reasons
            or receipt.step_id != step.step_id
            or receipt.original_plan_sha256 != live.original.digest()
            or receipt.executed_step_sha256 != digest(step.model_dump(mode="json"))
            or last is None
            or last["inputs"]["phase"] != "POST"
            or last["decision"]["step_id"] != step.step_id
            or not last["decision"]["allowed"]
            or owned is None
            or owned["receipt"] is not receipt
            or canonical(last["inputs"]["receipt"]) != owned["receipt_json"]
            or last["decision"]["original_inputs_sha256"] != digest(last["inputs"])
            or last["decision"]["phase"] != "POST"
            or last["decision"]["schema_version"] != "teacher.registered.collection.admission.v2"
            or last["decision"]["execution_admitted"] is not False
            or last["decision"]["native_qualification"] != "UNKNOWN"
            or last["decision_kind"] != "CONTINUE_EXPERIMENT"
            or owned["terminal_capture"] != live.recorder.current_capture()
        ):
            raise RuntimeError("current successful ordered POST required")
        if optical_post is not None:
            from scripts.graduation.g1_training_clearance_factory import finish_move_above
            episode, contract, binding = optical_post
            if index != 0 or episode is not getattr(live.recorder, "_optical_episode", None):
                raise RuntimeError("foreign optical POST owner")
            finish_move_above(episode, live, contract, step, binding, receipt)
        live.completed.append(receipt)
        live.executed_steps.append(step)
        live.next_index += 1

    def _validate_registered_dispatch(
        self, recorder: Any, *, contract: Any, step: Any, attempt: int, binding: Any
    ) -> None:
        """在全部慢处理后自读时钟，单次核验同一 PRE、原帧、来源和真实租约。"""
        from cloud_edge_robot_arm.vision.owner_registration import (
            RegisteredCollectionStepBinding,
            RegisteredCollectionStepBindingV2,
            _registered_preparation_deadline,
        )
        from cloud_edge_robot_arm.vision.worker_owner import registered_collection_effect_conditions

        live = _live(self)
        context, live.registered_dispatch = live.registered_dispatch, None
        protocol = self.protocol
        v2 = protocol["schema_version"] in REGISTERED_V2_STEP_SCHEMAS
        expected_type = RegisteredCollectionStepBindingV2 if v2 else RegisteredCollectionStepBinding
        if (
            context is None
            or protocol["schema_version"]
            not in REGISTERED_STEP_SCHEMAS
            or live.protocol_json != context["protocol_json"]
            or type(binding) is not expected_type
            or binding is not context["binding"]
            or type(attempt) is not int
            or attempt != 1
            or context["session"] is not live.session
            or context["index"] != live.next_index
            or context["index"] != len(live.completed)
            or live.original is not context["original"]
            or recorder is not live.recorder
            or recorder._original != live.original
            or recorder.backend is not live.backend
            or recorder.executor is not live.executor
            or recorder.capture_session is not live.capture
            or recorder.owner is not live.owner
            or live.executor._robot is not live.robot
            or live.robot._backend is not live.backend
        ):
            raise RuntimeError("single current registered dispatch context required")
        payload = binding.prepared.to_payload()
        created = datetime.fromisoformat(payload["created_at"])
        bound_until = datetime.fromisoformat(payload["valid_until"])
        expected_contract = live.original.contract.model_copy(
            update={
                "steps": [
                    step if s.step_id == step.step_id else s for s in live.original.contract.steps
                ]
            },
            deep=True,
        )
        if (
            binding.digest() != context["binding_hash"]
            or digest(step.model_dump(mode="json")) != context["step_hash"]
            or contract.model_dump(mode="json") != expected_contract.model_dump(mode="json")
            or digest(contract.model_dump(mode="json")) != context["contract_hash"]
            or payload["original_plan_hash"] != live.original.digest()
            or payload["current_identity"] != live.original.identity.to_payload()
            or payload["grounded_step"] != step.model_dump(mode="json")
            or step.step_id != live.original.contract.steps[live.next_index].step_id
            or payload["owner_revision"] != live.next_index + 1
            or payload["state_generation"] != live.next_index + 1
            or payload["plan_version"] != contract.plan_version
            or payload["command_seq"] != contract.command_seq
            or dict(live.original.source_hashes) != protocol["source_hashes"]
            or any(
                protocol["source_hashes"].get(name) != value
                for name, value in payload["grounding_source_hashes"].items()
            )
        ):
            raise RuntimeError("registered dispatch original/step/source identity changed")
        if v2:
            from cloud_edge_robot_arm.vision.worker_owner import (
                registered_collection_effect_conditions_v2,
            )

            registered_collection_effect_conditions_v2(live.original, binding)
        else:
            registered_collection_effect_conditions(live.original, binding)
        observation = recorder.last_captured_frame.observation
        capture = recorder.current_capture()
        if (
            capture != context["capture"]
            or observation.observation_id != payload["observation_id"]
            or observation.checksum_sha256 != payload["observation_checksum_sha256"]
            or observation.calibration_version != payload["calibration_version"]
            or observation.episode_id != live.original.identity.episode_id
            or round(observation.sim_time_s * 240) != live.backend.total_physics_steps
        ):
            raise RuntimeError("registered dispatch PRE acquisition changed")
        # Genuine cancellation/origin/fencing and lease reads precede final source hashing.
        self.check_active()
        lease = _registered_lease(live.repository, live.original.identity)
        if (
            lease.identity(
                episode_id=live.original.identity.episode_id,
                task_id=live.original.identity.task_id,
                plan_id=live.original.identity.plan_id,
                robot_id=live.original.identity.robot_id,
            )
            != live.original.identity
        ):
            raise RuntimeError("registered dispatch lease epoch changed")
        _check_protocol_sources(protocol)
        reason, _ = live.registered_tracker._provider._recheck_current(observation)
        origin_current = live.owner.read_current(after=live.origin_token)
        capture_current = live.owner.read_current(after=capture[1])
        if (
            reason
            or not live.owner.before_deadline(live.deadline, origin_current)
            or not live.owner.within_age(
                capture[2], capture_current, max_age_ns=protocol["settings"]["ordinary_max_age_ns"]
            )
            or recorder.current_capture() != capture
            or recorder.last_captured_frame.observation is not observation
            or round(observation.sim_time_s * 240) != live.backend.total_physics_steps
        ):
            raise RuntimeError("registered dispatch source/capture/operational deadline changed")
        if v2:
            from cloud_edge_robot_arm.research.native_collection_grounding import (
                registered_collection_grounding_preview_v2,
            )

            pre = context.get("registered_pre")
            state = live.robot.get_state()
            if (
                pre is None
                or state.model_dump(mode="json") != pre["feedback"]
                or capture != pre["capture"]
                or pre["original_sha256"] != live.original.digest()
                or pre["step_id"] != step.step_id
                or pre["lease_identity"] != live.original.identity.to_payload()
            ):
                raise RuntimeError("registered dispatch PRE feedback or owner changed")
            fresh_preview = registered_collection_grounding_preview_v2(
                live.registered_tracker, observation, state
            )
            if (
                fresh_preview.status != "DERIVED"
                or fresh_preview.region_evidence != pre["proof"]
                or live.robot.get_state().model_dump(mode="json") != pre["feedback"]
            ):
                raise RuntimeError("registered dispatch current proof or feedback changed")
            lease = _registered_lease(live.repository, live.original.identity)
            _check_protocol_sources(protocol)
            if live.robot.get_state().model_dump(mode="json") != pre["feedback"]:
                raise RuntimeError("registered dispatch feedback changed after slow checks")
            self.check_active()
            lease = _registered_lease(live.repository, live.original.identity)
            if live.robot.get_state().model_dump(mode="json") != pre["feedback"]:
                raise RuntimeError("registered dispatch feedback changed after owner refresh")
        until = min(
            bound_until,
            lease.expires_at,
            _registered_preparation_deadline(
                live.original, original_step_id=step.step_id, observation=observation
            ),
        )
        earliest = max(
            live.original.registered_at, observation.captured_at, created, lease.observed_at
        )
        if v2:
            origin_current = live.owner.read_current(after=live.origin_token)
            capture_current = live.owner.read_current(after=capture[1])
            if (
                not live.owner.before_deadline(live.deadline, origin_current)
                or not live.owner.within_age(
                    capture[2],
                    capture_current,
                    max_age_ns=protocol["settings"]["ordinary_max_age_ns"],
                )
                or _plain(capture_current)["upper_ns"] - _plain(capture[2])["lower_ns"] >= 5 * 10**9
                or recorder.current_capture() != capture
                or recorder.last_captured_frame.observation is not observation
                or round(observation.sim_time_s * 240) != live.backend.total_physics_steps
            ):
                raise RuntimeError("registered dispatch final operational frame/deadline expired")
        # Nothing that reparses, reads a source/lease or calls user code follows this clock.
        now = datetime.now(UTC)
        if not earliest <= now < until:
            raise RuntimeError("registered dispatch final frame/lease deadline expired")

    def _execute_horizon(
        self, session: Any, *, index: int, contract: Any, step: Any, binding: Any
    ) -> Any:
        from cloud_edge_robot_arm.simulation.mujoco.native_horizon import _run_registered_horizon
        from cloud_edge_robot_arm.vision.native_completion_horizon import (
            completion_horizon_rational_v1,
            completion_horizon_rational_v2,
        )

        live = _live(self)
        if session is not live.session or index != live.next_index or index != len(live.completed):
            raise RuntimeError("private ordered horizon capability required")
        from cloud_edge_robot_arm.vision.owner_registration import (
            RegisteredCollectionStepBinding,
            RegisteredCollectionStepBindingV2,
            StepGroundingBinding,
        )

        expected_type = (
            RegisteredCollectionStepBindingV2
            if self.protocol["schema_version"] in REGISTERED_V2_STEP_SCHEMAS
            else RegisteredCollectionStepBinding
            if self.protocol["schema_version"] == REGISTERED_COLLECTION_SCHEMA
            else StepGroundingBinding
        )
        if type(binding) is not expected_type:
            raise TypeError("exact protocol collection binding required before dispatch")
        v2 = self.protocol["schema_version"] in REGISTERED_V2_STEP_SCHEMAS
        pre_context = None
        if v2:
            live.registered_execution = None
        if not v2:
            self._consume_capture()
        expected = (index, digest(step.model_dump(mode="json")), binding.digest())
        if live.pending != expected:
            raise RuntimeError("one unconsumed actual pre-admission required")
        live.pending = None
        if self.protocol["schema_version"] in REGISTERED_V2_STEP_SCHEMAS:
            if index in live.registered_attempted_indices:
                raise RuntimeError("registered step attempt already consumed")
            live.registered_attempted_indices.add(index)
            pre_context, live.registered_pre = live.registered_pre, None
            self._consume_capture()
        if self.protocol["schema_version"] in REGISTERED_STEP_SCHEMAS:
            from cloud_edge_robot_arm.vision.owner_registration import (
                RegisteredCollectionStepBinding,
                RegisteredCollectionStepBindingV2,
            )

            _check_protocol_sources(self.protocol)
            _registered_lease(live.repository, live.original.identity)
            if type(binding) is not expected_type:
                raise TypeError("registered collection dispatch requires exact new binding")
            payload = binding.prepared.to_payload()
            if (
                payload["original_plan_hash"] != live.original.digest()
                or payload["current_identity"] != live.original.identity.to_payload()
                or not datetime.fromisoformat(payload["created_at"])
                <= datetime.now(UTC)
                < binding.valid_until
            ):
                raise RuntimeError("registered collection dispatch original/lease/frame expired")
        protocol = self.protocol
        row = protocol["actions"][index]
        if step.skill.value != row["skill"] or binding.grounded_step != step:
            raise RuntimeError("fixed original step/payload mismatch")
        horizon_builder = (
            completion_horizon_rational_v2
            if protocol["schema_version"] in PHYSICS_WINDOW_SCHEMAS
            else completion_horizon_rational_v1
        )
        if expected_type in {RegisteredCollectionStepBinding, RegisteredCollectionStepBindingV2}:
            live.registered_dispatch = dict(
                session=session,
                index=index,
                original=live.original,
                binding=binding,
                binding_hash=binding.digest(),
                step_hash=digest(step.model_dump(mode="json")),
                contract_hash=digest(contract.model_dump(mode="json")),
                capture=live.recorder.current_capture(),
                protocol_json=live.protocol_json,
                registered_pre=pre_context if v2 else live.registered_pre,
            )
        live.registered_pre = None
        if v2:
            live.registered_execution = dict(
                index=index,
                original_sha256=live.original.digest(),
                step_sha256=digest(step.model_dump(mode="json")),
                binding_sha256=binding.digest(),
                dispatch_step=live.backend.total_physics_steps,
                pre_capture=live.recorder.current_capture(),
            )
        try:
            measurement = getattr(live.robot, "_training_approach_context", None)
            if protocol["schema_version"] == TRAINING_MEASUREMENT_SCHEMA and measurement is None:
                raise RuntimeError("training schema requires the original measurement owner")
            if measurement is not None:
                from cloud_edge_robot_arm.research.training_measurement_contract import execute_measurement_step
                receipt = execute_measurement_step(live=live, contract=contract, step=step,
                                                   binding=binding, check_active=self.check_active)
            else:
                receipt = _run_registered_horizon(
                    backend=live.backend,
                    robot=live.robot,
                    executor=live.executor,
                    recorder=live.recorder,
                    contract=contract,
                    step=step,
                    grounding=binding,
                    horizon=horizon_builder(row["skill"], **row["recipe"]),
                    check_active=self.check_active,
                )
        finally:
            live.registered_dispatch = None
        if not receipt.complete:
            raise RuntimeError("controller or registered horizon incomplete")
        if v2:
            live.registered_execution.update(
                receipt=receipt,
                receipt_json=canonical(_plain(receipt)),
                terminal_capture=live.recorder.current_capture(),
            )
            try:
                self._registered_current_receipt_v2(
                    phase="POST",
                    step=step,
                    binding=binding,
                    receipt=receipt,
                )
            except BaseException:
                live.registered_execution = None
                raise
        return receipt

    @staticmethod
    def select_startup_resources(job, recipe, *, application_id, output):
        from cloud_edge_robot_arm.research.native_collection_resources import select_native_resources
        return select_native_resources(job, recipe, application_id=application_id, output=output)

    def run_from_worker(
        self, worker: Any, job: Any, *, start_monotonic: float
    ) -> tuple[Any, list[Any], list[Any]]:
        from cloud_edge_robot_arm.edge.runtime.skill_executor import SkillExecutor
        from cloud_edge_robot_arm.edge.runtime.skill_registry import SkillRegistry
        from cloud_edge_robot_arm.research.native_full_horizon_recorder import (
            _ISSUER as recorder_issuer,
        )
        from cloud_edge_robot_arm.research.native_full_horizon_recorder import (
            NativeFullHorizonRecorder,
        )
        from cloud_edge_robot_arm.simulation.mujoco.native_horizon import _issue_collection_session
        from cloud_edge_robot_arm.simulation.mujoco.skill_robot import MuJoCoSkillRobot
        from cloud_edge_robot_arm.vision.capture import MuJoCoCaptureSession
        from cloud_edge_robot_arm.vision.execution import research_safety_shield
        from cloud_edge_robot_arm.vision.top_grasp import matches_calibrated_gripper

        live = _live(self)
        if (
            live.entered
            or worker is not live.worker
            or job.job_id != live.job_id
            or worker._active_task_origin is None
            or worker._active_task_origin[:2] != (job.job_id, start_monotonic)
        ):
            raise RuntimeError("sole actual worker entry required")
        live.entered = True
        diagnostic = live.diagnostic
        live.worker_origin = worker._active_task_origin
        primary: BaseException | None = None
        recorder = None
        phase = "preflight"
        physics_steps = None
        render_passes = None
        render_accounting: dict[str, Any] | None = None
        try:
            self.check_active()
            _check_protocol_sources(self.protocol)
            if shutil.disk_usage(live.output).free < self.policy["free_disk_min_bytes"]:
                raise RuntimeError("registered 32GiB free disk prerequisite unavailable")
            live.progress["preflight_completed"] = True
            phase = "resource_construction"
            resources = self.select_startup_resources(job, self.protocol, application_id=live.application_id,
                                                      output=live.output)
            live.startup_resources = resources
            config = resources.config
            live.config_json = canonical(config.model_dump(mode="json"))
            resources.require_execution_release(self.protocol)
            if resources.training_protocol is not None:
                from cloud_edge_robot_arm.simulation.mujoco.training_slot_meter import TrainingSlotMeter

                # Only an issued execution protocol can supply these limits. Existing
                # registrations always fail require_execution_release above.
                resources.backend._training_slot_meter = TrainingSlotMeter.for_job(
                    resources.training_protocol, resources.commitments, self.policy, job, worker, live.fencing,
                    resources.config.model_path, self.check_active, enforce_stages=True,
                )
            live.backend = resources.backend
            live.robot = MuJoCoSkillRobot(live.backend)
            if resources.training_protocol is not None:
                from scripts.graduation.g1_training_candidate import prepare_candidate

                tree = next(parent for parent in Path(config.model_path).resolve().parents
                            if parent.name == "runtime-source")
                if "registered_training_execution_request" in self.policy:
                    from scripts.graduation.g1_training_execution_contract import prospective_job
                    _, prepared, _ = prospective_job(tree, self.policy)
                else:
                    prepared = prepare_candidate(tree, self.policy["registered_training_derivation"],
                                                 self.policy["registered_training_slot"])
                prepared.verify_job(job)
                prepared = prepared.for_measurement(self.policy["training_measurement_sha256"])
                from scripts.graduation.g1_training_clearance_factory import clearance_sources

                clearance_sources(tree, prepared.handoff.allocation_bytes, job.reproducibility_hash)
                live.robot._training_approach_context = (self, prepared)
            live.executor = SkillExecutor(robot=live.robot, registry=SkillRegistry.default())
            png_level = self.policy.get("png_compress_level", 6)
            live.capture = MuJoCoCaptureSession(
                config, backend=live.backend, png_compress_level=png_level
            )
            phase = "backend_initialization"
            live.progress["backend_initialization_attempted"] = True
            live.backend.initialize(config)
            live.progress["backend_initialized"] = True
            if not matches_calibrated_gripper(live.backend._model, self.policy["grasp_profile"]):
                raise RuntimeError("registered original gripper profile mismatch")
            phase = "capture_entry"
            live.capture.__enter__()
            live.progress["capture_entered"] = True
            recorder = NativeFullHorizonRecorder(
                live.backend,
                live.capture,
                live.executor,
                directory=live.output / "originals",
                source_root=ROOT,
                source_hashes=self.protocol["source_hashes"],
                png_compress_level=png_level,
                application=self,
                owner=live.owner,
                _token=recorder_issuer,
            )
            live.recorder = recorder
            phase = "recorder_entry"
            recorder.__enter__()
            live.progress["recorder_entered"] = True
            phase = "collection_body"
            live.backend.reset(resources.scenario)
            recorder.require_clean_reset()
            with _collection_guard(
                live, self._guard, self.policy["guard_event_limit"], diagnostic=diagnostic
            ):
                with ExitStack() as optical_stack, live.backend.capture_each_physics_step(
                    max_captures=self.protocol["physical_budget"]
                ):
                    if resources.training_protocol is not None:
                        from scripts.graduation.g1_formal_runtime import bind_scene
                        from scripts.graduation.g1_visibility_runtime import log_measurements

                        optical_stack.enter_context(bind_scene(resources.scenario.scenario_id))
                        optical_measurements = optical_stack.enter_context(log_measurements())
                    slot_meter = getattr(live.backend, "_training_slot_meter", None)
                    if slot_meter is not None:
                        slot_meter.enter_stage("settle")
                    with recorder.purpose("SETTLE"):
                        live.backend.step(120)
                    if slot_meter is not None:
                        slot_meter.enter_stage("bootstrap")
                    observation = recorder.capture()
                    live.tracker, live.grounding_evidence = _record_bootstrap_tracker(
                        live,
                        observation,
                        self.protocol,
                        purpose="BOOTSTRAP_B",
                        name="tracker-clock/bootstrap.json",
                        consume_capture=self._consume_capture,
                    )
                    current_job = live.repository.get_job(job.job_id)
                    lease = read_visual_worker_lease(
                        live.repository,
                        job_id=job.job_id,
                        run_id=job.run_id,
                        worker_id=worker.worker_id,
                        lease_id=current_job.lease_id,
                    )
                    assert live.issued_at is not None
                    builder = build_collection_contract
                    if self.protocol["schema_version"] in REGISTERED_V2_STEP_SCHEMAS:
                        from cloud_edge_robot_arm.research.native_collection_grounding import (
                            build_collection_contract_v2,
                        )

                        builder = build_collection_contract_v2
                    protocol_settings = {
                        "timeout_basis": self.protocol.get("timeout_basis"),
                        "schema_version": self.protocol.get("schema_version"),
                    }
                    if resources.training_protocol is not None:
                        if self.protocol["schema_version"] not in REGISTERED_V2_STEP_SCHEMAS:
                            raise RuntimeError("training measurement requires original V2 builder")
                        protocol_settings["measurement_task"] = prepared
                    live.original = builder(
                        assignment=self.protocol["assignments"][0],
                        current_owner=dict(
                            issued_at=live.issued_at,
                            deadline_at=live.issued_at
                            + timedelta(seconds=self.policy["task_timeout_s"]),
                            task_id=resources.task_id,
                            plan_id=resources.plan_id,
                            lease=lease,
                            role_sha256=resources.compiler_role(self.protocol),
                        ),
                        geometry=self.protocol["geometry"],
                        source_hashes=self.protocol["source_hashes"],
                        observation=observation,
                        protocol_settings=protocol_settings,
                    )
                    recorder.bind_collection_source(self)
                    recorder._write_original("bootstrap.json", live.grounding_evidence)
                    compiler_reference_acquisition = (
                        recorder.acquisition_source()
                        if self.protocol["schema_version"] in REGISTERED_V2_STEP_SCHEMAS
                        else None
                    )
                    optical_episode = None
                    if resources.training_protocol is not None:
                        from scripts.graduation.g1_training_clearance_factory import borrow_clearance
                        shield = research_safety_shield(self.policy["task_timeout_s"])
                        optical_episode = optical_stack.enter_context(borrow_clearance(
                            self, prepared, live, observation, shield, optical_measurements))
                    observation = _handoff_registered_capture(
                        live,
                        observation,
                        lease,
                        self.protocol,
                        consume_capture=self._consume_capture,
                    )
                    if self.protocol["schema_version"] in REGISTERED_STEP_SCHEMAS:
                        from cloud_edge_robot_arm.research.native_collection_grounding import (
                            bootstrap_registered_collection_tracker_v1,
                        )
                        from cloud_edge_robot_arm.vision.native_calibration import (
                            NativeGeometryRegistration,
                        )

                        registered_started = datetime.now(UTC)
                        bootstrap = bootstrap_registered_collection_tracker_v1
                        options = {}
                        if self.protocol["schema_version"] in REGISTERED_V2_STEP_SCHEMAS:
                            from cloud_edge_robot_arm.research.native_collection_grounding import (
                                bootstrap_registered_collection_tracker_v2,
                            )

                            bootstrap = bootstrap_registered_collection_tracker_v2
                            options = {"nominal_policy": self.protocol["region_policy"]}
                        live.registered_tracker = bootstrap(
                            observation,
                            NativeGeometryRegistration(self.protocol["geometry"]),
                            source_root=ROOT,
                            source_hashes=live.original.source_hashes,
                            **options,
                        )
                        registered_finished = datetime.now(UTC)
                        recorder._write_original(
                            "registered-tracker-bootstrap.json",
                            dict(
                                schema_version=(
                                    "native.registered.tracker-bootstrap.v2"
                                    if options
                                    else "native.registered.tracker-bootstrap.v1"
                                ),
                                **(
                                    {
                                        "registration_lease_source": lease.to_payload(),
                                        (
                                            "compiler_reference_acquisition"
                                        ): compiler_reference_acquisition,
                                    }
                                    if options
                                    else {}
                                ),
                                acquisition=recorder.acquisition_source(),
                                started_at=registered_started.isoformat(),
                                finished_at=registered_finished.isoformat(),
                                source_generation=self.protocol["source_generation"],
                            ),
                        )
                    live.session = _issue_collection_session(self)
                    if optical_episode is None:
                        shield = research_safety_shield(self.policy["task_timeout_s"])
                    else:
                        from scripts.graduation.g1_training_clearance_factory import adopt_registered_handoff
                        adopt_registered_handoff(optical_episode, live, observation)
                    recorder.record_shield_config(shield)

                    physics_timeout = (
                        self.protocol["schema_version"] in PHYSICS_WINDOW_SCHEMAS
                    )
                    for index in range(len(live.original.contract.steps) if diagnostic is None else 1):
                        meter = getattr(live.backend, "_training_slot_meter", None)
                        if meter is not None:
                            if index >= 2:
                                meter.reject("training prefix ended before next skill grounding")
                            expected_training_skill = ("MOVE_ABOVE", "APPROACH")[index]
                            meter.enter_skill(expected_training_skill)
                            from cloud_edge_robot_arm.research.training_measurement_contract import descriptor
                            meter.bind_measurement_action(descriptor(prepared.protocol_bytes)["stages"][index])
                        _check_protocol_sources(self.protocol)
                        contract, step, binding, _, _ = _collect_grounded_step(
                            live,
                            index,
                            observation,
                            self.protocol,
                            consume_capture=self._consume_capture,
                        )
                        if meter is not None and step.skill.value != expected_training_skill:
                            meter.reject("unexpected grounded training skill")
                        params = dict(step.parameters)
                        if diagnostic is not None:
                            action_started_ns = time.monotonic_ns()
                            diagnostic.start_action(
                                action_started_ns, live.backend.total_physics_steps
                            )
                            mark_timing(
                                "pre_start", now_ns=action_started_ns,
                                physics_step=live.backend.total_physics_steps,
                            )
                        # The registered frame and receipt bind this absolute step to dispatch.
                        pre_physics_step = live.backend.total_physics_steps
                        context = shield.context_builder.build(
                            contract=contract,
                            step=step,
                            robot_state=live.robot.get_state(),
                            scene_version=contract.scene_version,
                            resolved_parameters=params,
                            scene_updated_at=observation.captured_at,
                            telemetry_timestamp=datetime.now(UTC),
                            wall_clock_now=datetime.now(UTC),
                            step_started_at_mono=(
                                time.monotonic()
                                if diagnostic is None
                                else action_started_ns / 10**9
                            ),
                            task_started_at_mono=start_monotonic,
                            monotonic_now=time.monotonic(),
                            physics_step=0 if physics_timeout else pre_physics_step,
                            requested_joint_velocities=[
                                *[abs(v) for v in live.backend.get_joint_state().velocities],
                                float(params.get("tcp_velocity", 0.0)) / 0.3,
                            ],
                            requested_velocity=float(params.get("tcp_velocity", 0)),
                            requested_acceleration=float(params.get("acceleration", 0)),
                        )
                        pre, pre_source = recorder.check_shield(
                            shield, context, index=index, phase="PRE"
                        )
                        self._evaluate_collection_admission(
                            phase="PRE",
                            step=step,
                            conditions=live.original.requirements[step.step_id].preconditions,
                            observation=observation,
                            shield=pre,
                            binding=binding,
                            shield_source=pre_source,
                        )
                        mark_timing("pre_end", physics_step=live.backend.total_physics_steps)
                        receipt = live.session.execute(
                            index=index, contract=contract, step=step, binding=binding
                        )
                        terminal_frame = recorder.last_captured_frame
                        if terminal_frame is None:
                            raise RuntimeError(
                                "full horizon returned without its original terminal frame"
                            )
                        observation = terminal_frame.observation
                        state = live.robot.get_state()
                        post_ns = None
                        if diagnostic is not None and diagnostic.whole_action:
                            post_ns = time.monotonic_ns()
                            diagnostic.post_monotonic_ns = post_ns
                            mark_timing(
                                "post_context",
                                now_ns=post_ns,
                                physics_step=live.backend.total_physics_steps,
                            )
                        post_physics_step = live.backend.total_physics_steps
                        if physics_timeout:
                            if (
                                receipt.dispatch_step != pre_physics_step
                                or receipt.terminal_step != post_physics_step
                            ):
                                raise RuntimeError("registered v10 Shield action window changed")
                            post_physics_step -= receipt.dispatch_step
                        post_context = context.model_copy(
                            update=dict(
                                robot_collision_detected=state.collision_detected,
                                robot_estop_engaged=state.estop_engaged,
                                tcp_x=state.tcp_pose.x,
                                tcp_y=state.tcp_pose.y,
                                tcp_z=state.tcp_pose.z,
                                scene_updated_at=observation.captured_at,
                                wall_clock_now=datetime.now(UTC),
                                telemetry_timestamp=datetime.now(UTC),
                                monotonic_now=(
                                    post_ns / 10**9 if post_ns is not None else time.monotonic()
                                ),
                                physics_step=post_physics_step,
                                joint_velocities=[
                                    abs(v) for v in live.backend.get_joint_state().velocities
                                ],
                            )
                        )
                        if self.protocol["schema_version"] in REGISTERED_V2_STEP_SCHEMAS:
                            post_context = post_context.model_copy(
                                update=dict(
                                    robot_connected=state.connected,
                                    robot_stopped=state.stopped,
                                    holding_object=state.holding_object_id is not None,
                                )
                            )
                        post, post_source = recorder.check_shield(
                            shield, post_context, index=index, phase="POST"
                        )
                        if diagnostic is not None and diagnostic.whole_action:
                            diagnostic.post_shield = dict(
                                allowed=post.allowed,
                                limiting_rule=_plain(post.limiting_rule),
                                source=post_source,
                            )
                        mark_timing("post_evaluated", physics_step=live.backend.total_physics_steps)
                        if self.protocol["schema_version"] in REGISTERED_STEP_SCHEMAS:
                            from cloud_edge_robot_arm.vision.worker_owner import (
                                registered_collection_effect_conditions,
                            )

                            effect = registered_collection_effect_conditions
                            if (
                                self.protocol["schema_version"]
                                in REGISTERED_V2_STEP_SCHEMAS
                            ):
                                from cloud_edge_robot_arm.vision.worker_owner import (
                                    registered_collection_effect_conditions_v2,
                                )

                                effect = registered_collection_effect_conditions_v2
                            conditions = effect(live.original, binding)
                        else:
                            conditions = grounded_worker_effect_conditions(live.original, binding)
                        self._evaluate_collection_admission(
                            phase="POST",
                            step=step,
                            conditions=conditions,
                            observation=observation,
                            shield=post,
                            receipt=receipt,
                            binding=binding,
                            shield_source=post_source,
                        )
                        if self.protocol["schema_version"] in REGISTERED_V2_STEP_SCHEMAS:
                            self._complete_collection_step(
                                index=index, step=step, receipt=receipt,
                                optical_post=(optical_episode, contract, binding)
                                if optical_episode is not None and index == 0 else None,
                            )

                        else:
                            live.completed.append(receipt)
                            live.executed_steps.append(step)
                            live.next_index += 1
                    if diagnostic is None:
                        self._evaluate_collection_admission(
                            phase="TERMINAL",
                            step=step,
                            conditions=conditions,
                            observation=observation,
                            shield=post,
                            receipt=receipt,
                            binding=binding,
                            shield_source=dict(post_source, reused_from="POST"),
                        )
                    self.check_active()
        except BaseException as error:
            primary = error
            _remember(live, phase, error)
            if recorder is not None:
                recorder.record_failure(phase, error)
        finally:
            meter = getattr(live.backend, "_training_slot_meter", None)
            if meter is not None:
                meter.stop("training worker exited" if primary is None else "training worker rejected")
                live.progress["training_resource_receipt"] = meter.receipt()
            mark_timing("action_exit")
            primary = _settle_body_guard(live, primary)
            guard_pending = live.progress.get("guard_stop_pending", False)
            if (
                not guard_pending and diagnostic is not None
                and diagnostic.whole_action and recorder is not None
            ):
                if recorder.horizons:
                    diagnostic.full_horizon = recorder.horizons[-1]
                for row in recorder.decisions:
                    if row["inputs"]["phase"] == "POST":
                        diagnostic.post_admission_allowed = row["decision"]["allowed"]
            if not guard_pending and live.progress.get("backend_initialized"):
                try:
                    physics_steps = live.backend.total_physics_steps
                    render_accounting = recorder.render_accounting if recorder is not None else None
                    render_passes = (
                        render_accounting["exact_passes"] if render_accounting is not None else None
                    )
                    guard_events = live.backend.execution_guard_events
                    if diagnostic is not None:
                        diagnostic.confirm_guard_authorization(live.checks, guard_events)
                    for event in guard_events:
                        for key in ("stop_error", "snapshot_error"):
                            if key in event:
                                guard_secondary_error = RuntimeError(str(event[key]))
                                _remember(
                                    live,
                                    "guard_" + key,
                                    guard_secondary_error,
                                    secondary=primary is not None,
                                )
                                primary = primary or guard_secondary_error
                except BaseException as error:
                    _remember(live, "counter_snapshot", error, secondary=primary is not None)
                    primary = primary or error
            elif not live.progress.get("backend_initialization_attempted"):
                physics_steps = render_passes = 0
            if diagnostic is not None:
                diagnostic.final_physics_step = physics_steps
            if not guard_pending:
                primary = _close_body_resources(
                    live, primary, diagnostic=diagnostic, action_timing=live.action_timing
                )
            if not guard_pending and diagnostic is not None:
                diagnostic.body_cleanup_finished_monotonic_ns = time.monotonic_ns()
            live.result = dict(
                status="COLLECTION_PARTIAL"
                if primary or live.failures
                else "COLLECTION_COMPLETE_WITH_UNRESOLVED_EFFECTS",
                assignment_id=live.assignment_id,
                source_generation=self.protocol["source_generation"],
                completed_action_count=len(live.completed),
                physics_steps=physics_steps,
                render_passes=render_passes,
                render_passes_lower_bound=(
                    render_accounting["known_completed_passes"] if render_accounting else 0
                ),
                render_count_status=(
                    render_accounting["status"]
                    if render_accounting
                    else "EXACT"
                    if render_passes == 0
                    else "UNAVAILABLE"
                ),
                render_accounting=render_accounting,
                render_count_provenance=(
                    "CAPTURE_END_RETURNED_PASSES_BEFORE_SHUTDOWN"
                    if render_accounting
                    else "NOT_STARTED"
                    if render_passes == 0
                    else "UNAVAILABLE"
                ),
                count_provenance="BEFORE_SHUTDOWN"
                if not guard_pending and live.progress.get("backend_initialized")
                else "UNAVAILABLE"
                if live.progress.get("backend_initialization_attempted")
                else "NOT_STARTED",
                progress=dict(live.progress),
                failures=list(live.failures),
                online_effect_status="UNKNOWN",
                native_qualification="UNKNOWN",
                execution_admitted=False,
                teacher_collection_admitted=(
                    diagnostic is None and primary is None and not live.failures
                ),
                peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
                original_bytes=recorder.bytes_written if recorder is not None else 0,
                joint_bound_m=None,
                qualified_group_score=None,
                intermediate_body_receipt=True,
                **(
                    diagnostic.result_fields(prefix_complete=len(live.completed) == 1)
                    if diagnostic is not None else {}
                ),
            )
            try:
                save_exclusive(live.output / "collection-body-result.json", live.result)
            except BaseException as error:
                _remember(live, "body_save", error, secondary=primary is not None)
                primary = primary or error
                live.result.update(
                    status="COLLECTION_PARTIAL",
                    teacher_collection_admitted=False,
                    failures=list(live.failures),
                )
        if primary is not None:
            raise primary
        return (
            dict(
                evaluation_scope="TEACHER_COLLECTION" if diagnostic is None else diagnostic.scope,
                task_success=False,
                **live.result,
            ),
            [],
            [],
        )
