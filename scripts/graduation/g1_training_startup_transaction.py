"""Bind an issued training slot to a worker target, before any job or lease mutation."""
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

    def worker_target(self, job):
        if (job.run_id, job.scenario_id, job.seed, job.backend, job.reproducibility_hash) != (
            self.run_id, self.scene_id, self.seed, "MUJOCO", self.protocol_sha256
        ):
            raise ValueError("registered startup job identity differs")
        return dict(job_id=job.job_id, run_id=self.run_id, reproducibility_hash=self.protocol_sha256)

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


def prepare_training_target(repo, **identity):
    prepared = from_training_startup(repo, **identity)
    fixed = json.loads(prepared.protocol_bytes)["fixed"]
    return TrainingStartupTarget(fixed["run_id"], fixed["scene_id"], fixed["seed"],
                                 identity["protocol_sha"], fixed["task_id"], fixed["plan_id"])
