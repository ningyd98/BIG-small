"""Verify sealed branch results in a fresh process without loading the simulator."""
import hashlib
import json
import math
from pathlib import Path

here = Path(__file__).resolve().parent
plan = json.loads((here / "plan.json").read_bytes())
archive = Path(plan["private_output"])
receipt = json.loads((archive / "receipt.json").read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source(basename):
    path, = [Path(key) for key in plan["input_sha256"] if key.endswith("/" + basename)]
    return json.loads(path.read_bytes())


for name, expected in plan["input_sha256"].items():
    assert digest(Path(name)) == expected, name
for name, key in ((archive / "branches.jsonl", "branches_sha256"),
                  (archive / "stage_check.so", "library_sha256"),
                  (here / "enumerate.py", "driver_sha256"),
                  (here / "stage_check.c", "c_source_sha256")):
    assert digest(name) == receipt[key], name
assert not (archive / "failure.json").exists()
rows = [json.loads(line) for line in (archive / "branches.jsonl").read_bytes().splitlines()]
assert len(rows) == receipt["cases"] == plan["limits"]["branches"] == 1201
for delay, row in enumerate(rows):
    assert row["delay"] == delay and row["end_step"] == 1320 + delay
    assert row["checked_stages"] == 4800 and 0 < row["skill_steps"] <= 1200
    assert math.isfinite(row["min_gap_m"]) and row["min_gap_m"] > 0
    assert math.isfinite(row["position_error_m"]) and row["position_error_m"] >= 0
    assert len(bytes.fromhex(row["start_sha256"])) == 32
assert len({row["start_sha256"] for row in rows}) == len(rows)
delayed = source("delayed.public.json")
for row, skill in [(rows[0], source("window.public.json")["skill"]),
                   (rows[-1], delayed["skill_details"])]:
    assert row["skill_steps"] == skill["physics_steps"]
    assert row["position_error_m"] == skill["position_error_m"]
clock = source("clock.public.json")
wait = sum(clock["wait_batches"])
assert 120 + wait == clock["final_step"]
worst = max(rows, key=lambda row: row["position_error_m"])
closest = min(rows, key=lambda row: row["min_gap_m"])
optical = source("bound.public.json")
print(json.dumps({
    "receipt_sha256": digest(archive / "receipt.json"),
    "branches_sha256": receipt["branches_sha256"],
    "branches": len(rows), "unique_start_states": len(rows),
    "branch_native_ticks": len(rows) * 1200,
    "checked_stages": sum(row["checked_stages"] for row in rows),
    "skill_ticks_range": [min(row["skill_steps"] for row in rows),
                         max(row["skill_steps"] for row in rows)],
    "minimum_gap_m": closest["min_gap_m"], "first_minimum_gap_delay": closest["delay"],
    "max_terminal_tcp_error_m": worst["position_error_m"], "first_max_error_delay": worst["delay"],
    "reference_stage_peak_center_speed_m_s": delayed["overall"]["max_stage_linear_speed_m_s"],
    "optical_plus_terminal_error_m": optical["conditional_target_error_upper_m"] + worst["position_error_m"],
    "prior_wait_tick_count_only": wait, "corresponding_offline_branch": rows[wait],
    "prior_online_gate": clock["gate"], "formal_trials": 0
}, indent=2, allow_nan=False))
