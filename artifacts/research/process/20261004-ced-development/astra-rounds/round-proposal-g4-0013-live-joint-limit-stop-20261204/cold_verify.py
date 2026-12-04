"""Independently verify frozen and development traces without importing the candidate."""
import hashlib
import json
import sys
from pathlib import Path

root, output = map(Path, sys.argv[1:3])
original, red, fault, safe = (
    root, output / "red-native-02", output / "green-native-fault", output / "green-native-safe"
)

def load(folder, name):
    return json.loads((folder / f"{name}.json").read_bytes())

def lines(folder, name):
    with (folder / f"{name}.jsonl").open() as src:
        return [json.loads(line) for line in src]

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def violation(row):
    positions = row["joint_positions_rad"] + row["finger_positions_m"]
    ranges = row["joint_ranges_rad"] + row["finger_ranges_m"]
    return any(not lower - 0.0001 <= position <= upper + 0.0001
               for position, (lower, upper) in zip(positions, ranges, strict=True))

physical = lines(original, "raw-observations")
violations = [row["physics_step"] for row in physical if violation(row)]
assert violations[0] == 1625 and len(violations) == 225
assert [row["physics_step"] for row in physical] == list(range(3116))
assert all(not row["estop_engaged"] for row in physical)
commands = load(original, "backend-commands")
later = [row for row in commands if row["accepted"] and row["physics_step"] > 1625]
assert len(later) == 299
assert [later[0][component] for component in ("command_seq", "physics_step")] == [255, 1626]
historical = lines(original, "raw-step-journal")
assert [(e["record_seq"], e["kind"], e["payload"]["physics_step"])
        for e in historical[3250:3253]] == [
    (3251, "PHYSICS", 1625), (3252, "ACTUATOR_PRE", 1626), (3253, "PHYSICS", 1626)
]
for replay in ("replay-a", "replay-b"):
    assert lines(output / replay, "replay") == historical[:3251]
assert digest(output / "replay-a.json") == digest(output / "replay-b.json")
assert load(original, "physical-terminal")["independent_t5_outcome"]["safety_events"] == [
    "HARD_JOINT_LIMIT"
]

def read_native(folder):
    state = lines(folder, "raw-observations")
    history = lines(folder, "raw-step-journal")
    assert [row["physics_step"] for row in state] == list(range(len(state)))
    assert [e["payload"] for e in history if e["kind"] == "PHYSICS"] == state
    assert [e["payload"] for e in history if e["kind"] == "ACTUATOR_PRE"] == lines(
        folder, "raw-actuators")
    digest_keys = ("raw-observations.jsonl", "raw-actuators.jsonl", "raw-step-journal.jsonl",
                   "physical-terminal.json", "backend-commands.json", "teacher-dispatch-01-end.json")
    accepted = [row for row in load(folder, "backend-commands") if row["accepted"]]
    end = load(folder, "teacher-dispatch-01-end")
    return {
        "last_physics_step": state[-1]["physics_step"],
        "last_actuator_pre_step": lines(folder, "raw-actuators")[-1]["physics_step"],
        "violations": [row["physics_step"] for row in state if violation(row)],
        "accepted_step_indices": [row["physics_step"] for row in accepted],
        "end_step": end["end_step"],
        "teacher_dispatch": end["state"],
        "termination_kind": end["error_type"],
        "payload_sha256": {name: digest(folder / name) for name in digest_keys},
    }

red_result = read_native(red)
fault_result = read_native(fault)
safe_result = read_native(safe)
assert red_result["violations"][0] == 10 and red_result["last_physics_step"] == 25
assert fault_result["violations"] == [10]
assert (fault_result["last_physics_step"], fault_result["last_actuator_pre_step"],
        fault_result["end_step"], fault_result["termination_kind"]) == (
    10, 10, 10, "RecoveryHardLimitStop")
assert fault_result["accepted_step_indices"] == [9]
assert not load(fault, "teacher-frames") and not load(fault, "action-events")
terminal = load(fault, "physical-terminal")
assert terminal["independent_t5_outcome"] is None
assert len(load(fault, "test-readback")["retry"]) == 9
assert safe_result["last_physics_step"] == 25 and not safe_result["violations"]
assert safe_result["accepted_step_indices"] == [9, 14, 19, 24]
assert safe_result["termination_kind"] == "FixtureCap"
print(json.dumps({
    "original": {
        "slot": "recovery-0013", "first_excess_step": 1625, "excess_observations": 225,
        "additional_integrations": 1490, "additional_accepted_commands": 299,
        "accepted_first_sequence_after_excess": 255,
        "first_journal_sequence": 3251, "original_failed": True,
    },
    "development_replay": load(output, "replay-a"),
    "native_frozen_runtime_fault_fixture": red_result,
    "native_candidate_fault_fixture": fault_result,
    "native_candidate_no_excess_fixture": safe_result,
    "candidate_retries_rejected": sorted(load(fault, "test-readback")["retry"]),
    "canonical_allocations_added": 0, "formal_online_results_added": 0,
}, indent=2, sort_keys=True))
