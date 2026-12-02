"""Independently recompute the candidate's timing, placement, and source evidence."""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

HISTORY = (
    Path(__file__).resolve().parent.parent
    / "round-proposal-g4-independent-native-wall-trial-20261202"
)
sys.path.insert(0, str(HISTORY))

from read_trial import durations, imported_project_files, records, verify_originals  # noqa: E402
from run_candidate import CANDIDATE, NESTED, PREVIOUS, read, save, sha, verify_runtime  # noqa: E402


def verify_previous():
    output = PREVIOUS / "raw-attempt-1"
    audit = read(PREVIOUS / "independent-readback.json")
    assert sha(output / "result.json") == audit["result_sha256"]
    raw = {
        p.relative_to(output).as_posix(): sha(p)
        for p in output.rglob("*")
        if p.is_file() and p != output / "result.json"
    }
    assert raw == audit["retained_payload_sha256"]
    ledger = list((PREVIOUS / "v1/allocations").glob("*.json"))
    assert len(ledger) == 1 and sha(ledger[0]) == audit["allocation_sha256"]
    return {"files": len(raw) + 1, "allocations": 1, "result": audit["status"]}


def run(report):
    runtime = CANDIDATE / "runtime"
    manifest = read(CANDIDATE / "runtime.sha256.json")
    verify_runtime(runtime, manifest)
    sys.path.insert(0, str(runtime / "src"))
    from cloud_edge_robot_arm.research.recovery_dispatch_readback import read_teacher_dispatches
    from cloud_edge_robot_arm.research.recovery_wall_readback import verify_recovery_wall_receipt

    from cloud_edge_robot_arm.datasets.rgbd.models import canonical_json
    from cloud_edge_robot_arm.research.protocol_evidence import _recovery

    output = CANDIDATE / "raw-attempt-1"
    preflight = read(CANDIDATE / "preflight-live.stdout")
    result = read(output / "result.json")
    code = int((CANDIDATE / "native.exit").read_text())
    assert read(output / "execution-plan.json") == preflight
    assert read(CANDIDATE / "native.stdout") == result
    assert (code == 0) == (result["status"] == "PROVEN")
    assert result["provider_calls"] == result["implicit_retries"] == 0
    assert result["g4_measured"] is result["formal_wall_accepted"] is False
    assert result["attempted"] == 1 and result["unattempted"] == 199
    files = {
        p.relative_to(output).as_posix(): p
        for p in output.rglob("*")
        if p.is_file() and p != output / "result.json"
    }
    assert result["payload_hashes"] == {name: sha(path) for name, path in files.items()}
    assert result["retained_bytes"] == sum(path.stat().st_size for path in files.values())
    allocation = list(Path(preflight["allocation_directory"]).glob("*.json"))
    assert len(allocation) == 1
    assert read(allocation[0]) == {
        "assignment_id": preflight["row"]["assignment_id"],
        "attempt": 1,
        "state": "ALLOCATED",
        "output": str(output),
        "protocol_hash": preflight["protocol_hash"],
    }
    wall = verify_recovery_wall_receipt(output, preflight)
    assert canonical_json(wall) == canonical_json(result["wall_readback"])
    try:
        _, physical = _recovery(
            output / "source",
            preflight["row"],
            preflight["fault"],
            read(Path(preflight["input_directory"]) / "recipe.json"),
        )
        error = None
    except (ValueError, OSError, KeyError, TypeError) as caught:
        physical = None
        error = f"{type(caught).__name__}: {caught}"
    assert canonical_json(physical) == canonical_json(result["proof"])
    if result["status"] == "PROVEN":
        assert physical and physical["independent_outcome"]["success"] is True
        assert (
            wall["development_eligible"] is True
            and wall["wall_timing"] == "RECORDED_CLOCK_CONSISTENT"
        )
    journal = records(output / "raw-step-journal.jsonl")
    states = [event["payload"] for event in journal if event["kind"] == "PHYSICS"]
    assert [row["physics_step"] for row in states] == list(range(len(states)))
    final = states[-1]
    dispatch = read_teacher_dispatches(output, preflight, final["episode_id"])
    checks = records(output / "raw-wall-checks.jsonl")
    clocks = read(output / "wall-terminal.json")
    assert clocks["actual_authority"] is True and clocks["cpu_scripted"] is False
    action_windows = durations(checks)
    actions = read(output / "action-events.json")
    assert len(actions) >= len(action_windows)
    for window, action in zip(action_windows, actions[: len(action_windows)], strict=True):
        window["action_type"] = action["result"]["action_type"]
    receipt = {
        "status": result["status"],
        "native_exit": code,
        "failure": result["reason"],
        "private_allocations": 1,
        "formal_g4_added": 0,
        "provider_calls": 0,
        "protocol_hash": preflight["protocol_hash"],
        "assignment_id": preflight["row"]["assignment_id"],
        "scene_hash": preflight["row"]["scene_hash"],
        "group_id": preflight["row"]["scene"]["group_id"],
        "allocation_sha256": sha(allocation[0]),
        "original_result_sha256": sha(output / "result.json"),
        "payload_sha256": result["payload_hashes"],
        "retained_bytes": result["retained_bytes"],
        "physical": physical,
        "physical_error": error,
        "wall": wall,
        "dispatch": dispatch,
        "journal_rows": dict(Counter(row["kind"] for row in journal)),
        "wall_journal_rows": len(checks),
        "action_windows": action_windows,
        "actual_frames": len(read(output / "teacher-frames.json")),
        "final_object_center_m": final["object_position_m"],
        "initial_object_center_m": states[0]["object_position_m"],
        "final_step": final["physics_step"],
        "final_sim_time_s": final["sim_time_s"],
        "final_gripper_open": final["gripper_open"],
        "actual_project_imports": imported_project_files(CANDIDATE, runtime, manifest),
        "previous_independent": verify_previous(),
        **verify_originals(CANDIDATE, NESTED),
    }
    save(CANDIDATE, report, receipt)
    print(
        json.dumps(
            {
                key: receipt[key]
                for key in (
                    "status",
                    "failure",
                    "physical",
                    "wall",
                    "journal_rows",
                    "actual_frames",
                    "final_object_center_m",
                    "final_gripper_open",
                    "previous_independent",
                )
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--report",
        choices=("independent-readback.json", "independent-readback-repeat.json"),
        default="independent-readback.json",
    )
    run(parser.parse_args().report)
