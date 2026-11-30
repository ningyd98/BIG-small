"""Run only the lease/attempt portion of a development job on a test allocation."""
import hashlib
import json
from contextlib import contextmanager
from dataclasses import replace

from scripts.graduation.g1_training_startup_transaction import prepare_training_target


def prepare_software_target(repo, **identity):
    target = prepare_training_target(repo, **identity)
    folder = repo / "experiments/results/g1-training-unified-runtime-20261130/startup-protocols"
    data = (folder / identity["label"] / identity["case"] / "protocol.json").read_bytes()
    protocol = json.loads(data)
    if (hashlib.sha256(data).hexdigest() != target.protocol_sha256
            or protocol["role"]["type"] != "registered development intentions"
            or protocol["action_scope"] != "APPROACH"):
        raise ValueError("training protocol role or action scope invalid")
    digest = hashlib.sha256(("software-test:" + target.protocol_sha256).encode()).hexdigest()
    return replace(target, run_id="software-test:" + target.run_id,
                   scene_id="software-test:" + target.scene_id, protocol_sha256=digest)


@contextmanager
def software_attempt(target, worker, job_id):
    repository = worker.repository
    job = repository.get_job(job_id)
    if job.batch_id != "g1-software-only" or job.control_mode != "TEST_APPROACH_LEASE":
        raise ValueError("requires isolated software test job")
    lease = worker.acquire_pre_attempt_lease(**target.worker_target(job))
    if lease is None:
        raise ValueError("test job unavailable")
    owner = dict(worker_id=worker.worker_id, lease_id=lease.lease_id)
    try:
        attempt = repository.open_software_attempt(job_id, run_id=target.run_id,
            protocol_digest=target.protocol_sha256, **owner)
    except BaseException:
        repository.close_pre_attempt_lease(job_id, **owner)
        raise
    try:
        yield attempt, repository.get_job(job_id)
    finally:
        repository.close_software_attempt(job_id, **owner)
