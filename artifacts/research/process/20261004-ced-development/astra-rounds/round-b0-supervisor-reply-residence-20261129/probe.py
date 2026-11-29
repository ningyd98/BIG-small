"""Observe response lifecycle without applying or collecting decisions early."""
import hashlib
import json
from contextlib import ExitStack
from datetime import UTC, datetime
from functools import wraps
from pathlib import Path
from threading import Lock
from time import monotonic_ns
from unittest.mock import patch

from cloud_edge_robot_arm.research.supervision import PeriodicSupervision
from cloud_edge_robot_arm.vision.execution import _VisualEpisode
from cloud_edge_robot_arm.vision.worker_runtime import VisualWorkerRuntime

here = Path(__file__).resolve().parent
plan = json.loads((here / "plan.json").read_bytes())
out = Path(plan["private_output"])
assert not out.exists()
events = []
lock = Lock()


def record(name, oid, outcome=None):
    with lock:
        events.append(dict(event=name, observation_id=oid, outcome=outcome,
                           ns=monotonic_ns(), utc=datetime.now(UTC).isoformat()))


def observe(method):
    @wraps(method)
    def measured(self, frame, *args, **kwargs):
        oid = frame.observation.observation_id
        record(method.__name__ + ".enter", oid)
        try:
            result = method(self, frame, *args, **kwargs)
        except Exception as error:
            record(method.__name__ + ".error", oid, type(error).__name__)
            raise
        record(method.__name__ + ".return", oid, result if type(result) is str else None)
        return result
    return measured


original_poll = PeriodicSupervision.poll


def poll(self, *, atomic_action_active):
    replies = original_poll(self, atomic_action_active=atomic_action_active)
    for reply in replies:
        if isinstance(reply, dict):
            record("poll.delivery", reply.get("observation_id"), atomic_action_active)
    return replies


driver, = (Path(n) for n in plan["evidence_sha256"]
           if n.endswith("round-b0-source-frame-encoder-20261129/probe.py"))
code = driver.read_bytes()
assert hashlib.sha256(code).hexdigest() == plan["evidence_sha256"][str(driver)]
with ExitStack() as stack:
    stack.enter_context(patch.object(PeriodicSupervision, "poll", poll))
    for cls, name in [(_VisualEpisode, "supervise_frame"),
                      (VisualWorkerRuntime, "classify_supervision_reply"),
                      (VisualWorkerRuntime, "complete_supervision_plan")]:
        stack.enter_context(patch.object(cls, name, observe(getattr(cls, name))))
    try:
        exec(compile(code, str(driver), "exec"), dict(__file__=__file__, __name__="__main__"))
    finally:
        if out.is_dir():
            with (out / "reply-times.json").open("x") as stream:
                json.dump(events, stream, indent=2)
