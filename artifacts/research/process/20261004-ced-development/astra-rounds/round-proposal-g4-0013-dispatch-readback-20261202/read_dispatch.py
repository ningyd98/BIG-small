"""Reconstruct the original 0013 dispatch, safety and terminal placement from its raw files."""

import argparse
import hashlib
import json
import math
from pathlib import Path
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
PRIVATE = CACHE / "g4-canonical-prefix-0013-01/recovery-0013"
RAW = PRIVATE / "raw"
OWNER = CACHE / "g4-canonical-v5-owner-01"
TOLERANCE = 1e-4


def read(path):
    return json.loads(path.read_bytes())


def lines(name):
    with (RAW / name).open() as stream:
        return [json.loads(line) for line in stream]


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check_hashes(root, manifest):
    for name, expected in manifest.items():
        assert sha(root / name) == expected, name


def actions_from_original(result, states, episode):
    actions = read(RAW / "source/teacher-actions.json")
    events = read(RAW / "action-events.json")
    frames = read(RAW / "teacher-frames.json")
    commands = read(RAW / "backend-commands.json")
    source_commands = read(RAW / "source/commands.json")
    assert len(actions) == len(events) == len(frames) == 2
    assert not read(RAW / "teacher-unframed-actions.json")
    assert [row["command_seq"] for row in commands] == list(range(1, len(commands) + 1))
    assert all(row["accepted"] is True for row in commands)
    for ordinal, (action, event, frame) in enumerate(zip(actions, events, frames, strict=True), 1):
        for kind, state, fields in (
            ("begin", "BEGIN", ("start_step", "command_seq_start")),
            ("end", "RETURNED", ("action_id", "end_step", "command_seq_end")),
        ):
            edge = read(RAW / f"teacher-dispatch-{ordinal:02d}-{kind}.json")
            assert edge["state"] == state and edge["dispatch_ordinal"] == ordinal
            assert (
                edge["assignment_id"] == result["assignment_id"]
                and edge["attempt"] == result["attempt"]
            )
            assert edge["protocol_hash"] == read(RAW / "execution-plan.json")["protocol_hash"]
            for field in ("episode_id", *fields):
                assert edge[field] == action[field]
        assert all(action[field] == event[field] for field in event)
        assert action["episode_id"] == episode and frame["action"] == action["result"]
        lo, hi = action["command_seq_start"], action["command_seq_end"]
        assert 1 <= lo < hi <= len(commands) + 1
        for native, source in zip(
            commands[lo - 1 : hi - 1], source_commands[lo - 1 : hi - 1], strict=True
        ):
            assert native == source["backend_record"]
            assert source["accepted"] is True and source["action_id"] == action["action_id"]
            assert native["episode_id"] == source["episode_id"] == episode
            assert (
                action["start_step"]
                <= source["physics_step"]
                == native["physics_step"]
                <= action["end_step"]
            )
        for kind, step in (("before", action["start_step"]), ("after", action["end_step"])):
            motion_state = action["result"][f"state_{kind}"]
            assert [motion_state["tcp_pose"][axis] for axis in "xyz"] == states[step][
                "tcp_position_m"
            ]
    first, failed = actions
    assert first["action_type"] == "MOVE_ABOVE" and first["result"]["success"] is True
    assert failed["action_type"] == "APPROACH" and failed["result"]["success"] is False
    assert first["end_step"] == failed["start_step"]
    assert first["command_seq_start"] == 1
    assert first["command_seq_end"] == failed["command_seq_start"]
    assert failed["command_seq_end"] == len(commands) + 1
    assert len(commands) == len(source_commands)
    assert commands[-1]["type"] == "hold_current_joints"
    return failed, len(commands)


def limits_from_original(xml, states, actuators, first_step):
    worldbody = ElementTree.parse(xml).getroot().find("worldbody")
    from_scene = {joint.attrib["name"]: joint.attrib for joint in worldbody.iter("joint")}
    names = [f"joint{ordinal}" for ordinal in range(1, 8)] + [
        "finger_left_joint",
        "finger_right_joint",
    ]
    hits = {name: [] for name in names}
    for row in states:
        ranges = row["joint_ranges_rad"] + row["finger_ranges_m"]
        values = row["joint_positions_rad"] + row["finger_positions_m"]
        step = row["physics_step"]
        for index, (name, value, bounds) in enumerate(zip(names, values, ranges, strict=True)):
            source = from_scene[name]
            assert source.get("type", "hinge") == ("hinge" if index < 7 else "slide")
            assert bounds == [float(n) for n in source["range"].split()]
            low, high = bounds
            excess = max(low - TOLERANCE - value, value - (high + TOLERANCE))
            if excess > 0:
                control = (
                    actuators[step - 1]["control_rad"]
                    + actuators[step - 1]["finger_control_targets_m"]
                )
                hits[name].append(
                    {
                        "step": step,
                        "value": value,
                        "allowed": [low - TOLERANCE, high + TOLERANCE],
                        "excess": excess,
                        "pre_step_control": control[index],
                        "contact_pairs": row["contact_pairs"],
                    }
                )
    return {
        name: {
            "unit": "m" if index >= 7 else "rad",
            "full_window_steps": len(hits[name]),
            "teacher_window_steps": sum(hit["step"] >= first_step for hit in hits[name]),
            "first": hits[name][0] if hits[name] else None,
            "peak": max(hits[name], key=lambda hit: hit["excess"]) if hits[name] else None,
        }
        for index, name in enumerate(names)
    }


