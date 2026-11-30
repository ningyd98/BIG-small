"""Management overlay for the immutable issued borrowed-owner implementation."""
from contextlib import contextmanager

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



@contextmanager
def borrow_registered_owner(prepared, app, *, issuer_template, placement_registration):
    live = collection._live(app)
    prepared.verify_job(live.repository.get_job(live.job_id))
    with original.borrow_visual_owner(prepared.handoff, app, issuer_template=issuer_template,
                                      placement_registration=placement_registration) as borrowed:
        view = _RegisteredOwner(prepared, borrowed)
        view.current()
        yield view
