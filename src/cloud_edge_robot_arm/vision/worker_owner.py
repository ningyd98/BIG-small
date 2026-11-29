"""Concrete lease observations and pure original-policy compilation.

These sources carry no METHOD, execution, native or physical admission. A lease
observation is valid at its read time; the live worker must recheck each boundary.
"""

from __future__ import annotations

import hashlib
import math
import os
import stat
import re
from collections.abc import Mapping, Set
from contextlib import ExitStack
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path, PurePosixPath
from types import MappingProxyType
from typing import ClassVar

from cloud_edge_robot_arm.cloud.replanning.visual_dependencies import StepDependency
from cloud_edge_robot_arm.contracts import SkillName, TaskContract
from cloud_edge_robot_arm.edge.evidence.conditions import ConditionSpec
from cloud_edge_robot_arm.simulation_runtime.in_memory_repository import (
    InMemorySimulationJobRepository,
)
from cloud_edge_robot_arm.simulation_runtime.models import RuntimeJobStatus
from cloud_edge_robot_arm.simulation_runtime.sqlite_repository import (
    SQLiteSimulationJobRepository,
)
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from cloud_edge_robot_arm.vision.owner_registration import (
    OriginalActionRequirements,
    StepGroundingBinding,
    VisualOriginalPlan,
    VisualOwnerIdentity,
    _aware,
    _condition,
    _digest,
    _freeze,
    _model_json,
    _sha,
    _sources,
    freeze_original_visual_plan,
)

REQUIRED_COMPILER_SOURCES = frozenset(
    {
        "src/cloud_edge_robot_arm/vision/worker_owner.py",
        "src/cloud_edge_robot_arm/vision/owner_registration.py",
        "src/cloud_edge_robot_arm/vision/execution.py",
        "src/cloud_edge_robot_arm/vision/evaluation.py",
        "src/cloud_edge_robot_arm/vision/action_evidence.py",
        "src/cloud_edge_robot_arm/edge/evidence/conditions.py",
        "src/cloud_edge_robot_arm/simulation_runtime/worker.py",
        "src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py",
    }
)


def _identity_string(value: str) -> str:
    if (
        type(value) is not str
        or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", value) is None
        or value.lower() in {"unknown", "none", "placeholder", "robot-unknown"}
    ):
        raise ValueError("explicit nonplaceholder source identity required")
    return value


@dataclass(frozen=True)
class WorkerLeaseObservation:
    job_id: str
    run_id: str
    worker_id: str
    lease_id: str
    attempt: int
    acquired_at: datetime
    observed_at: datetime
    expires_at: datetime
    job_state_hash: str
    lease_state_hash: str
    attempt_state_hash: str
    scope: ClassVar[str] = "WORKER_LEASE_SOURCE_ONLY"

    def __post_init__(self) -> None:
        for value in (self.job_id, self.run_id, self.worker_id, self.lease_id):
            _identity_string(value)
        if type(self.attempt) is not int or self.attempt < 1:
            raise ValueError("positive current attempt required")
        if not _aware(self.acquired_at) <= _aware(self.observed_at) < _aware(self.expires_at):
            raise ValueError("source acquisition/observation/expiry order invalid")
        for value in (self.job_state_hash, self.lease_state_hash, self.attempt_state_hash):
            _sha(value)

    def to_payload(self) -> dict[str, str | int]:
        return {
            "scope": self.scope,
            "job_id": self.job_id,
            "run_id": self.run_id,
            "worker_id": self.worker_id,
            "lease_id": self.lease_id,
            "attempt": self.attempt,
            "acquired_at": self.acquired_at.isoformat(),
            "observed_at": self.observed_at.isoformat(),
            "expires_at": self.expires_at.isoformat(),
            "job_state_hash": self.job_state_hash,
            "lease_state_hash": self.lease_state_hash,
            "attempt_state_hash": self.attempt_state_hash,
        }

    def digest(self) -> str:
        return _digest(self.to_payload())

    def identity(
        self, *, episode_id: str, task_id: str, plan_id: str, robot_id: str
    ) -> VisualOwnerIdentity:
        epoch = _digest([self.job_id, self.run_id, self.worker_id, self.lease_id, self.attempt])
        return VisualOwnerIdentity(
            self.job_id,
            self.run_id,
            self.attempt,
            self.worker_id,
            self.lease_id,
            epoch,
            episode_id,
            task_id,
            plan_id,
            robot_id,
        )