def readback():
    plan = read(HERE / "plan.json")
    check_hashes(ROOT, plan["input_sha256"])
    allocation_root = (
        HERE.parent.parent / "astra-repair-execution/R07/producer/protocol-final/allocations"
    )
    allocation_paths = sorted(allocation_root.glob("recovery-*-attempt-*.json"))
    pool_snapshot = sorted(name for name in plan["input_sha256"] if "/allocations/" in name)
    assert allocation_paths == sorted(ROOT / name for name in pool_snapshot)
    assert len(allocation_paths) == 13
    allocation = read(allocation_paths[-1])
    assert Path(allocation["output"]) == RAW
    execution, result = read(RAW / "execution-plan.json"), read(RAW / "result.json")
    check_hashes(RAW, result["payload_hashes"])
    state = read(RAW / "source/attempt.json")
    xml = OWNER / "runtime" / execution["config"]["model_path"]
    assert sha(xml) == execution["row"]["scene"]["asset_family_hash"]
    assert (
        allocation["assignment_id"] == result["assignment_id"] == execution["row"]["assignment_id"]
    )
    assert (PRIVATE / "native.exit").read_text().strip() == "3"
    assert all((PRIVATE / f"cold-{suffix}.exit").read_text().strip() == "0" for suffix in "ab")
    a, b = (PRIVATE / f"cold-{suffix}.json" for suffix in "ab")
    assert sha(a) == sha(b) == plan["original_receipt_sha256"]
    frozen = read(a)
    assert set(allocation) == {"assignment_id", "attempt", "output", "protocol_hash", "state"}
    assert allocation["attempt"] == result["attempt"] == 1
    assert allocation["state"] == "ALLOCATED"
    authority = read(OWNER / "v5/generation.json")
    assert Path(execution["protocol_directory"]) == OWNER / "v5"
    assert allocation["protocol_hash"] == execution["protocol_hash"] == frozen["protocol_hash"]
    assert sha(allocation_paths[-1]) == frozen["allocation_sha256"]
    original_pool = Path(authority["origin_directory"]) / "pools.json"
    assert sha(original_pool) == authority["payload_hashes"]["pools.json"]
    original_row = read(original_pool)["recovery"][12]
    assert original_row == execution["row"]
    assert state["scene_hash"] == original_row["scene_hash"] == frozen["scene_hash"]
    assert state["group_id"] == original_row["scene"]["group_id"]
    assert (
        frozen["reason"]
        == result["reason"]
        == "ValueError: actual T5 teacher action dispatch failed"
    )
    assert frozen["status"] == result["status"] == "FAILED"
    assert (
        frozen["physical"] is None
        and result["provider_calls"] == frozen["formal_online_g4_added"] == 0
    )

    states, actuators, journal = map(
        lines, ("raw-observations.jsonl", "raw-actuators.jsonl", "raw-step-journal.jsonl")
    )
    assert len(states) == 3116 and len(actuators) == 3115 and len(journal) == 6231
    first_step, last_step = state["recovery_start_step"], state["terminal_step"]
    episode = state["episode_id"]
    assert [row["record_seq"] for row in journal] == list(range(1, len(journal) + 1))
    assert [row["payload"] for row in journal if row["kind"] == "PHYSICS"] == states
    assert [row["payload"] for row in journal if row["kind"] == "ACTUATOR_PRE"] == actuators
    assert all(
        row["physics_step"] == i and row["episode_id"] == episode for i, row in enumerate(states)
    )
    for i, row in enumerate(actuators, 1):
        assert row["physics_step"] == i and row["episode_id"] == episode
        assert row["pre_joint_positions_rad"] == states[i - 1]["joint_positions_rad"]
        assert row["sim_time_s"] == states[i - 1]["sim_time_s"]

    failed, count = actions_from_original(result, states, episode)
    details = failed["result"]["details"]
    assert failed["result"]["error_code"] == details["motion_status"] == "TIMED_OUT"
    steps = failed["end_step"] - failed["start_step"]
    assert steps == details["physics_steps"] == int(8.0 / execution["config"]["physics_dt_s"])
    target = [details["target_pose"][axis] for axis in "xyz"]
    assert failed["end_step"] == last_step == states[-1]["physics_step"]
    coordinates = states[-1]["tcp_position_m"]
    error = math.dist(coordinates, target)
    assert math.isclose(error, details["position_error_m"], abs_tol=1e-12)
    approach = states[failed["start_step"] : last_step + 1]
    nearest = min(approach, key=lambda row: math.dist(row["tcp_position_m"], target))

    start, finish = read(RAW / "raw-fault-events.json")
    for marker in (start, finish):
        endpoint = states[marker["physics_step"]]
        assert endpoint["object_geom_position_m"] == endpoint["object_position_m"]
    displacement = start["direction_y"] * (
        states[finish["physics_step"]]["object_position_m"][1]
        - states[start["physics_step"]]["object_position_m"][1]
    )
    assert start["direction_y"] == execution["fault"]["parameters"]["direction_y"] == 1.0
    assert displacement >= 0.005
    wall = read(RAW / "wall-terminal.json")
    age = wall["terminal"]["upper_ns"] - wall["fault_begin"]["lower_ns"]
    assert (
        age
        == wall["terminal"]["age_upper_ns"]
        == result["wall_readback"]["fault_to_terminal_upper_ns"]
    )
    assert age < int(execution["budgets"]["rcap_s"] * 1e9)

    terminal = states[-1]
    center, goal = terminal["object_geom_position_m"], terminal["region_center_m"]
    distance = math.dist(center[:2], goal[:2])
    placement = frozen["placement"]
    assert center == placement["final_center_m"] and goal == placement["destination_center_m"]
    assert math.isclose(distance, placement["xy_center_error_m"], abs_tol=1e-12)
    assert terminal["gripper_open"] is placement["final_gripper_open"] is True
    assert distance > math.hypot(*terminal["region_half_extent_m"][:2])
    safety = limits_from_original(xml, states, actuators, first_step)
    proof = read(RAW / "physical-terminal.json")
    assert proof["recovery_start_step"] == first_step and proof["raw_states"] == len(states)
    independent = proof["independent_t5_outcome"]
    assert independent["safety_events"] == ["HARD_JOINT_LIMIT"]
    assert (
        independent["safety_violation"] is True
        and independent["evidence_samples"] == last_step - first_step + 1
    )
    assert any(row["teacher_window_steps"] for row in safety.values())
    assert independent["placed_stable_s"] == independent["hold_s"] == 0.0
    check_hashes(ROOT, plan["input_sha256"])
    check_hashes(RAW, result["payload_hashes"])
    return {
        "assignment": result["assignment_id"],
        "result": result["status"],
        "first_rejection": frozen["reason"],
        "frozen_readback_sha256": sha(a),
        "source_manifest_entries": len(plan["input_sha256"]),
        "raw_payload_hashes_verified": len(result["payload_hashes"]),
        "steps": len(actuators),
        "journal_rows": len(journal),
        "commands_accepted": count,
        "failed_action": failed["action_type"],
        "start_step": failed["start_step"],
        "end_step": last_step,
        "approach_steps": steps,
        "approach_command_range": [failed["command_seq_start"], failed["command_seq_end"]],
        "approach_sim_s": approach[-1]["sim_time_s"] - approach[0]["sim_time_s"],
        "initial_tcp_error_m": math.dist(approach[0]["tcp_position_m"], target),
        "nearest_tcp_error_m": math.dist(nearest["tcp_position_m"], target),
        "nearest_step": nearest["physics_step"],
        "final_tcp_error_m": error,
        "motion_result_orientation_error_deg": details["orientation_error_deg"],
        "fault_y_displacement_m": displacement,
        "wall_upper_s": age / 1e9,
        "limits": safety,
        "physics_safety": independent["safety_assessment"],
        "gripper_open": terminal["gripper_open"],
        "placed_stable_s": independent["placed_stable_s"],
        "hold_s": independent["hold_s"],
        "measured_lift_m": independent["measured_lift_m"],
        "object_center_m": center,
        "target_center_m": goal,
        "distance_to_goal_xy_m": distance,
        "formal_online_g4_added": 0,
        "provider_calls": 0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    receipt = readback()
    with args.output.open("x") as stream:
        json.dump(receipt, stream, indent=2, sort_keys=True)
        stream.write("\n")
