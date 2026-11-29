"""Exercise the registered wrapper with the actual shield before any worker exists."""
import ast
from contextlib import ExitStack
from functools import wraps
import json
from pathlib import Path
from threading import get_ident
from time import monotonic_ns
from types import SimpleNamespace
from unittest.mock import patch
from cloud_edge_robot_arm.edge.safety.shield import SafetyShield
from tests.test_phase3_safety_shield import _base_context

here = Path(__file__).resolve().parent
tree = ast.parse((here/"probe.py").read_text())
node, = [n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="install_boundary_timers"]
exec(compile(ast.Module([node],[]),str(here/"probe.py"),"exec"))
shield = SafetyShield()
episode = SimpleNamespace(shield=shield)
for name in ("check_active","validate_role_boundary","require_native_action_evidence","refresh_worker_grounding",
             "worker_dispatch_guard","recapture","apply_supervision"):
    setattr(episode,name,lambda: None)
owner_thread=get_ident()
hover={"active":False,"started":None}
step_window, boundary_spans = {}, []
ctx=_base_context(step_started_at=10.0,monotonic_now=10.1)
post_ctx=ctx.model_copy(update={"monotonic_now":30.0})
expected=(shield.pre_check(ctx), shield.post_check(post_ctx))
with ExitStack() as stack:
    install_boundary_timers(stack,episode)
    assert shield.pre_check(ctx)==expected[0]
    episode.check_active()
    assert shield.post_check(post_ctx)==expected[1]
assert step_window=={"start_ns":10000000000,"end_ns":30000000000}
assert len(boundary_spans)==1
print(json.dumps(dict(original_evaluations_equal=True,measured_ns=step_window,probe_calls=len(boundary_spans))))
