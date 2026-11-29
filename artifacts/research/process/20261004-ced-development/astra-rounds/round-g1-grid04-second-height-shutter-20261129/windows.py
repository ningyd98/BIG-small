"""Join sealed optical shutters to mechanical endpoints on each original dwell."""
import hashlib
import json
import math
from pathlib import Path

here = Path(__file__).resolve().parent
plan = json.loads((here / "plan.json").read_bytes())
def bound(path, expected):
    data = path.read_bytes()
    assert hashlib.sha256(data).hexdigest() == expected, path
    return data

def report(round_name):
    path = here.parent / round_name / "result.public.json"
    return json.loads(bound(path, plan["inputs"][str(path.relative_to(Path.cwd()))]))

motion = report("round-g1-dwell-applied-drive-domain-20261129")
depth = report("round-g1-dwell-clearance-readback-20261129")
mechanical = report("round-g1-retained-dwell-reset-phase-20261129")
raw = Path("cache/research/raw/20261129-g1-retained-dwell-reset-phase-01")
result = {}
for slot, rows in motion["rows"].items():
    case = mechanical["cases"][slot]
    files = case["files"]
    states = [json.loads(s) for s in bound(raw / slot / "hold.jsonl", files["hold.jsonl"]).splitlines()]
    receipt = json.loads(bound(raw / slot / "receipt.json", files["receipt.json"]))
    cut = case["trigger"]
    assert [r["step"] for r in rows] == list(range(cut, cut+241, 8))
    assert [s["physics_step"] for s in states] == list(range(cut, cut+241))
    contacts = {tuple(sorted((side + "_finger_geom", "object_geom"))) for side in ("left", "right")}
    stable = [
        {tuple(sorted(pair)) for pair in s["contact_pairs"]} == contacts
        and not s["estop_engaged"] and not s["gripper_open"]
        and math.dist(receipt["tcp_entry"][:2], s["tcp_position_m"][:2]) <= .001
        and s["object_position_m"][2] - receipt["reset_z"] >= .05
        and math.hypot(*s["object_linear_velocity_m_s"]) <= .02
        and math.hypot(*s["object_angular_velocity_rad_s"]) <= .5 for s in states
    ]
    clear = [r["reason"] is None and not r["depth_rejected"] for r in rows]
    windows = []
    for start in range(0, 121, 8):
        if all(stable[start:start+121]) and all(clear[start//8:start//8+16]):
            windows.append([cut+start, cut+start+120])
    refusal = depth["cases"][slot]["FEEDBACK"]["first_depth_refusal"]
    result[slot] = dict(windows=windows, prior_feedback_refusal=refusal and refusal["step"],
                        first_dwell_rejected=next((r["step"] for r,ok in zip(rows,clear) if not ok), None))
print(json.dumps(result, indent=2))
