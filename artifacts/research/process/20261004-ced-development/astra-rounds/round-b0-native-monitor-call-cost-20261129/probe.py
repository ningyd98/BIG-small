"""Sample the original native monitor's synchronous call tree, on its owner thread."""
import cProfile
import hashlib
import json
import pstats
from functools import wraps
from pathlib import Path
from time import monotonic_ns
from unittest.mock import patch

from cloud_edge_robot_arm.vision.execution import _VisualEpisode

here = Path(__file__).resolve().parent
plan = json.loads((here / "plan.json").read_bytes())
out = Path(plan["private_output"])
assert not out.exists()
parent, = (Path(n) for n in plan["evidence_sha256"] if n.endswith("round-b0-ready-reply-first-20261129/probe.py"))
code = parent.read_bytes()
assert hashlib.sha256(code).hexdigest() == plan["evidence_sha256"][str(parent)]
original = _VisualEpisode.monitor_physics_state
profile = cProfile.Profile()
ticks = []


@wraps(original)
def measured(self):
    if not self.backend._command_records:
        return original(self)
    tick = self.backend.total_physics_steps
    sampled = len(ticks) % 32 == 0 and len(ticks) < 800
    start = monotonic_ns()
    try:
        return profile.runcall(original, self) if sampled else original(self)
    finally:
        ticks.append([tick, sampled, monotonic_ns() - start])


def name(key):
    filename, line, function = key
    return [filename, line, function]


with patch.object(_VisualEpisode, "monitor_physics_state", measured):
    try:
        exec(compile(code, str(parent), "exec"), dict(__file__=__file__, __name__="__main__"))
    finally:
        if out.is_dir():
            rows = []
            for key, (cc, nc, own, total, callers) in pstats.Stats(profile).stats.items():
                rows.append(dict(fn=name(key), calls=nc, own_s=own, cumulative_s=total,
                                 callers=[dict(fn=name(caller), counts=counts)
                                          for caller, counts in callers.items()]))
            with (out / "monitor-profile.json").open("x") as stream:
                json.dump(dict(ticks=ticks, rows=rows), stream)
