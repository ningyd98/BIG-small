"""Cold-read actual wall receipts and join the terminal physical and control rows."""
import copy
import hashlib
import json
import math
import sys
from pathlib import Path

from cloud_edge_robot_arm.research.recovery_wall_readback import verify_recovery_wall_receipt

root = Path(sys.argv[1]).resolve(strict=True)

def get_json(path):
    return json.loads(path.read_bytes())

def records(path):
    payload = path.read_bytes()
    assert payload.endswith(b"\n")
    return [json.loads(line) for line in payload.splitlines()]

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def breaches(state):
    angles = state["joint_positions_rad"] + state["finger_positions_m"]
    limits = state["joint_ranges_rad"] + state["finger_ranges_m"]
    return [index for index, (position, (lo, hi)) in enumerate(zip(angles, limits, strict=True))
            if not lo - 0.0001 <= position <= hi + 0.0001]

def verify_transcript(states, controls, step_log, wall, terminal):
    latest = len(states) - 1
    episode = states[0]["episode_id"]
    assert [state["physics_step"] for state in states] == list(range(latest + 1))
    assert all(state["episode_id"] == episode for state in states)
    assert all(row["episode_id"] == episode and row["physics_step"] == step
               and row["sim_time_s"] == states[step - 1]["sim_time_s"]
               for step, row in enumerate(controls, 1))
    assert len(controls) == latest and len(step_log) == latest * 2 + 1
    assert step_log[0] == {"record_seq": 1, "kind": "PHYSICS", "payload": states[0]}
    for index, (pre, state) in enumerate(zip(controls, states[1:], strict=True), 1):
        assert step_log[index * 2 - 1] == {
            "record_seq": index * 2, "kind": "ACTUATOR_PRE", "payload": pre}
        assert step_log[index * 2] == {
            "record_seq": index * 2 + 1, "kind": "PHYSICS", "payload": state}
    assert [row["record_seq"] for row in wall] == list(range(1, len(wall) + 1))
    checks = [row["payload"] for row in wall if row["kind"] == "CHECK"]
    posts = [check for check in checks if check["kind"] == "PHYSICS_POST"]
    pres = [check for check in checks if check["kind"] == "ACTUATOR_PRE"]
    assert sorted(set(row["step"] for row in posts)) == list(range(latest + 1))
    assert [row["step"] for row in pres] == list(range(latest))
    assert posts[-1]["step"] == latest
    assert all(row["episode_id"] == episode and row["sim_time_s"] == states[row["step"]]["sim_time_s"]
               for row in checks)
    for before, after in zip(checks, checks[1:]):
        assert before["lower_ns"] <= before["upper_ns"] <= after["lower_ns"] <= after["upper_ns"]
    assert checks[-1] == terminal["terminal"]
    assert checks[-1]["kind"] == "TERMINAL" and checks[-1]["step"] == latest
    assert wall[-1]["kind"] == "FINISH" and wall[-1]["payload"]["terminal"] == checks[-1]
    return next(row for row in reversed(wall)
                if row["kind"] == "CHECK" and row["payload"]["kind"] == "PHYSICS_POST")

def failed(check):
    try:
        check()
    except AssertionError:
        return
    raise AssertionError("tampered evidence passed the supplemental sequence verifier")

summary = {"scope": "DEVELOPMENT_ONLY", "formal_g4_added": 0,
           "original_slots_added": 0, "cases": {}}
