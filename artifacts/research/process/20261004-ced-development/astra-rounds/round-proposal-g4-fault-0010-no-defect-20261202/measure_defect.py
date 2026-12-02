"""Reconcile the original target-motion window with frozen physical observations."""

import hashlib
import json
import math
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
BATCH = ROOT / "cache/research/proposal-all-tests-sol62-20261130/g4-canonical-offline-batch-0008-01"


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def decode_lines(path):
    with path.open() as stream:
        return [json.loads(line) for line in stream]


def fault_window(events, observations, spec):
    first, last = events
    assert first["event"] == "TARGET_MOTION_STARTED" and last["event"] == "TARGET_MOTION_FINISHED"
    assert last["reason"] == "scheduled_end"
    assert all(first[key] == value for key, value in spec.items())
    first_step, last_step = first["physics_step"], last["physics_step"]
    assert type(first_step) is int and type(last_step) is int and 0 < first_step < last_step
    window = observations[first_step : last_step + 1]
    assert [row["physics_step"] for row in window] == list(range(first_step, last_step + 1))
    assert abs(window[0]["sim_time_s"] - first["sim_time_s"]) <= 1e-9
    assert abs(window[-1]["sim_time_s"] - last["sim_time_s"]) <= 1e-9
    assert abs(last["sim_time_s"] - first["sim_time_s"] - spec["duration_s"]) <= 0.005
    return window


def derive(trial, ledger, origin):
    raw = trial / "raw"
    name = trial.name
    allocation = ledger / f"{name}-attempt-1.json"
    allocated = read(allocation)
    assert Path(allocated["output"]) == raw and allocated["assignment_id"] == name
    cold = trial / "cold-a.json"
    assert cold.read_bytes() == (trial / "cold-b.json").read_bytes()
    receipt = read(cold)
    result = read(raw / "result.json")
    assert receipt["allocation_sha256"] == sha(allocation)
    assert receipt["status"] == result["status"]
    assert {member: sha(raw / member) for member in result["payload_hashes"]} == result[
        "payload_hashes"
    ]
    execution = read(raw / "execution-plan.json")
    row = execution["row"]
    assert row["assignment_id"] == name
    assert allocated["protocol_hash"] == execution["protocol_hash"] == receipt["protocol_hash"]
    assert read(origin / "schedules.json")[name] == {"eligible": True, "fault": execution["fault"]}
    expected = execution["fault"]["parameters"]
    limit = read(origin / "recipe.json")["minimum_measured_displacement_m"]
    fault = read(raw / "raw-fault-events.json")
    assert fault == read(raw / "source/fault-events.json")
    observations = decode_lines(raw / "raw-observations.jsonl")
    journal = decode_lines(raw / "raw-step-journal.jsonl")
    assert observations == read(raw / "source/physical-observations.json")
    assert observations == [event["payload"] for event in journal if event["kind"] == "PHYSICS"]
    assert len({item["episode_id"] for item in observations}) == 1
    window = fault_window(fault, observations, expected)
    start, end = [item["physics_step"] for item in (window[0], window[-1])]
    direction = expected["direction_y"]
    projected_y = [direction * row["object_position_m"][1] for row in window]
    projected_geom = [direction * row["object_geom_position_m"][1] for row in window]
    progress = [b - a for a, b in zip(projected_y[:-1], projected_y[1:], strict=True)]
    net = projected_y[-1] - projected_y[0]
    assert abs(math.fsum(progress) - net) < 1e-12
    signed_speed = [direction * row["object_linear_velocity_m_s"][1] for row in window]
    durations = [
        b["sim_time_s"] - a["sim_time_s"] for a, b in zip(window[:-1], window[1:], strict=True)
    ]
    contact_steps = Counter(
        tuple(sorted(pair))
        for row in window
        for pair in {tuple(sorted(pair)) for pair in row["contact_pairs"]}
    )
    finger_contact_steps = sum(
        any(
            "object_geom" in pair and any("finger_geom" in item for item in pair)
            for pair in row["contact_pairs"]
        )
        for row in window
    )
    assert fault[-1]["reason"] == "scheduled_end" and finger_contact_steps == 0
    action_rows = read(raw / "action-events.json")
    assert action_rows[0]["start_step"] >= end
    assert all(item["result"]["success"] for item in action_rows)
    terminal = observations[-1]
    actuator = decode_lines(raw / "raw-actuators.jsonl")[start:end]
    assert [item["physics_step"] for item in actuator] == list(range(start + 1, end + 1))
    assert all("qfrc_applied" not in item and "xfrc_applied" not in item for item in actuator)
    if net < limit:
        assert result["status"] == "FAILED"
        assert (
            receipt["reason"] == "ValueError: fault injection has no independently measured defect"
        )
    return {
        "official_trial_status": result["status"],
        "recorded_failure": receipt["reason"],
        "scene": row["scene_hash"],
        "fault": execution["fault"],
        "frozen_limit_m": limit,
        "fault_steps": [start, end],
        "fault_sim_s": [fault[0]["sim_time_s"], fault[1]["sim_time_s"]],
        "start_object_m": window[0]["object_position_m"],
        "end_object_m": window[-1]["object_position_m"],
        "net_along_fault_m": net,
        "margin_m": net - limit,
        "geom_net_along_fault_m": projected_geom[-1] - projected_geom[0],
        "net_of_consecutive_steps_m": math.fsum(progress),
        "path_length_y_m": math.fsum(abs(x) for x in progress),
        "largest_along_fault_m": max(projected_y) - projected_y[0],
        "steps_with_reverse_motion": sum(x < 0 for x in progress),
        "estimated_velocity_integral_m": math.fsum(
            (a + b) * 0.5 * dt
            for a, b, dt in zip(signed_speed[:-1], signed_speed[1:], durations, strict=True)
        ),
        "mean_signed_velocity_last_60_samples_m_s": math.fsum(signed_speed[-60:]) / 60,
        "shifted_boundary_diagnostic_m": {
            str(shift): (
                observations[end + shift]["object_position_m"][1]
                - observations[start + shift]["object_position_m"][1]
            )
            * direction
            for shift in (-1, 0, 1)
        },
        "contacts_by_step": {
            " / ".join(names): count for names, count in sorted(contact_steps.items())
        },
        "finger_contact_steps": finger_contact_steps,
        "object_parameters": row["scene"]["scene_parameters"]["target"],
        "measured_applied_force": "UNKNOWN",
        "measured_contact_impulse": "UNKNOWN",
        "all_returned_teacher_actions_succeeded": True,
        "terminal_object_center_m": terminal["object_position_m"],
        "terminal_gripper_open": terminal["gripper_open"],
    }


def main():
    plan = read(HERE / "plan.json")
    assert all(sha(ROOT / name) == digest for name, digest in plan["input_sha256"].items())
    owner = BATCH.with_name("g4-canonical-v5-owner-01")
    header = read(owner / "v5/generation.json")
    origin, ledger = Path(header["origin_directory"]), Path(header["allocation_directory"])
    before = {file.name: sha(file) for file in ledger.glob("*.json")}
    assert len(before) == 10
    trials = {
        name: derive(BATCH / name, ledger, origin)
        for name in ("recovery-0008", "recovery-0009", "recovery-0010")
    }
    assert {file.name: sha(file) for file in ledger.glob("*.json")} == before
    assert all(sha(ROOT / name) == digest for name, digest in plan["input_sha256"].items())
    print(
        json.dumps(
            {"verified_ledger_count": 10, "new_trials": 0, "trials": trials},
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
