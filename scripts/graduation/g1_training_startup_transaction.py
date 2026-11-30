"""Bind an issued training slot to a worker target, before any job or lease mutation."""
import hashlib
import json
from contextlib import contextmanager
from dataclasses import dataclass

from scripts.graduation.g1_training_task_factory import from_training_startup


@dataclass(frozen=True)
class TrainingStartupTarget:
    run_id: str
    scene_id: str
    seed: int
    protocol_sha256: str
    task_id: str
    plan_id: str

    allocation_sha256: str

    def worker_target(self, job):
        if (job.run_id, job.scenario_id, job.seed, job.backend, job.reproducibility_hash, job.manifest_id) != (
            self.run_id, self.scene_id, self.seed, "MUJOCO", self.allocation_sha256, self.protocol_sha256
        ):
            raise ValueError("registered startup job identity differs")
        return dict(job_id=job.job_id, run_id=self.run_id, reproducibility_hash=self.allocation_sha256, manifest_id=self.protocol_sha256)

    @contextmanager
    def lease_existing_job(self, worker, job_id):
        """Caller supplies an already authorized database/job; this scope never starts it."""
        repository = worker.repository
        job = repository.get_job(job_id)
        lease = worker.acquire_pre_attempt_lease(**self.worker_target(job))
        if lease is None:
            raise ValueError("registered job unavailable for initial lease")
        try:
            repository.heartbeat_lease(lease.lease_id, lease_ttl_seconds=worker.lease_ttl_seconds)
            yield lease
        finally:
            repository.close_pre_attempt_lease(job_id, worker_id=worker.worker_id, lease_id=lease.lease_id)


def target_from_prepared(prepared):
    job_bytes = prepared.job_protocol_bytes
    protocol = json.loads(job_bytes)
    checksum = hashlib.sha256(job_bytes).hexdigest()
    if prepared.execution_protocol_bytes is not None and (
            protocol["schema"] != "g1.training.measurement-execution-request.v1"
            or protocol["optical_protocol_sha256"] != hashlib.sha256(prepared.protocol_bytes).hexdigest()
            or protocol["optical_measurement_sha256"] != prepared.measurement_sha256):
        raise ValueError("prospective job protocol does not bind compiled optical task")
    allocation_sha = hashlib.sha256(prepared.handoff.allocation_bytes).hexdigest()
    fixed = protocol["fixed"]
    if (prepared.protocol_path.read_bytes() != prepared.protocol_bytes
            or prepared.handoff.allocation_path.read_bytes() != prepared.handoff.allocation_bytes
            or protocol["allocation_sha256"] != allocation_sha
            or protocol["batch_sha256"] != prepared.handoff.batch_sha256
            or protocol["registration_sha256"] != prepared.handoff.registration_sha256):
        raise ValueError("startup parent allocation differs")
    return TrainingStartupTarget(fixed["run_id"], fixed["scene_id"], fixed["seed"],
                                 checksum, fixed["task_id"], fixed["plan_id"], allocation_sha)


def prepare_training_target(repo, **identity):
    return target_from_prepared(from_training_startup(repo, **identity))