def read_visual_worker_lease(
    repository: SQLiteSimulationJobRepository,
    *,
    job_id: str,
    run_id: str,
    worker_id: str,
    lease_id: str,
    now: datetime | None = None,
) -> WorkerLeaseObservation:
    """Join current concrete records under the existing publication guard.

    No draft, secret, result artifact or controller payload is read into the
    returned observation. Caller-supplied repository subclasses are rejected.
    """
    if type(repository) not in {SQLiteSimulationJobRepository, InMemorySimulationJobRepository}:
        raise TypeError("concrete simulation repository required")
    for value in (job_id, run_id, worker_id, lease_id):
        _identity_string(value)
    with SQLiteSimulationJobRepository._visual_worker_lease_read(repository):
        observed = _aware(now if now is not None else datetime.now(UTC))
        try:
            job = SQLiteSimulationJobRepository.get_job(repository, job_id)
        except KeyError as error:
            raise ValueError("worker job source missing") from error
        if (
            job.run_id != run_id
            or job.worker_id != worker_id
            or job.lease_id != lease_id
            or job.status != RuntimeJobStatus.RUNNING
            or job.cancel_requested
            or job.lease_expires_at is None
            or _aware(job.lease_expires_at) <= observed
            or type(job.attempt) is not int
            or job.attempt < 1
        ):
            raise ValueError("worker job identity/status/lease source invalid")
        leases = [
            row
            for row in SQLiteSimulationJobRepository.list_leases(repository, run_id)
            if row.job_id == job_id
            and row.released_at is None
            and _aware(row.expires_at) > observed
        ]
        if len(leases) != 1:
            raise ValueError("unique live job lease required")
        lease = leases[0]
        if lease.lease_id != lease_id or lease.worker_id != worker_id:
            raise ValueError("live lease identity differs from worker/job")
        attempts = [
            row
            for row in SQLiteSimulationJobRepository.list_attempts(repository, run_id)
            if row.job_id == job_id and row.ended_at is None
        ]
        if len(attempts) != 1:
            raise ValueError("unique open job attempt required")
        attempt = attempts[0]
        if (
            attempt.run_id != run_id
            or attempt.worker_id != worker_id
            or attempt.attempt != job.attempt
            or attempt.result != "RUNNING"
            or not _aware(lease.acquired_at) <= _aware(attempt.started_at) <= observed
        ):
            raise ValueError("current job/lease/attempt join invalid")
        return WorkerLeaseObservation(
            job_id,
            run_id,
            worker_id,
            lease_id,
            job.attempt,
            lease.acquired_at,
            observed,
            min(job.lease_expires_at, lease.expires_at),
            _digest(
                {
                    "job_id": job_id,
                    "run_id": run_id,
                    "worker_id": job.worker_id,
                    "lease_id": job.lease_id,
                    "attempt": job.attempt,
                    "status": job.status,
                    "cancel_requested": job.cancel_requested,
                    "lease_expires_at": job.lease_expires_at,
                }
            ),
            _digest(
                {
                    "lease_id": lease_id,
                    "job_id": lease.job_id,
                    "worker_id": lease.worker_id,
                    "acquired_at": lease.acquired_at,
                    "expires_at": lease.expires_at,
                    "heartbeat_at": lease.heartbeat_at,
                    "released_at": lease.released_at,
                }
            ),
            _digest(
                {
                    "job_id": attempt.job_id,
                    "run_id": attempt.run_id,
                    "attempt": attempt.attempt,
                    "worker_id": attempt.worker_id,
                    "started_at": attempt.started_at,
                    "ended_at": attempt.ended_at,
                    "result": attempt.result,
                }
            ),
        )


def _copy_plain_worker_sources(value: Mapping[str, str]) -> dict[str, str]:
    # Do not call comparisons or path methods supplied by str subclasses.
    if not isinstance(value, Mapping):
        raise ValueError("plain source inventory mapping required")
    copied: dict[str, str] = {}
    for name, digest in value.items():
        if type(name) is not str or type(digest) is not str:
            raise ValueError("plain source names and SHA strings required")
        copied[name] = digest
    return copied


def _plain_worker_sources(value: Mapping[str, str]) -> Mapping[str, str]:
    return _sources(_copy_plain_worker_sources(value))


@lru_cache(maxsize=1)
def _registered_file_inventory(items: tuple[tuple[str, str], ...]) -> Mapping[str, str]:
    """Reuse only syntax checks on a snapshot of plain, immutable strings."""
    inventory = _sources(dict(items))
    for name in inventory:
        relative = PurePosixPath(name)
        if not relative.parts or str(relative) != name or "\\" in name or relative.is_absolute():
            raise ValueError("canonical relative source path required")
    return inventory


@lru_cache(maxsize=1)
def _worker_directory_layout(root: Path, names: tuple[str, ...]) -> tuple[
    tuple[tuple[int, str], ...], tuple[tuple[int, str], ...]
]:
    """Compile only lexical paths; no file identity or permissions are retained."""
    paths = [root / name for name in names]
    directories = sorted({parent for path in paths for parent in path.parents},
                         key=lambda parent: (len(parent.parts), parent.parts))
    indices = {directory: i for i, directory in enumerate(directories)}
    return (
        tuple((indices[directory.parent], directory.name) for directory in directories),
        tuple((indices[path.parent], path.name) for path in paths),
    )