for mode in ("fault", "safe"):
    directory = root / mode
    plan = get_json(root / "inputs" / f"{mode}.json")
    reference = get_json(root / "audit" / f"{mode}-native.json")
    expected_step, expected_error = (
        (10, "RecoveryHardLimitStop") if mode == "fault" else (25, "FixtureCap"))
    assert (root / "audit" / f"{mode}.exit").read_text().strip() == "3"
    assert reference["native_steps"] == reference["applied_for_steps"] == list(range(1, expected_step + 1))
    assert 1700 < reference["outer_timer"]["remaining_s"] <= 1800
    assert 0 < reference["fault_timer"]["remaining_s"] <= 60
    assert reference["before"]["handler"] == reference["after"]["handler"]
    assert reference["before"]["remaining_s"] == reference["after"]["remaining_s"] == 0
    assert ("llvmpipe" in reference["renderer"]) and reference["egl_device_index"] == "0"
    wall = records(directory / "raw-wall-checks.jsonl")
    start = get_json(directory / "wall-start.json")
    terminal = get_json(directory / "wall-terminal.json")
    physical = get_json(directory / "physical-terminal.json")
    begin = get_json(directory / "teacher-dispatch-01-begin.json")
    dispatch = get_json(directory / "teacher-dispatch-01-end.json")
    states = records(directory / "raw-observations.jsonl")
    controls = records(directory / "raw-actuators.jsonl")
    step_log = records(directory / "raw-step-journal.jsonl")
    post = verify_transcript(states, controls, step_log, wall, terminal)
    assert start["actual_authority"] and not start["cpu_scripted"]
    assert start["renderer_lease_nonce"] == terminal["renderer_lease_nonce"]
    assert terminal["failure"] and expected_error in terminal["failure"]
    assert terminal["status"] == "FAILED" and not terminal["wall_pass"]
    assert terminal["g4_measured"] is False and terminal["formal_wall_accepted"] is False
    assert 0 <= terminal["terminal"]["age_upper_ns"] < 60_000_000_000
    assert [row["kind"] for row in wall].count("FAULT_BEGIN") == 1
    assert [row["kind"] for row in wall].count("FAULT_END") == 1
    assert [row["kind"] for row in wall].count("EXECUTION_FAILED") == 1
    assert physical["raw_states"] == expected_step + 1 and physical["actuator_rows"] == expected_step
    assert physical["independent_t5_outcome"] is None and expected_error in physical["failure"]
    assert len(list(directory.glob("teacher-dispatch-*-end.json"))) == 1
    assert len(list(directory.glob("teacher-dispatch-*-begin.json"))) == 1
    assert dispatch["state"] == "INTERRUPTED" and dispatch["end_step"] == expected_step
    assert dispatch["error_type"] == expected_error
    assert (begin["start_step"], begin["command_seq_start"]) == (9, 1)
    assert begin["dispatch_ordinal"] == dispatch["dispatch_ordinal"] == 1
    assert "source serialization: IncompleteEvidence" in reference["exception"]["notes"][0]
    assert reference["exception"]["type"] == expected_error
    assert not (directory / "source").exists()
    assert get_json(directory / "teacher-frames.json") == []
    assert get_json(directory / "teacher-unframed-actions.json") == []
    assert get_json(directory / "action-events.json") == []
    teacher_input = get_json(directory / "teacher-pending-observation.json")
    assert teacher_input["episode_id"] == dispatch["episode_id"]
    commands = get_json(directory / "backend-commands.json")
    assert dispatch["command_seq_end"] == len(commands) + 1
    assert all(command["accepted"] and command["physics_step"] < expected_step for command in commands)
    accepted_steps = [command["physics_step"] for command in commands]
    unsafe = [(state["physics_step"], breaches(state)) for state in states if breaches(state)]
    if mode == "fault":
        assert unsafe == [(10, [8])]
        assert accepted_steps == [9]
        assert len(reference["retry_rejections"]) == 8 and reference["control_unchanged_across_retries"]
        assert math.isclose(states[-1]["finger_positions_m"][1], 0.04082866324845844, abs_tol=1e-14)
    else:
        assert not unsafe and accepted_steps == [9, 14, 19, 24]
        assert not reference["retry_rejections"]

    production = verify_recovery_wall_receipt(directory, plan)
    assert production["envelope_verified"] and not production["development_eligible"]
    assert production["journal_records"] == len(wall)
    assert production["reason"] == "ValueError: failed or incomplete source record in wall journal"
    assert not production["formal_wall_accepted"] and not production["g4_measured"]
    summary["cases"][mode] = {
        "terminal_step": expected_step, "exception": expected_error, "accepted_steps": accepted_steps,
        "timer_start_remaining_s": reference["outer_timer"]["remaining_s"],
        "timer_after_fault_remaining_s": reference["fault_timer"]["remaining_s"],
        "timer_restored": reference["before"]["handler"] == reference["after"]["handler"],
        "upper_bound_fault_to_terminal_ns": terminal["terminal"]["age_upper_ns"],
        "physics_rows": len(states), "actuator_pre_rows": len(controls),
        "wall_records": len(wall), "terminal_physics_post_record_seq": post["record_seq"],
        "retry_rejections": sorted(reference["retry_rejections"]), "production_readback": production,
        "source_serialization": "INCOMPLETE_SECONDARY",
        "origin_native_exit": 3, "renderer": reference["renderer"],
        "right_finger_terminal_m": states[-1]["finger_positions_m"][1],
        "retained_sha256": {path.name: sha(path) for path in sorted(directory.iterdir())},
        "elapsed_native_s": (reference["after"]["boottime_ns"] -
                             reference["before"]["boottime_ns"]) / 1e9,
        "retained_bytes": sum(path.stat().st_size for path in directory.iterdir()),
        "resource_receipt_sha256": sha(root / "audit" / f"{mode}.resources"),
    }
    if mode == "fault":
        wrong_digest = verify_recovery_wall_receipt(directory, plan | {"protocol_hash": "a" * 64})
        wrong_output = verify_recovery_wall_receipt(root / "safe", plan)
        assert all(not row["envelope_verified"] and "canonical allocation" in row["reason"]
                   for row in (wrong_digest, wrong_output))
        no_post = [row for row in wall if row["record_seq"] != post["record_seq"]]
        no_post = [row | {"record_seq": ordinal} for ordinal, row in enumerate(no_post, 1)]
        failed(lambda: verify_transcript(states, controls, step_log, no_post, terminal))
        for field, value in (("episode_id", "different-episode"), ("step", 9)):
            wrong_row = copy.deepcopy(wall)
            wrong_row[post["record_seq"] - 1]["payload"][field] = value
            failed(lambda: verify_transcript(states, controls, step_log, wrong_row, terminal))
        extra_pre = [*controls, controls[-1] | {"physics_step": 11}]
        failed(lambda: verify_transcript(states, extra_pre, step_log, wall, terminal))

summary["negative_controls"] = {
    "production": ["wrong_development_protocol", "wrong_output_binding"],
    "supplemental_sequence": ["missing_trigger_post", "wrong_post_episode", "wrong_post_step", "extra_pre"],
}
print(json.dumps(summary, sort_keys=True, indent=2))
