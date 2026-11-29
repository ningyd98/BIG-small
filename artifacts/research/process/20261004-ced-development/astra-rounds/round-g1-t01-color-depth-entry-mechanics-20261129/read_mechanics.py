"""Read the sealed entry replay and stop branches without loading the simulator."""
import hashlib
import json
import math
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def excursion(rows, field, origin):
    return 1000 * max(math.dist(row[field], origin) for row in rows)


def checks(rows):
    fingers = {("left_finger_geom", "object_geom"), ("object_geom", "right_finger_geom")}
    allowed = fingers | {("object_geom", "table")}
    missing = extra = limit = None
    margin = math.inf
    last_supported = None
    for row in rows:
        contacts = {tuple(sorted(pair)) for pair in row["contacts"]}
        if missing is None and (not row["closed"] or not fingers <= contacts):
            missing = row["step"]
        if extra is None and contacts - allowed:
            extra = row["step"]
        if ("object_geom", "table") in contacts or row["bottom_m"] <= row["table_m"] or not fingers <= contacts:
            last_supported = row["step"]
        for q, (lo, hi) in zip(row["q"][:7], row["joint_ranges"], strict=True):
            margin = min(margin, q - lo, hi - q)
        if limit is None and margin < 0:
            limit = row["step"]
    first_free = rows[0]["step"] if last_supported is None else last_supported + 1
    return dict(first_missing_bilateral_or_open=missing, first_unregistered_contact=extra,
                first_joint_limit_violation=limit, minimum_joint_margin_rad=margin,
                sustained_bilateral_clear_of_table_from=first_free if first_free <= rows[-1]["step"] else None)


def pose(row, goal):
    r = row["tcp_rotation"]
    cosine = (r[0][2] + r[1][1] - r[2][0] - 1) / 2
    return (math.dist(row["tcp"], goal) * 1000,
            math.degrees(math.acos(max(-1, min(1, cosine)))))


plan = read(Path(__file__).with_name("plan.json"))
root = Path(plan["output"])
seal = read(root / "seal.json")
for name, expected in plan["inputs"].items():
    assert digest(Path(name)) == expected, name
for name, expected in seal.items():
    assert digest(root / name) == expected, name

start, terminal = 1504, 2944
full = read(root / str(terminal) / "trajectory.json")["rows"]
entry = read(root / str(terminal) / "entry.json")
packet = entry["packet"]
assert packet["source_sha256"] == digest(Path(plan["case"]) / "lift-qualification-trace.json")
assert packet["step"] == start and packet["command_seq"] == 233
goal = [packet["target"][axis] for axis in "xyz"]
stops = {}
steps = 0
for stop in [terminal, *range(start, start + 9)]:
    branch = root / str(stop)
    assert read(branch / "entry.json") == entry
    tape = read(branch / "trajectory.json")
    rows, hold = tape["rows"], tape["hold"]
    delay = stop - start
    assert [r["step"] for r in rows] == list(range(start, stop + 241))
    assert rows[:delay + 1] == full[:delay + 1]
    assert hold["physics_step"] == stop and hold["accepted"]
    assert hold["type"] == "hold_current_joints" and hold["target_positions_rad"] == rows[delay]["q"][:7]
    stops[stop] = dict(**checks(rows), **{
        field + "_hold_excursion_mm": excursion(rows[delay:], field, rows[delay][field])
        for field in ("center", "tcp")
    })
    steps += stop + 240
assert steps == plan["budget"]["physics_steps_max"]
errors = [pose(row, goal) for row in full]
outside = [r["step"] for r, (mm, deg) in zip(full, errors) if mm > 5 or deg > 5]
milestones = {}
for step in (2824, 2944, 3184):
    row = full[step - start]
    mm, deg = errors[step - start]
    milestones[step] = dict(tcp_error_mm=mm, orientation_error_deg=deg,
                            rise_mm=1000 * (row["center"][2] - full[0]["center"][2]))
print(json.dumps(dict(seal_sha256=digest(root / "seal.json"), entry_sha256=digest(root / "2944/entry.json"),
                      reference_sha256=entry["array_sha256"], branches=stops, milestones=milestones,
                      first_rise_50mm=next((r["step"] for r in full if r["center"][2]-full[0]["center"][2]>=0.05), None),
                      within_pose_until_hold_from=max((s for s in outside if s <= terminal), default=start-1)+1
                      if terminal not in outside else None,
                      first_hold_pose_failure=next((s for s in outside if s >= terminal), None),
                      resets=len(stops), physics_steps=steps, new_exposures=0, formal=0), indent=2))
