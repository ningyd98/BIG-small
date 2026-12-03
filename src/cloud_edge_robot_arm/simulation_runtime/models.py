"""仿真运行时持久化模型。

dataclass 模型用于 repository 内部读写，Pydantic 模型用于 API 响应。
这些模型只表达仿真任务状态，不承载真实控制器连接信息。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field

from cloud_edge_robot_arm.simulation_workbench.models import PublicationStatusView


@dataclass(frozen=True)
class PublicationSummary:
    """Detached archival status; immutable values never carry execution authority."""

    recorded_sql_status: str
    confirmation_state: str
    accepted: bool = False
    operation_id: str | None = None
    attempt: int | None = None
    epoch: str | None = None
    generation: int | None = None
    job_receipt_hash: str | None = None
    event_receipt_hash: str | None = None
    artifact_manifest_sha256: str | None = None
    confirmed_artifact_paths: tuple[tuple[str, str], ...] = ()
    historical_artifact_paths: tuple[tuple[str, str], ...] = ()
    reasons: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name in ("confirmed_artifact_paths", "historical_artifact_paths"):
            object.__setattr__(self, name, tuple(tuple(pair) for pair in getattr(self, name)))
        object.__setattr__(self, "reasons", tuple(self.reasons))
        PublicationStatusView.model_validate(self.to_payload())

    def to_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "simulation.publication-status.v1",
            "recorded_sql_status": self.recorded_sql_status,
            "confirmation_state": self.confirmation_state,
            "accepted": self.accepted,
            "operation_id": self.operation_id,
            "attempt": self.attempt,
            "epoch": self.epoch,
            "generation": self.generation,
            "job_receipt_hash": self.job_receipt_hash,
            "event_receipt_hash": self.event_receipt_hash,
            "artifact_manifest_sha256": self.artifact_manifest_sha256,
            "confirmed_artifact_paths": dict(self.confirmed_artifact_paths),
            "historical_artifact_paths": dict(self.historical_artifact_paths),
            "reasons": list(self.reasons),
        }


class RuntimeJobStatus(StrEnum):
    """Phase 11.1 统一 job 状态枚举。"""

    CREATED = "CREATED"
    QUEUED = "QUEUED"
    VALIDATING = "VALIDATING"
    LEASED = "LEASED"
    STARTING = "STARTING"
    RUNNING = "RUNNING"
    CANCEL_REQUESTED = "CANCEL_REQUESTED"
    CANCELLING = "CANCELLING"
    FINALIZING = "FINALIZING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    TIMED_OUT = "TIMED_OUT"
    BLOCKED_BY_ENV = "BLOCKED_BY_ENV"
    INTERRUPTED = "INTERRUPTED"
    RECOVERY_PENDING = "RECOVERY_PENDING"


TERMINAL_STATUSES = {
    RuntimeJobStatus.SUCCEEDED,
    RuntimeJobStatus.FAILED,
    RuntimeJobStatus.CANCELLED,
    RuntimeJobStatus.TIMED_OUT,
    RuntimeJobStatus.BLOCKED_BY_ENV,
}


@dataclass(frozen=True)
class SimulationJobRecord:
    """持久化 job 主记录。

    artifact_root 必须是仓库相对路径，不能保存本机绝对路径或敏感配置。
    """

    job_id: str
    run_id: str
    batch_id: str
    backend: str
    scenario_id: str
    control_mode: str
    seed: int
    manifest_id: str
    reproducibility_hash: str
    status: RuntimeJobStatus
    draft: dict[str, Any]
    manifest: dict[str, Any]
    attempt: int = 0
    max_attempts: int = 1
    priority: int = 0
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    queued_at: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    timeout_seconds: int = 300
    cancel_requested: bool = False
    worker_id: str = ""
    lease_id: str = ""
    lease_expires_at: datetime | None = None
    blocker_codes: list[str] = field(default_factory=list)
    error_code: str = ""
    error_message: str = ""
    artifact_root: str = ""
    artifact_paths: dict[str, str] = field(default_factory=dict)
    provenance: dict[str, Any] = field(default_factory=dict)
    source_commit: str = ""
    source_tree_hash: str = ""


@dataclass(frozen=True)
class SimulationJobEvent:
    event_id: str
    job_id: str
    run_id: str
    sequence: int
    stream_sequence: int
    event_type: str
    previous_status: str = ""
    next_status: str = ""
    reason_code: str = ""
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))
    source: str = "simulation_runtime"
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class SimulationJobLease:
    lease_id: str
    job_id: str
    worker_id: str
    acquired_at: datetime
    expires_at: datetime
    heartbeat_at: datetime
    released_at: datetime | None = None


@dataclass(frozen=True)
class SimulationJobAttempt:
    job_id: str
    run_id: str
    attempt: int
    worker_id: str
    started_at: datetime
    ended_at: datetime | None
    result: str
    error: str
    artifact_paths: dict[str, str]


@dataclass(frozen=True)
class SimulationBatchRecord:
    batch_id: str
    manifest: dict[str, Any]
    run_ids: list[str]
    total: int
    created_at: datetime
    completed_at: datetime | None = None


class RuntimeHealthResponse(BaseModel):
    status: str = "READY"
    database: str = "sqlite"
    queued: int = Field(ge=0)
    running: int = Field(ge=0)
    workers: int = Field(ge=0)
    real_controller_contacted: bool = False
    hardware_motion_observed: bool = False
    hardware_write_operations: list[str] = Field(default_factory=list)


class WorkerStatusView(BaseModel):
    worker_id: str
    backend: str
    status: str
    active_job_id: str = ""
    lease_id: str = ""
    heartbeat_at: datetime | None = None


class WorkerListResponse(BaseModel):
    workers: list[WorkerStatusView]


class QueueStatusResponse(BaseModel):
    queued: int = Field(ge=0)
    running: int = Field(ge=0)
    blocked: int = Field(ge=0)
    max_queued_jobs: int = Field(ge=0)
    max_batch_runs: int = Field(ge=0)


class AttemptView(BaseModel):
    attempt: int
    worker_id: str
    started_at: datetime
    ended_at: datetime | None = None
    result: str
    error: str = ""
    artifact_paths: dict[str, str] = Field(default_factory=dict)
    publication: PublicationStatusView | None = None


class AttemptListResponse(BaseModel):
    attempts: list[AttemptView]


class RecoveryResponse(BaseModel):
    recovered_jobs: list[str] = Field(default_factory=list)
    interrupted_jobs: list[str] = Field(default_factory=list)
    incomplete_artifacts: list[str] = Field(default_factory=list)
    rerun_started: bool = False