_SOURCE_BYTE_LIMIT = 8 * 1024 * 1024
_verified_source_bytes: Mapping[str, bytes] = MappingProxyType({})


def _verify_worker_files_at(root: Path, inventory: Mapping[str, str]) -> None:
    """Read current files and verify them against their registered fingerprints."""
    global _verified_source_bytes
    previous = _verified_source_bytes
    retained: dict[str, bytes] = {}
    available = _SOURCE_BYTE_LIMIT
    directories, files = _worker_directory_layout(root, tuple(inventory))
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    file_flags = os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW
    with ExitStack() as handles:
        descriptors = []
        try:
            for parent, basename in directories:
                fd = (os.open(basename, directory_flags, dir_fd=descriptors[parent])
                      if descriptors else os.open(root.anchor, directory_flags))
                handles.callback(os.close, fd)
                descriptors.append(fd)
            for (parent, basename), expected in zip(files, inventory.values(), strict=True):
                fd = os.open(basename, file_flags, dir_fd=descriptors[parent])
                if not stat.S_ISREG(os.fstat(fd).st_mode):
                    os.close(fd)
                    raise ValueError("regular source inside registered root required")
                with os.fdopen(fd, "rb", buffering=0) as source:
                    content = source.read()
                known = previous.get(expected)
                if known == content:
                    content = known
                elif hashlib.sha256(content).hexdigest() != expected:
                    raise ValueError("current source bytes differ from registered source")
                if basename.endswith(".py") and expected not in retained and len(content) <= available:
                    retained[expected] = content
                    available -= len(content)
            for index, (parent, basename) in enumerate(directories[1:], start=1):
                current = os.stat(basename, dir_fd=descriptors[parent], follow_symlinks=False)
                if not os.path.samestat(os.fstat(descriptors[index]), current):
                    raise ValueError("source directory changed during validation")
        except OSError as error:
            raise ValueError("regular source inside registered root required") from error
    # Publish only a fully verified immutable map. Concurrent calls retain their own input.
    _verified_source_bytes = MappingProxyType(retained)


