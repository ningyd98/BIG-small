"""Pre-registered authority to install source-only capture on one Workbench job."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from cloud_edge_robot_arm.experiments.reproducibility import stable_hash
from cloud_edge_robot_arm.simulation_runtime.models import RuntimeJobStatus, SimulationJobRecord
from cloud_edge_robot_arm.simulation_workbench.models import (
    RAW_GRAPH_NONCE_PARAMETER,
    RAW_GRAPH_VERSION_PARAMETER,
    ExperimentDraft,
    workbench_raw_graph_nonce,
)

WORKBENCH_V4_SOURCE_PATHS = frozenset(
    {
        "src/cloud_edge_robot_arm/research/workbench_v4_admission.py",
        "src/cloud_edge_robot_arm/research/workbench_v4_terminal.py",
        "src/cloud_edge_robot_arm/simulation_runtime/worker.py",
        "src/cloud_edge_robot_arm/simulation_runtime/service.py",
        "src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py",
        "src/cloud_edge_robot_arm/simulation_workbench/models.py",
        "src/cloud_edge_robot_arm/repositories/event_autonomy/sqlite.py",
        "src/cloud_edge_robot_arm/vision/operational_windows.py",
    }
)


def workbench_v4_declared(job: SimulationJobRecord) -> bool:
    normalized = job.manifest.get("normalized_config")
    sources = [job.draft.get("parameter_overrides")]
    if isinstance(normalized, dict):
        sources.append(normalized.get("parameter_overrides"))
    return any(
        isinstance(section, dict)
        and (RAW_GRAPH_NONCE_PARAMETER in section or RAW_GRAPH_VERSION_PARAMETER in section)
        for section in sources
    )


@dataclass(frozen=True, slots=True)
class WorkbenchV4SourceAdmission:
    """Supervisor-owned expectation kept outside the Workbench request payload."""

    nonce: str
    job_id: str
    run_id: str
    seed: int
    source_commit: str
    source_tree_hash: str
    role_bundle_sha256: str
    reproducibility_hash: str

    @property
    def generation_sha256(self) -> str:
        return stable_hash(
            {
                "source_commit": self.source_commit,
                "source_tree_hash": self.source_tree_hash,
            }
        )

    @classmethod
    def from_queued_job(
        cls,
        job: SimulationJobRecord,
        *,
        nonce: str,
        source_commit: str,
        seed: int,
        role_bundle_sha256: str,
    ) -> WorkbenchV4SourceAdmission:
        if job.status != RuntimeJobStatus.QUEUED or job.attempt != 0 or job.lease_id:
            raise ValueError("raw graph requires one originally queued and unleased job")
        if not (
            re.fullmatch(r"[0-9a-f]{40}", source_commit)
            and re.fullmatch(r"[0-9a-f]{64}", role_bundle_sha256)
            and re.fullmatch(r"[0-9a-f]{64}", job.source_tree_hash)
        ):
            raise ValueError("raw graph requires exact generation and role fingerprints")
        admission = cls(
            nonce,
            job.job_id,
            job.run_id,
            seed,
            source_commit,
            job.source_tree_hash,
            role_bundle_sha256,
            job.reproducibility_hash,
        )
        admission.validate_job(job)
        return admission

    def validate_job(self, job: SimulationJobRecord) -> None:
        draft = ExperimentDraft.model_validate(job.draft)
        source: dict[str, Any] = {
            "normalized_config": job.draft,
            "source_commit": self.source_commit,
            "source_tree_hash": self.source_tree_hash,
        }
        if (
            workbench_raw_graph_nonce(draft.parameter_overrides) != self.nonce
            or draft.seeds != [self.seed]
            or (job.job_id, job.run_id, job.seed) != (self.job_id, self.run_id, self.seed)
            or (job.backend, job.scenario_id, job.control_mode)
            != ("MUJOCO", "S01_NORMAL_STATIC", "PCSC")
            or job.max_attempts != 1
            or job.timeout_seconds != 120
            or job.batch_id
            or job.source_commit != self.source_commit
            or job.source_tree_hash != self.source_tree_hash
            or job.manifest.get("schema_version") != "phase11.simulation.v1"
            or job.manifest.get("run_count") != 1
            or any(job.manifest.get(name) != value for name, value in source.items())
            or stable_hash(source) != self.reproducibility_hash
            or job.reproducibility_hash != self.reproducibility_hash
            or job.manifest.get("reproducibility_hash") != self.reproducibility_hash
            or job.manifest_id != "manifest-" + self.reproducibility_hash[:12]
            or job.manifest.get("manifest_id") != job.manifest_id
        ):
            raise ValueError("raw graph job differs from its original Workbench registration")

    def validate_active_job(
        self, job: SimulationJobRecord, *, lease_id: str, worker_id: str
    ) -> None:
        self.validate_job(job)
        if (
            job.status != RuntimeJobStatus.RUNNING
            or job.attempt != 1
            or job.cancel_requested
            or not lease_id
            or job.lease_id != lease_id
            or job.worker_id != worker_id
        ):
            raise ValueError("raw graph requires the first live Workbench attempt and exact lease")
