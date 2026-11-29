"""Reconcile sampled native monitor calls and rank concrete costs."""
import hashlib
import json
from pathlib import Path
from statistics import median

here = Path(__file__).resolve().parent
root = Path(json.loads((here / "plan.json").read_bytes())["private_output"])
raw = (root / "monitor-profile.json").read_bytes()
profile = json.loads(raw)
hover = json.loads((root / "hover.json").read_bytes())
ticks = profile["ticks"]
assert [t for t, _, _ in ticks] == list(range(hover["started"] + 1, hover["end"] + 1))
assert [sampled for _, sampled, _ in ticks] == [i % 32 == 0 and i < 800 for i in range(len(ticks))]
rows = profile["rows"]
roots = [r for r in rows if r["fn"][2] == "monitor_physics_state"]
groups = {}
for flag in (False, True):
    ns = [n for _, s, n in ticks if s == flag]
    groups[str(flag)] = dict(count=len(ns), sum_s=sum(ns)/1e9, median_ms=median(ns)/1e6)
exits, = (r for r in rows if r["fn"][2] == "<method 'disable' of '_lsprof.Profiler' objects>")
assert exits["calls"] == groups["True"]["count"]
root_calls = sum(r["calls"] for r in roots)
def rank(metric):
    return [{k: r[k] for k in ("fn", "calls", "own_s", "cumulative_s")}
            for r in sorted(rows, key=lambda r:r[metric], reverse=True)[:25]]
print(json.dumps(dict(raw_sha256=hashlib.sha256(raw).hexdigest(), groups=groups, root_profile_calls=root_calls,
                      by_self=rank("own_s"), by_cumulative=rank("cumulative_s")), indent=2))