def pin_worker_source_inventory(
    root: Path,
    expected: Mapping[str, str],
    *,
    required_paths: Set[str] = REQUIRED_COMPILER_SOURCES,
) -> Mapping[str, str]:
    """Hash existing regular sources; lexical aliases are checked before resolve.

    This verifies local byte consistency, not publisher authenticity. The worker
    selects its registered root/inventory; a caller cannot grant admission here.
    """
    lexical_root = Path(root)
    if not lexical_root.is_absolute():
        lexical_root = Path.cwd() / lexical_root
    descriptor_walk = (os.open in os.supports_dir_fd and os.stat in os.supports_dir_fd
            and os.stat in os.supports_follow_symlinks and hasattr(os, "O_DIRECTORY")
            and hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_NONBLOCK"))
    # For a canonical POSIX root the descriptor walk opens every ancestor from
    # / with O_DIRECTORY | O_NOFOLLOW and rechecks the directory links on exit.
    # Parent navigation needs the original lexical checks before normalization.
    if not descriptor_walk or lexical_root.anchor != "/" or ".." in lexical_root.parts:
        if any(path.is_symlink() for path in (lexical_root, *lexical_root.parents)):
            raise ValueError("lexical source root/ancestor symlink rejected")
        if not lexical_root.is_dir():
            raise ValueError("source root missing")
        # Only after checking the original lexical ancestors may parent navigation
        # be normalized for containment. abspath would erase an alias/.. first.
        lexical_root = lexical_root.resolve()
    copied = _registered_file_inventory(tuple(_copy_plain_worker_sources(expected).items()))
    if not isinstance(required_paths, Set) or any(type(name) is not str for name in required_paths):
        raise ValueError("plain source required-path strings required")
    required_paths = frozenset(required_paths)
    if not required_paths or not required_paths <= copied.keys():
        raise ValueError("complete required source inventory missing")
    if descriptor_walk:
        _verify_worker_files_at(lexical_root, copied)
        return copied
    for name, digest in copied.items():
        path = lexical_root / name
        if any(part.is_symlink() for part in (path, *path.parents)):
            raise ValueError("source file/ancestor symlink rejected")
        if not path.is_file() or not path.resolve().is_relative_to(lexical_root):
            raise ValueError("regular source inside registered root required")
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("current source bytes differ from registered source")
    return MappingProxyType(dict(copied))


_PRE = {
    SkillName.MOVE_ABOVE: ("target_visible", "target_reachable", "gripper_open"),
    SkillName.APPROACH: ("target_visible", "target_reachable", "gripper_open"),
    SkillName.GRASP: ("target_visible", "target_reachable", "gripper_open"),
    SkillName.LIFT: ("gripper_holding",),
    SkillName.MOVE_TO_REGION: ("gripper_holding",),
    SkillName.PLACE: ("gripper_holding",),
    SkillName.RELEASE: ("object_inside_target_region", "gripper_holding"),
    SkillName.RETREAT: ("gripper_released",),
}
_POST = {
    SkillName.MOVE_ABOVE: ("tcp_at_resolved_target",),
    SkillName.APPROACH: ("tcp_at_resolved_target",),
    SkillName.GRASP: ("gripper_holding",),
    SkillName.LIFT: (
        "gripper_holding",
        "tcp_at_resolved_target",
        "object_held",
        "object_lifted",
        "object_stable",
    ),
    SkillName.MOVE_TO_REGION: ("gripper_holding", "tcp_at_resolved_target"),
    SkillName.PLACE: ("gripper_holding", "tcp_at_resolved_target"),
    SkillName.RELEASE: ("gripper_released",),
    SkillName.RETREAT: ("gripper_released", "tcp_at_resolved_target"),
}

# TaskContract condition fields are strings, not an enum. This v1 allowlist is
# the explicit adapter between the actual cloud pick/place templates (planning/
# adapter.py and vision/planner.py) and the online evaluator. Names remain intact;
# unrecognised cloud criteria cannot be dropped or turned into completion flags.
WORKER_CONDITION_REGISTRY_VERSION = "visual.worker.full-effects.v1"
WORKER_CONDITION_REGISTRY = MappingProxyType(
    {
        name: "region" if name == "tcp_above_region" else "object"
        for name in (
            "target_visible",
            "target_reachable",
            "tcp_above_target",
            "tcp_near_target",
            "tcp_above_region",
            "robot_clear_of_object",
            "robot_at_home",
            "object_inside_target_region",
            "object_grasped",
            "object_held",
            "object_attached",
            "object_lifted",
            "object_stable",
            "placement_stable",
            "object_placed",
            "gripper_open",
            "gripper_closed",
            "gripper_released",
            "object_released",
            "robot_stopped",
            "robot_in_safe_pose",
            "tcp_above_safe_height",
            "gripper_holding",
            "tcp_at_resolved_target",
        )
    }
)


def compile_worker_original_plan(
    *,
    lease_source: WorkerLeaseObservation,
    identity: VisualOwnerIdentity,
    contract: TaskContract,
    observation: RGBDObservation,
    proposal_hash: str,
    role_bundle_hash: str,
    source_hashes: Mapping[str, str],
    registered_at: datetime,
    task_deadline_at: datetime,
    verification_deadline_at: datetime,
) -> VisualOriginalPlan:
    """Freeze complete original requirements before per-frame resolution.

    TCP coordinates are registered templates; only the bound grounded step may
    instantiate them. Unknown/unsupported semantics cannot be silently removed.
    Supplied source hashes are consistency inputs, not actual-source admission.
    """
    if (
        type(lease_source) is not WorkerLeaseObservation
        or type(identity) is not VisualOwnerIdentity
    ):
        raise ValueError("concrete lease observation and owner identity required")
    contract = TaskContract.model_validate_json(_model_json(contract, TaskContract))
    observation = RGBDObservation.model_validate_json(_model_json(observation, RGBDObservation))
    start = _aware(registered_at)
    episode_id, calibration_version = observation.episode_id, observation.calibration_version
    if not episode_id or not calibration_version:
        raise ValueError("explicit episode and calibration source required")
    if (
        identity
        != lease_source.identity(
            episode_id=episode_id,
            task_id=contract.task_id,
            plan_id=identity.plan_id,
            robot_id=identity.robot_id,
        )
        or not lease_source.observed_at <= start < lease_source.expires_at
        or not lease_source.acquired_at <= _aware(observation.captured_at) <= start
    ):
        raise ValueError("current identity/acquisition/calibration/source time mismatch")
    sources = _plain_worker_sources(source_hashes)
    if not REQUIRED_COMPILER_SOURCES <= sources.keys():
        raise ValueError("complete compiler/policy source inventory required")
    requirements: dict[str, OriginalActionRequirements] = {}
    graph = []
    for index, step in enumerate(contract.steps):
        if step.skill not in _PRE:
            raise ValueError("unsupported visual skill has no registered original requirements")

        def condition(name: str) -> ConditionSpec:
            if name not in WORKER_CONDITION_REGISTRY:
                raise ValueError("original condition has no versioned online mapping")
            tolerances: dict[str, str | float] = {
                "max_age_s": 5.0,
                "calibration_version": calibration_version,
                "minimum_safe_height": contract.safety_constraints.minimum_safe_height,
                "condition_registry_version": WORKER_CONDITION_REGISTRY_VERSION,
            }
            if name == "object_held":
                # This source-worker v1 requirement joins visual identity with
                # proprioception. Existing unversioned LEGACY specs retain their
                # historical evaluator contract.
                tolerances["holding_feedback_required"] = True
            if name == "tcp_at_resolved_target":
                tolerances.update(
                    target_reference="grounded_step.parameters.target_pose",
                    max_distance_m=0.02,
                )
            target_id = (
                contract.task_target.target_region_id
                if WORKER_CONDITION_REGISTRY[name] == "region"
                else contract.task_target.object_id
            )
            return ConditionSpec(name, target_id, tolerances, ("rgbd",))

        requirements[step.step_id] = OriginalActionRequirements(
            step,
            tuple(
                condition(name) for name in dict.fromkeys((*step.preconditions, *_PRE[step.skill]))
            ),
            tuple(
                condition(name)
                for name in dict.fromkeys(
                    (
                        *step.success_conditions,
                        *_POST[step.skill],
                        *(contract.completion_criteria if index == len(contract.steps) - 1 else ()),
                    )
                )
            ),
            0.01,
            ("rgbd",),
            5.0,
            max(step.timeout_ms, step.expected_duration_ms) / 1000,
            sources,
        )
        graph.append(
            StepDependency(
                step.step_id,
                () if index == 0 else (contract.steps[index - 1].step_id,),
                (observation.observation_id,),
                f"{step.step_id}:effect",
                False,
            )
        )
    return freeze_original_visual_plan(
        identity=identity,
        contract=contract,
        proposal_hash=proposal_hash,
        role_bundle_hash=role_bundle_hash,
        compiler_source_hashes=sources,
        source_hashes=sources,
        requirements=requirements,
        dependencies=graph,
        task_deadline_at=task_deadline_at,
        verification_deadline_at=verification_deadline_at,
        registered_at=start,
    )


REGISTERED_CONDITION_REGISTRY_VERSION_V2 = "registered-model-condition-v2"
REGISTERED_CONDITION_REGISTRY_V2 = MappingProxyType(
    {
        **WORKER_CONDITION_REGISTRY,
        "registered_object_pose_available": "object",
        "registered_region_model_available": "region",
    }
)
_PRE_V2 = {
    skill: (
        ("registered_object_pose_available", "gripper_open")
        if skill in {SkillName.MOVE_ABOVE, SkillName.APPROACH, SkillName.GRASP}
        else defaults
    )
    + ("registered_region_model_available",)
    for skill, defaults in _PRE.items()
}


def compile_worker_original_plan_v2(
    *,
    lease_source: WorkerLeaseObservation,
    identity: VisualOwnerIdentity,
    contract: TaskContract,
    observation: RGBDObservation,
    proposal_hash: str,
    role_bundle_hash: str,
    source_hashes: Mapping[str, str],
    registered_at: datetime,
    task_deadline_at: datetime,
    verification_deadline_at: datetime,
) -> VisualOriginalPlan:
    """Freeze v2 defaults while retaining every explicit original requirement.

    TCP coordinates are registered templates; only the bound grounded step may
    instantiate them. Unknown/unsupported semantics cannot be silently removed.
    Supplied source hashes are consistency inputs, not actual-source admission.
    """
    if (
        type(lease_source) is not WorkerLeaseObservation
        or type(identity) is not VisualOwnerIdentity
    ):
        raise ValueError("concrete lease observation and owner identity required")
    contract = TaskContract.model_validate_json(_model_json(contract, TaskContract))
    observation = RGBDObservation.model_validate_json(_model_json(observation, RGBDObservation))
    start = _aware(registered_at)
    episode_id, calibration_version = observation.episode_id, observation.calibration_version
    if not episode_id or not calibration_version:
        raise ValueError("explicit episode and calibration source required")
    if (
        identity
        != lease_source.identity(
            episode_id=episode_id,
            task_id=contract.task_id,
            plan_id=identity.plan_id,
            robot_id=identity.robot_id,
        )
        or not lease_source.observed_at <= start < lease_source.expires_at
        or not lease_source.acquired_at <= _aware(observation.captured_at) <= start
    ):
        raise ValueError("current identity/acquisition/calibration/source time mismatch")
    sources = _plain_worker_sources(source_hashes)
    if not REQUIRED_COMPILER_SOURCES <= sources.keys():
        raise ValueError("complete compiler/policy source inventory required")
    requirements: dict[str, OriginalActionRequirements] = {}
    graph = []
    for index, step in enumerate(contract.steps):
        if step.skill not in _PRE_V2:
            raise ValueError("unsupported visual skill has no registered original requirements")

        def condition(name: str, origin: str) -> ConditionSpec:
            if name not in REGISTERED_CONDITION_REGISTRY_V2:
                raise ValueError("original condition has no versioned online mapping")
            tolerances: dict[str, str | float] = {
                "max_age_s": 5.0,
                "calibration_version": calibration_version,
                "minimum_safe_height": contract.safety_constraints.minimum_safe_height,
                "condition_registry_version": REGISTERED_CONDITION_REGISTRY_VERSION_V2,
                "requirement_origin": origin,
            }
            if name == "object_held":
                # This source-worker v1 requirement joins visual identity with
                # proprioception. Existing unversioned LEGACY specs retain their
                # historical evaluator contract.
                tolerances["holding_feedback_required"] = True
            if name == "tcp_at_resolved_target":
                tolerances.update(
                    target_reference="grounded_step.parameters.target_pose",
                    max_distance_m=0.02,
                )
            target_id = (
                contract.task_target.target_region_id
                if REGISTERED_CONDITION_REGISTRY_V2[name] == "region"
                else contract.task_target.object_id
            )
            return ConditionSpec(name, target_id, tolerances, ("rgbd",))

        requirements[step.step_id] = OriginalActionRequirements(
            step,
            tuple(
                condition(
                    name,
                    "EXPLICIT_PRECONDITION"
                    if name in step.preconditions
                    else "DEFAULT_PRECONDITION",
                )
                for name in dict.fromkeys((*step.preconditions, *_PRE_V2[step.skill]))
            ),
            tuple(
                condition(
                    name,
                    "EXPLICIT_SUCCESS"
                    if name in step.success_conditions
                    else "EXPLICIT_COMPLETION"
                    if index == len(contract.steps) - 1 and name in contract.completion_criteria
                    else "DEFAULT_POSTCONDITION",
                )
                for name in dict.fromkeys(
                    (
                        *step.success_conditions,
                        *_POST[step.skill],
                        *(contract.completion_criteria if index == len(contract.steps) - 1 else ()),
                    )
                )
            ),
            0.01,
            ("rgbd",),
            5.0,
            max(step.timeout_ms, step.expected_duration_ms) / 1000,
            sources,
        )
        graph.append(
            StepDependency(
                step.step_id,
                () if index == 0 else (contract.steps[index - 1].step_id,),
                (observation.observation_id,),
                f"{step.step_id}:effect",
                False,
            )
        )
    return freeze_original_visual_plan(
        identity=identity,
        contract=contract,
        proposal_hash=proposal_hash,
        role_bundle_hash=role_bundle_hash,
        compiler_source_hashes=sources,
        source_hashes=sources,
        requirements=requirements,
        dependencies=graph,
        task_deadline_at=task_deadline_at,
        verification_deadline_at=verification_deadline_at,
        registered_at=start,
    )


def _local_worker_policy(contract, observation, source_hashes):
    """Pure compiler values shared by staged production and detached audit."""
    from cloud_edge_robot_arm.vision.local_temporal import _camera_descriptor

    sources = _plain_worker_sources(source_hashes)
    if (
        not REQUIRED_COMPILER_SOURCES <= sources.keys()
        or "src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py" not in sources
    ):
        raise ValueError("complete local compiler source inventory required")
    descriptor = _camera_descriptor(observation.model_dump(mode="json"))
    requirements, graph = {}, []
    for index, step in enumerate(contract.steps):
        if step.skill not in _PRE:
            raise ValueError("unsupported original local skill policy")

        def condition(name):
            if name not in WORKER_CONDITION_REGISTRY:
                raise ValueError("original local condition has no versioned mapping")
            tolerances = {
                "max_age_s": 5.0,
                "calibration_version": observation.calibration_version,
                "minimum_safe_height": contract.safety_constraints.minimum_safe_height,
                "condition_registry_version": WORKER_CONDITION_REGISTRY_VERSION,
                "camera_source_descriptor_sha256": descriptor,
            }
            if name == "object_held":
                tolerances["holding_feedback_required"] = True
            if name == "tcp_at_resolved_target":
                tolerances.update(
                    target_reference="grounded_step.parameters.target_pose", max_distance_m=0.02
                )
            target = (
                contract.task_target.target_region_id
                if WORKER_CONDITION_REGISTRY[name] == "region"
                else contract.task_target.object_id
            )
            return ConditionSpec(name, target, tolerances, ("rgbd",))

        requirements[step.step_id] = OriginalActionRequirements(
            step,
            tuple(
                condition(name) for name in dict.fromkeys((*step.preconditions, *_PRE[step.skill]))
            ),
            tuple(
                condition(name)
                for name in dict.fromkeys(
                    (
                        *step.success_conditions,
                        *_POST[step.skill],
                        *(contract.completion_criteria if index == len(contract.steps) - 1 else ()),
                    )
                )
            ),
            0.01,
            ("rgbd",),
            5.0,
            max(step.timeout_ms, step.expected_duration_ms) / 1000,
            sources,
        )
        graph.append(
            {
                "step_id": step.step_id,
                "depends_on": [] if index == 0 else [contract.steps[index - 1].step_id],
                "evidence_ids": [observation.observation_id],
                "physical_effect_id": f"{step.step_id}:effect",
                "completed": False,
            }
        )
    return requirements, graph


def grounded_worker_effect_conditions(
    original: VisualOriginalPlan, grounding: StepGroundingBinding
) -> tuple[ConditionSpec, ...]:
    """Instantiate an original TCP template from its exact bound step only.

    This returns deterministic check inputs, never a verdict or permission. It
    does not replace the original requirement/template and has no clock oracle.
    A live caller must separately recheck current lease/frame/expiry and safety.
    """
    from cloud_edge_robot_arm.vision.owner_registration import (
        LocalStepGroundingBinding,
        LocalVisualOriginalPlan,
    )

    local = (
        type(original) is LocalVisualOriginalPlan and type(grounding) is LocalStepGroundingBinding
    )
    if not local and (
        type(original) is not VisualOriginalPlan or type(grounding) is not StepGroundingBinding
    ):
        raise ValueError("concrete original plan and grounding binding required")
    original = (
        LocalVisualOriginalPlan.from_payload(original.to_payload())
        if local
        else freeze_original_visual_plan(**original.freeze_inputs())
    )
    grounding = (
        LocalStepGroundingBinding.from_payload(grounding.to_payload())
        if local
        else replace(grounding)
    )
    step = grounding.grounded_step
    requirement = original.requirements.get(step.step_id)
    if (
        requirement is None
        or grounding.original_plan_hash != original.digest()
        or grounding.current_identity != original.identity
        or (grounding.plan_version, grounding.command_seq)
        != (original.contract.plan_version, original.contract.command_seq)
        or grounding.original_requirements.digest() != requirement.digest()
        or any(
            original.source_hashes.get(k) != v for k, v in grounding.grounding_source_hashes.items()
        )
        or (
            not local
            and (
                not original.registered_at <= grounding.created_at < grounding.valid_until
                or grounding.valid_until > original.effective_deadline_at
            )
        )
        or (local and grounding.local_time.to_payload() != original.local_time.to_payload())
    ):
        raise ValueError("grounded effect original/source/version/policy binding mismatch")
    return _bound_effect_conditions(requirement, step)


def registered_collection_effect_conditions(original, grounding) -> tuple[ConditionSpec, ...]:
    """按新采集来源实例化原效果模板，不删除条件或授予执行权限。"""
    from cloud_edge_robot_arm.vision.owner_registration import RegisteredCollectionStepBinding

    if (
        type(original) is not VisualOriginalPlan
        or type(grounding) is not RegisteredCollectionStepBinding
    ):
        raise ValueError("concrete registered collection source binding required")
    original = freeze_original_visual_plan(**original.freeze_inputs())
    from cloud_edge_robot_arm.vision.owner_registration import _registered_requirement_family

    for requirement in original.requirements.values():
        _registered_requirement_family(requirement, v2=False)
    grounding = RegisteredCollectionStepBinding.from_payload(grounding.to_payload())
    payload = grounding.prepared.to_payload()
    step = grounding.grounded_step
    requirement = original.requirements.get(step.step_id)
    if (
        requirement is None
        or payload["original_plan_hash"] != original.digest()
        or payload["current_identity"] != original.identity.to_payload()
        or (payload["plan_version"], payload["command_seq"])
        != (original.contract.plan_version, original.contract.command_seq)
        or payload["original_requirements"] != requirement.to_payload()
        or any(
            original.source_hashes.get(k) != v
            for k, v in payload["grounding_source_hashes"].items()
        )
        or not original.registered_at
        <= datetime.fromisoformat(payload["created_at"])
        < grounding.valid_until
        <= original.effective_deadline_at
    ):
        raise ValueError("registered collection effect original/source binding mismatch")
    return _bound_effect_conditions(requirement, step)


def _bound_effect_conditions(requirement, step) -> tuple[ConditionSpec, ...]:
    """共用已绑定步骤的TCP模板算法，不决定来源或时效资格。"""
    result = []
    for condition in requirement.postconditions:
        if condition.name != "tcp_at_resolved_target":
            result.append(_condition(condition))
            continue
        if condition.tolerances.get(
            "target_reference"
        ) != "grounded_step.parameters.target_pose" or any(
            f"target_{axis}" in condition.tolerances for axis in "xyz"
        ):
            raise ValueError("registered original TCP template required")
        pose = step.parameters.get("target_pose")
        if not isinstance(pose, dict) or set(pose) != {"x", "y", "z"}:
            raise ValueError("exact bound target position required")
        coordinates = {}
        for axis in "xyz":
            value = pose[axis]
            if type(value) not in {int, float}:
                raise ValueError("bound target coordinates require strict finite numbers")
            try:
                coordinate = float(value)
            except OverflowError as error:
                raise ValueError("bound target coordinate exceeds finite range") from error
            if not math.isfinite(coordinate):
                raise ValueError("bound target coordinate nonfinite")
            coordinates[f"target_{axis}"] = coordinate
        result.append(
            ConditionSpec(
                condition.name,
                condition.target_id,
                _freeze({**condition.tolerances, **coordinates}),
                tuple(condition.sensor_requirements),
            )
        )
    return tuple(result)


def grounded_worker_execution_effect_conditions(
    original: VisualOriginalPlan,
    execution_contract: TaskContract,
    *,
    grounding: StepGroundingBinding,
    step_id: str,
) -> tuple[ConditionSpec, ...]:
    """Use the complete typed execution payload only after exact receipt binding.

    This pure check does not authorize an action or authenticate a controller.
    The caller must join the receipt to its current durable checkpoint and, for
    historical effects, to the typed completion of the original attempt.
    """
    contract = TaskContract.model_validate_json(_model_json(execution_contract, TaskContract))
    # Validate the complete original/source binding before consulting parameters.
    grounded_worker_effect_conditions(original, grounding)
    if grounding.grounded_step.step_id != step_id:
        raise ValueError("effect receipt step differs from full execution payload")
    expected = original.contract.model_dump(mode="json")
    expected["steps"] = [
        grounding.grounded_step.model_dump(mode="json") if s["step_id"] == step_id else s
        for s in expected["steps"]
    ]
    if contract.model_dump(mode="json") != expected:
        raise ValueError("full effect execution payload differs from exact original binding")
    step = next(s for s in contract.steps if s.step_id == step_id)
    from cloud_edge_robot_arm.vision.owner_registration import LocalStepGroundingBinding

    if type(grounding) is LocalStepGroundingBinding:
        return grounded_worker_effect_conditions(original, grounding)
    return grounded_worker_effect_conditions(
        original, replace(grounding, _grounded_step_json=step.model_dump_json())
    )


def _registered_original_family_v2(original):
    from cloud_edge_robot_arm.vision.owner_registration import _registered_requirement_family

    for index, step in enumerate(original.contract.steps):
        requirement = original.requirements[step.step_id]
        _registered_requirement_family(requirement, v2=True)
        pre = list(dict.fromkeys((*step.preconditions, *_PRE_V2[step.skill])))
        post = list(
            dict.fromkeys(
                (
                    *step.success_conditions,
                    *_POST[step.skill],
                    *(
                        original.contract.completion_criteria
                        if index == len(original.contract.steps) - 1
                        else ()
                    ),
                )
            )
        )
        if [c.name for c in requirement.preconditions] != pre or [
            c.name for c in requirement.postconditions
        ] != post:
            raise ValueError("v2 original requirement registry differs")
        for condition in requirement.postconditions:
            expected = (
                "EXPLICIT_SUCCESS"
                if condition.name in step.success_conditions
                else "EXPLICIT_COMPLETION"
                if index == len(original.contract.steps) - 1
                and condition.name in original.contract.completion_criteria
                else "DEFAULT_POSTCONDITION"
            )
            if condition.tolerances.get("requirement_origin") != expected:
                raise ValueError("v2 original completion origin differs")


def registered_collection_effect_conditions_v2(original, grounding) -> tuple[ConditionSpec, ...]:
    """按新采集来源实例化原效果模板，不删除条件或授予执行权限。"""
    from cloud_edge_robot_arm.vision.owner_registration import RegisteredCollectionStepBindingV2

    if (
        type(original) is not VisualOriginalPlan
        or type(grounding) is not RegisteredCollectionStepBindingV2
    ):
        raise ValueError("concrete registered collection source binding required")
    original = freeze_original_visual_plan(**original.freeze_inputs())
    _registered_original_family_v2(original)
    grounding = RegisteredCollectionStepBindingV2.from_payload(grounding.to_payload())
    payload = grounding.prepared.to_payload()
    step = grounding.grounded_step
    requirement = original.requirements.get(step.step_id)
    if (
        requirement is None
        or payload["original_plan_hash"] != original.digest()
        or payload["current_identity"] != original.identity.to_payload()
        or (payload["plan_version"], payload["command_seq"])
        != (original.contract.plan_version, original.contract.command_seq)
        or payload["original_requirements"] != requirement.to_payload()
        or any(
            original.source_hashes.get(k) != v
            for k, v in payload["grounding_source_hashes"].items()
        )
        or not original.registered_at
        <= datetime.fromisoformat(payload["created_at"])
        < grounding.valid_until
        <= original.effective_deadline_at
    ):
        raise ValueError("registered collection effect original/source binding mismatch")
    return _bound_effect_conditions(requirement, step)
