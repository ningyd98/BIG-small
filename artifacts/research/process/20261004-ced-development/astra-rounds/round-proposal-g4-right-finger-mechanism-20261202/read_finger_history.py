"""Bind the original gripper history to the logged approach and contact windows."""

import json
import runpy
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
PRIVATE = CACHE / "g4-right-finger-mechanism-dev-01"
ARCHIVE = runpy.run_path(
    str(HERE.parent / "round-proposal-g4-safety-0011-20261202/read_joint_limits.py")
)
read, sha, rows = (ARCHIVE[name] for name in ("read", "sha", "rows"))
TRIALS = (
    ("g4-canonical-offline-batch-0008-01", "recovery-0010"),
    ("g4-canonical-prefix-0011-01", "recovery-0011"),
    ("g4-canonical-prefix-0012-01", "recovery-0012"),
)


def validate_inputs():
    revisions = read(HERE / "plan.json")["input_sha256"]
    for name, digest in revisions.items():
        assert sha(ROOT / name) == digest, name


def channel(geom_one, geom_two):
    pair = set((geom_one, geom_two))
    if pair == {"right_finger_geom", "object_geom"}:
        return "right_finger_object"
    if pair == {"left_finger_geom", "object_geom"}:
        return "left_finger_object"
    if pair == {"table", "object_geom"}:
        return "object_table"
    if pair == {"left_finger_geom", "right_finger_geom"}:
        return "fingers"
    if "table" in pair and any("finger_geom" in name for name in pair):
        return "finger_table"
    return "other"


def join(original, ledger):
    raw = original / "raw"
    analysis = read(original / "cold-a.json")
    assert (original / "cold-a.json").read_bytes() == (original / "cold-b.json").read_bytes()
    record = ledger / f"{original.name}-attempt-1.json"
    assert sha(record) == analysis["allocation_sha256"] and Path(read(record)["output"]) == raw
    received = ARCHIVE["provenance"](raw, analysis)
    physical = rows(raw / "raw-observations.jsonl")
    assert physical == read(raw / "source/physical-observations.json")
    actions = read(raw / "source/teacher-actions.json")
    actuators = ARCHIVE["control_rows"](raw, physical, actions)
    [approach] = [item for item in actions if item["action_type"] == "APPROACH"]
    start, end = approach["start_step"], approach["end_step"]
    windows = []
    for step in range(start - 50, end + 51):
        row, control = physical[step], actuators[step]
        assert row["physics_step"] == control["physics_step"] == step
        tags = Counter(channel(*pair) for pair in row["contact_pairs"])
        assigned = any(action["action_id"] == control["action_id"] for action in actions)
        assert assigned or step <= start or step > end
        windows.append(
            {
                "step": step,
                "inside_approach": start < step <= end,
                "contact_count": dict(tags),
                "contact_pairs": row["contact_pairs"],
                "finger_positions_m": row["finger_positions_m"],
                "finger_velocities_m_s": row["finger_velocities_m_s"],
                "finger_targets_m": control["finger_control_targets_m"],
                "arm_velocities_rad_s": row["joint_velocities_rad_s"],
                "action_id": control["action_id"],
                "joint_command_id": control["joint_command_id"],
                "gripper_command_id": control["gripper_command_id"],
            }
        )
    accepted = [row for row in windows if row["inside_approach"]]
    with_contact = [row for row in accepted if row["contact_count"].get("right_finger_object", 0)]
    bad = [row for row in accepted if row["finger_positions_m"][1] > 0.04 + 1e-4]
    peak = max(accepted, key=lambda row: row["finger_positions_m"][1])
    totals = Counter(tag for row in accepted for tag in row["contact_count"])
    return {
        "assignment": original.name,
        "frozen_raw_files": received,
        "approach_steps": [start, end],
        "contact_class_step_counts": dict(totals),
        "right_contact_first": with_contact[0] if with_contact else None,
        "right_contact_last": with_contact[-1] if with_contact else None,
        "right_violation_steps": [row["step"] for row in bad],
        "first_violation": bad[0] if bad else None,
        "right_peak": peak,
        "known_raw_force_or_impulse": False,
    }, windows


if __name__ == "__main__":
    assert sys.flags.isolated and sys.dont_write_bytecode
    output = Path(sys.argv[1])
    assert output.parent == PRIVATE
    validate_inputs()
    header = read(CACHE / "g4-canonical-v5-owner-01/v5/generation.json")
    ledger = Path(header["allocation_directory"])
    actual = {path.name: sha(path) for path in ledger.glob("*.json")}
    assert len(actual) == 12
    comparisons = []
    for folder, name in TRIALS:
        summary, timeline = join(CACHE / folder / name, ledger)
        comparisons.append(summary)
        with PRIVATE.joinpath(f"{name}-history.json").open("x") as stream:
            json.dump(timeline, stream, indent=2, sort_keys=True)
    assert [len(case["right_violation_steps"]) for case in comparisons] == [0, 11, 10]
    assert actual == {path.name: sha(path) for path in ledger.glob("*.json")}
    with output.open("x") as stream:
        json.dump(
            {"cases": comparisons, "original_allocations": actual, "new_allocations": 0},
            stream,
            indent=2,
            sort_keys=True,
        )
        stream.write("\n")
