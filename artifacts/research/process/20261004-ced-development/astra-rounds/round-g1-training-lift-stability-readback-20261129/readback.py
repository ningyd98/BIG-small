"""Decompose observed lift samples at the recorded protective stop."""
from collections import Counter
import hashlib
from itertools import groupby
import json
import math
from pathlib import Path

here = Path(__file__).parent
root = Path("experiments/results/g1-complete-cv-repair-20261125/batches/train-full-04")

def sha(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file,"sha256").hexdigest()

def read(path):
    return json.loads(path.read_bytes())

def longest(rows):
    blocks = [list(items) for _,items in groupby(enumerate(rows),lambda pair: pair[1]["step"]-pair[0])]
    if not blocks:
        return dict(samples=0, duration_s=0.0)
    _, group = max(enumerate(blocks), key=lambda entry:len(entry[1]))
    first,last = group[0][1],group[-1][1]
    return dict(samples=len(group), first=first["step"], last=last["step"], duration_s=last["time"]-first["time"])

for name, expected in read(here/"plan.json")["inputs"].items():
    assert sha(Path(name)) == expected, name
batch = read(here.parent/"round-g1-complete-cv-repair-20261125/train-full-04.public.json")
assert sha(root/"allocation.json") == batch["batch_sha256"]
output = {}
for case in batch["cases"]:
    folder = root/case["id"]
    score = read(folder/"independent-score.json")
    result = score["result"]
    instance = folder/"instance"
    receipt = read(instance/"receipt.json")
    assert sha(folder/"attempt.json") == case["attempt_sha256"] == score["attempt_sha256"]
    assert sha(instance/"receipt.json") == case["receipt_sha256"] == score["receipt_sha256"]
    assert sha(instance/"offline-truth.json") == result["truth_sha256"]
    assert sha(instance/"local-clearance.json") == case["local_clearance_sha256"] == score["local_clearance_sha256"]
    truth = read(instance/"offline-truth.json")
    assert receipt["physical_reset"]["episode_id"] == truth["episode"] == result["episode"]
    assert receipt["allocation_sha256"] == truth["allocation_sha256"] == score["allocation_sha256"]
    phase = result["phases"]["LIFT"]
    samples = truth["samples"]
    assert len(samples) == receipt["actual_physics_steps"]+1 == result["dense_samples"]
    assert phase["end_step"] == len(samples)-1
    z0 = samples[0]["object_position_m"][2]
    rows = []
    for i,s in enumerate(samples):
        assert i == s["physics_step"] and s["episode_id"] == truth["episode"]
        if i:
            assert math.isclose(s["sim_time_s"] - samples[i-1]["sim_time_s"],1/240,abs_tol=1e-8)
        pairs = {tuple(sorted(p)) for p in s["contact_pairs"]}
        bilateral = all(tuple(sorted([finger,"object_geom"])) in pairs
                        for finger in ("left_finger_geom","right_finger_geom"))
        h = s["object_position_m"][2] - z0
        v = math.hypot(*s["object_linear_velocity_m_s"])
        w = math.hypot(*s["object_angular_velocity_rad_s"])
        conditions = dict(height=h>=0.05-1e-12, grip=bilateral and not s["gripper_open"],
                          linear=v<=0.02,angular=w<=0.5)
        rows.append(dict(step=i,time=s["sim_time_s"],height_mm=h*1000,linear_m_s=v,
                         angular_rad_s=w,conditions=conditions))
    outcome = result["independent_physical_outcome"]
    assert abs(max(r["height_mm"] for r in rows)/1000-outcome["measured_lift_m"]) < 1e-12
    assert abs(longest([r for r in rows if all(r["conditions"].values())])["duration_s"]-outcome["hold_s"]) < 1e-10
    rows = rows[phase["entered_step"]:]
    high = [r for r in rows if r["conditions"]["height"] and r["conditions"]["grip"]]
    combinations = Counter(",".join(k for k,v in r["conditions"].items() if not v) or "none" for r in high)
    best = min(high,key=lambda r:r["linear_m_s"]) if high else None
    output[case["id"]] = dict(lift_entry=rows[0]["step"], last=rows[-1],
       first_high_loaded=high[0] if high else None, high_loaded_count=len(high),
       longest_high_loaded=longest(high), minimum_linear_high_loaded=best,
       failed_predicates_when_high_loaded=dict(combinations),
       longest_fully_qualified=longest([r for r in rows if all(r["conditions"].values())]),
       original_windows=result["registered_windows"],stop_reason=phase["servo_terminal_reason"],
       maximum_lift_mm=outcome["measured_lift_m"]*1000,original_physical_outcome=outcome["failure_reason"])
print(json.dumps(output,indent=2))
