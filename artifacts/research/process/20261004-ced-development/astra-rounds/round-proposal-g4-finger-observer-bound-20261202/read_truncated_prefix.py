"""Read only the completed portion of a G4 developer prefix stopped by the step cap."""

import hashlib
import json
import math
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
PRIVATE = CACHE / "g4-right-finger-mechanism-dev-01"
OUTPUT = CACHE / "g4-finger-observer-bound-readonly-01"
LIMIT = 2400
FINGER_TOLERANCE_M = 0.0001


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(stage, stopped, physical, controls, actions, frames, dynamics):
    require(stage == "A-recovered", "stage must be the natural A prefix")
    require(dynamics == b"", "natural A recorder status does not match")
    require(
        stopped["last_step"] == LIMIT and stopped["total_wall_s"] < 300
        and stopped["termination"] is None,
        "termination must be the step cap",
    )
    require(
        [row["physics_step"] for row in physical] == list(range(LIMIT + 1)),
        "only integrated states may be reported",
    )
    require(
        [row["physics_step"] for row in controls] == list(range(1, LIMIT + 2)),
        "the final control is pre-integration only",
    )
    require(
        len(actions) == len(frames) == 1
        and actions[0]["result"]["action_type"] == "MOVE_ABOVE"
        and actions[0]["result"]["success"] is True,
        "only MOVE_ABOVE returned and produced a frame",
    )


def check_controls(stage, stopped, physical, controls, actions, frames, dynamics):
    invalid = {
        "wrong_stage": ("B-recovered", stopped, physical, actions, dynamics),
        "fake_timeout": (stage, stopped | {"total_wall_s": 300}, physical, actions, dynamics),
        "claimed_2401_integration": (
            stage, stopped, [*physical, physical[-1] | {"physics_step": 2401}], actions, dynamics
        ),
        "fake_approach_completion": (stage, stopped, physical, actions * 2, dynamics),
        "fake_force_record": (stage, stopped, physical, actions, b'{"force": 0}\n'),
    }
    for name, (label, end, states, completed, force) in invalid.items():
        try:
            validate(label, end, states, controls, completed, frames, force)
        except ValueError:
            continue
        raise ValueError(f"invalid case accepted: {name}")
    return sorted(invalid)


def finger(window, controls, index, name):
    peak = max(window, key=lambda row: row["finger_positions_m"][index])
    contact = []
    counts = Counter()
    for row in window:
        partners = {
            geom for pair in row["contact_pairs"] if name in pair for geom in pair if geom != name
        }
        counts.update(partners)
        if "object_geom" in partners:
            contact.append(row["physics_step"])
    return {
        "peak_m": peak["finger_positions_m"][index],
        "peak_step": peak["physics_step"],
        "above_limit_steps": [
            row["physics_step"] for row in window
            if row["finger_positions_m"][index]
            > row["finger_ranges_m"][index][1] + FINGER_TOLERANCE_M
        ],
        "contact_steps_by_partner": dict(counts),
        "first_object_contact_step": contact[0] if contact else None,
        "pre_first_contact_speed_m_s": (
            window[contact[0] - window[0]["physics_step"] - 1]["finger_velocities_m_s"][index]
            if contact and contact[0] > window[0]["physics_step"] else None
        ),
        "distinct_targets_m": sorted({
            controls[row["physics_step"] - 1]["finger_control_targets_m"][index] for row in window
        }),
    }


def history_summary(history, ledger):
    require(
        history["original_allocations"] == ledger, "historical trajectory bound to wrong ledger"
    )
    require(history["new_allocations"] == 0, "historical allocations changed")
    require(
        [row["assignment"] for row in history["cases"]]
        == ["recovery-0010", "recovery-0011", "recovery-0012"],
        "wrong historical trajectories",
    )
    return [
        {
            "assignment": row["assignment"],
            "right_peak_m": row["right_peak"]["finger_positions_m"][1],
            "right_violation_steps": len(row["right_violation_steps"]),
        }
        for row in history["cases"]
    ]


