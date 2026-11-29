"""Read native owner-thread times without starting a worker or rendering."""
import hashlib
import json
from pathlib import Path
from statistics import median

plan = json.loads(Path(__file__).with_name("plan.json").read_bytes())
for name, digest in plan["input_sha256"].items():
    assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == digest, name

rows = {}
for run in plan["runs"]:
    root = Path("cache/research/raw") / f"20261129-b0-{run}-01"
    clock, timing, hover = [
        json.loads((root / name).read_bytes())
        for name in ("clock.json", "native-timing.json", "hover.json")
    ]
    commands = clock["commands"]
    assert len(commands) == 157 and all(c["accepted"] for c in commands)
    assert [c["type"] for c in commands] == ["joint_target"] * 156 + ["hold_current_joints"]
    steps = [c["physics_step"] for c in commands]
    assert steps == list(range(hover["started"], hover["end"] + 1, 5))
    assert hover["end"] - hover["started"] == 780
    spans = [s for s in timing["spans"] if s["label"] == "backend_command"]
    assert len(spans) == len(commands)
    start, end = (clock["step_window"][k] for k in ("start_ns", "end_ns"))
    assert start <= spans[0]["start_ns"] and spans[-1]["end_ns"] <= end
    assert all(a["start_ns"] <= a["end_ns"] <= b["start_ns"]
               for a, b in zip(spans, spans[1:]))
    ticks = [s["start_ns"] for s in timing["spans"] if s["label"] == "mj_step"]
    times = [s["start_ns"] for s in spans]
    assert len(ticks) == 780 and all(
        sum(a <= t < b for t in ticks) == 5 for a, b in zip(times, times[1:])
    )
    durations = [b - a for a, b in zip(times, times[1:])]
    outside = times[0] - start + end - times[-1]
    assert sum(durations) + outside == end - start
    middle = median(durations)
    rows[run] = {
        "observed_ns": end-start, "outside_ns": outside,
        "observed_min_cycle_ns": min(durations), "median_cycle_ns": middle,
        "mean_cycle_budget_ns": (5_000_000_000-outside)/len(durations),
        "all_cycles_at_observed_min_ns": outside+len(durations)*min(durations),
        "above_median_capped_total_ns": outside+sum(min(t, middle) for t in durations),
    }
print(json.dumps(rows, indent=2, sort_keys=True))
