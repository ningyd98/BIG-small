"""Management overlay for the immutable issued borrowed-owner implementation."""
from contextlib import contextmanager
from pathlib import Path
import json

from cloud_edge_robot_arm.research import native_collection_application as collection
from scripts.graduation import g1_training_borrowed_owner as original


class _RegisteredOwner:
    def __init__(self, prepared, borrowed):
        self._prepared = prepared
        self._borrowed = borrowed

    def current(self):
        self._prepared.verify_job(self._borrowed.job)
        return self._borrowed.current()

    @property
    def lease(self):
        return self.current()

    def __getattr__(self, name):
        if name not in {"repo", "worker", "begin", "job", "backend", "robot", "executor", "transition"}:
            raise AttributeError(name)
        return getattr(self._borrowed, name)



def verify_owner_runtime(prepared):
    original.require(original.collection is collection and
                     Path(original.vision.__file__).resolve().is_relative_to(prepared.handoff.runtime_root)
                     and Path(collection.__file__).resolve().is_relative_to(prepared.handoff.runtime_root),
                     "foreign runtime")


@contextmanager
def borrow_registered_owner(prepared, app, *, issuer_template, placement_registration):
    live = collection._live(app)
    prepared.verify_job(live.repository.get_job(live.job_id))
    # The immutable historical factory compares its pre-native serializer digests;
    # reuse its full resource/lease lifecycle after checking the native representation.
    from cloud_edge_robot_arm.research.training_contract_digests import bind_commitments
    job = live.repository.get_job(live.job_id)
    ctx = original.resolve_task_context(prepared.handoff, issuer_template=issuer_template,
                                       placement_registration=placement_registration)
    commitments = bind_commitments(prepared.job_protocol_bytes, job.manifest_id,
                                   prepared.handoff.allocation_bytes, app.protocol)
    original.require(live.startup_resources is not None and
                     live.startup_resources.commitments == commitments and
                     (ctx["role_digest"], ctx["issued_case_digest"]) ==
                     (commitments.issued_role, commitments.issued_assignment),
                     "registered startup digest sources differ")
    verify_owner_runtime(prepared)
    original.require(live.worker_origin and live.job_id and live.original is not None, "no native job contract")
    commitments.check_original(live.original)
    original.require(live.original.identity.task_id == ctx["task_id"]
                     and live.original.identity.plan_id == ctx["plan_id"]
                     and [step.skill.value for step in live.original.contract.steps] == (ctx["visual_stages_in_order"][:2] if prepared.measurement_sha256 else ctx["visual_stages_in_order"])
                     and live.original.contract == prepared.compile_task(live.issued_at, live.original.task_deadline_at),
                     "native signed role or task contract differs")
    borrowed = object.__new__(original.BorrowedVisionOwner)
    borrowed._references = (live.worker, live.repository, live.backend, live.robot, live.executor, live.original)
    borrowed._app, borrowed._live = app, live
    borrowed._doc = json.loads(prepared.handoff.allocation_bytes)
    borrowed._checksum = commitments.allocation_sha256
    try:
        view = _RegisteredOwner(prepared, borrowed)
        view.current()
        yield view
    finally:
        borrowed.close()