def main(output):
    plan = load(HERE / "plan.json")
    for name, digest in plan["input_sha256"].items():
        require(sha(ROOT / name) == digest, f"source changed: {name}")
    for name in plan["absent"]:
        require(not (PRIVATE / name).exists(), f"unexpected B evidence: {name}")
    stage = "A-recovered"
    source = PRIVATE / stage
    registration = load(PRIVATE / "registration.json")
    stopped = load(source / "result.json")
    require(stopped["scene_hash"] == registration["scene_hash"], "scene mismatch")
    require(stopped["slots_consumed"] == stopped["live_cloud_requests"] == 0, "official use")
    for label in ("A", stage):
        require((PRIVATE / f"{label}.exit").read_text().strip() == "1", "wrong exit outcome")
    error = (PRIVATE / f"{stage}.stderr").read_text()
    require(
        "in approach" in error and "pending <= 2400" in error
        and error.rstrip().endswith("AssertionError"),
        "unbound failure location",
    )
    physical, controls, commands, actions, frames, fault, camera = (
        load(source / f"{name}.json")
        for name in ("physical", "actuators", "commands", "actions", "frames",
                     "fault-events", "actual-camera")
    )
    dynamics = (source / "dynamics.jsonl").read_bytes()
    validate(stage, stopped, physical, controls, actions, frames, dynamics)
    negatives = check_controls(stage, stopped, physical, controls, actions, frames, dynamics)
    require(
        [row["command_seq"] for row in commands] == list(range(1, 410))
        and all(row["accepted"] and not row["after_emergency_stop"] for row in commands)
        and len({row["episode_id"] for row in physical + controls + commands + actions}) == 1,
        "command ownership mismatch",
    )
    require(
        [(row["event"], row["physics_step"]) for row in fault]
        == [("TARGET_MOTION_STARTED", 120), ("TARGET_MOTION_FINISHED", 360)],
        "fault dispatch mismatch",
    )
    require(camera["egl"]["device"]["software"] is True, "unverified renderer")
    after_action = actions[0]["end_step"]
    require(
        commands[actions[0]["command_seq_end"]]["physics_step"] >= after_action
        and controls[-1]["pre_joint_positions_rad"] == physical[-1]["joint_positions_rad"],
        "action or final pre-state mismatch",
    )
    window = physical[after_action + 1:]
    history = load(PRIVATE / "history.json")
    comparison = history_summary(history, registration["origin_ledger"])
    try:
        history_summary(history, {})
    except ValueError:
        negatives.append("wrong_historical_ledger")
    else:
        raise ValueError("historical ledger negative control accepted")
    result = {
        "source_stage": stage,
        "scene_hash": stopped["scene_hash"],
        "step_requested_at_failure": LIMIT + 1,
        "last_integrated_step": LIMIT,
        "first_partial_approach_step": window[0]["physics_step"],
        "last_pre_control_step": controls[-1]["physics_step"],
        "wall_s": stopped["total_wall_s"],
        "completed_actions": ["MOVE_ABOVE"],
        "completed_frames": len(frames),
        "accepted_commands": len(commands),
        "object_fault_delta_m": [
            end - start for start, end in zip(
                physical[120]["object_position_m"], physical[360]["object_position_m"], strict=True
            )
        ],
        "partial_approach_tcp_endpoints_m": [
            physical[after_action]["tcp_position_m"], window[-1]["tcp_position_m"]
        ],
        "terminal_tcp_motion_last_240_steps_m": math.dist(
            window[-241]["tcp_position_m"], window[-1]["tcp_position_m"]
        ),
        "terminal_object_position_m": window[-1]["object_position_m"],
        "terminal_second_joint_pre_tracking_error_rad": (
            controls[-1]["applied_joint_targets_rad"][1]
            - controls[-1]["pre_joint_positions_rad"][1]
        ),
        "left_finger": finger(window, controls, 0, "left_finger_geom"),
        "right_finger": finger(window, controls, 1, "right_finger_geom"),
        "historical_comparison": comparison,
        "force_capture_performed": False,
        "matched_ab": False,
        "new_official_allocations": 0,
        "paid_calls": 0,
        "negative_controls_rejected": sorted(negatives),
    }
    with output.open("x") as stream:
        stream.write(json.dumps(result, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    destination = Path(sys.argv[1]).resolve()
    require(destination.parent == OUTPUT, "output must use isolated derived directory")
    main(destination)
