"""Recompute the native development attempt and original ledger evidence."""

import argparse
import json
import math
import subprocess
import sys
from collections import Counter
from pathlib import Path

from run_trial import HERE, ROOT, read, save, sha, verify_runtime


def records(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def verify_originals(private, nested):
    before = read(private / "canonical-protocol-before.json")
    after = {
        str(path): sha(path)
        for name in before["directories"]
        for path in sorted(Path(name).rglob("*"))
        if path.is_file()
    }
    assert after == before["files"]
    audit = (
        nested
        / "artifacts/research/process/20261004-ced-development/astra-rounds"
        / "round-g4-v3-consumed-successor-prepare-20261130/audit_registration.py"
    )
    original = json.loads(
        subprocess.check_output([sys.executable, "-I", "-B", str(audit), "before"])
    )
    expected = read(
        HERE.parent / "round-proposal-g4-current-v4-source-readiness-20261202/ledger.public.json"
    )
    assert original == expected
    return {"protocol_files": len(after), "canonical_ledger": original}


def durations(checks):
    before = None
    spans = []
    for row in checks:
        if row["kind"] != "CHECK":
            continue
        value = row["payload"]
        if value["kind"] == "BEFORE_ACTION":
            assert before is None
            before = value
        elif value["kind"] == "AFTER_ACTION":
            assert before is not None
            spans.append(
                {
                    "start_step": before["step"],
                    "end_step": value["step"],
                    "wall_upper_ns": value["upper_ns"] - before["lower_ns"],
                }
            )
            before = None
    return spans


def imported_project_files(private, runtime, manifest):
    origins = set()
    for line in (private / "native.stderr").read_text().splitlines():
        prefix = "# code object from "
        if line.startswith(prefix) and "/cloud_edge_robot_arm/" in line:
            path = Path(line[len(prefix) :])
            name = path.relative_to(runtime).as_posix()
            assert sha(path) == manifest[name]
            origins.add(name)
    assert "src/cloud_edge_robot_arm/simulation/mujoco/training_slot_meter.py" in origins
    return sorted(origins)


def run(receipt_name):
    reg = read(HERE / "plan.json")
    private = ROOT / reg["private_namespace"]
    runtime = private / "runtime"
    manifest = read(private / "runtime-expanded.sha256.json")
    verify_runtime(runtime, manifest)
    sys.path.insert(0, str(runtime / "src"))
    from cloud_edge_robot_arm.research.recovery_dispatch_readback import read_teacher_dispatches
    from cloud_edge_robot_arm.research.recovery_wall_readback import verify_recovery_wall_receipt

    from cloud_edge_robot_arm.research.protocol_evidence import _recovery

    output = private / "raw-attempt-1"
    plan = read(private / "preflight-live.stdout")
    result = read(output / "result.json")
    assert read(private / "native.stdout") == result
    assert plan == read(output / "execution-plan.json") and plan["attempted"] == 0
    assert result["provider_calls"] == result["implicit_retries"] == 0
    assert result["formal_wall_accepted"] is result["g4_measured"] is False
    assert (
        result["attempted"] == 1 and result["unattempted"] == 199 and result["denominator"] == 200
    )
    payload = {
        path.relative_to(output).as_posix(): path
        for path in output.rglob("*")
        if path.is_file() and path != output / "result.json"
    }
    assert result["payload_hashes"] == {name: sha(path) for name, path in payload.items()}
    assert result["retained_bytes"] == sum(path.stat().st_size for path in payload.values())
    allocated = list(Path(plan["allocation_directory"]).glob("*.json"))
    assert len(allocated) == 1
    assert read(allocated[0]) == {
        "assignment_id": plan["row"]["assignment_id"],
        "attempt": 1,
        "state": "ALLOCATED",
        "protocol_hash": plan["protocol_hash"],
        "output": str(output),
    }
    wall = verify_recovery_wall_receipt(output, plan)
    assert wall == result["wall_readback"]
    try:
        _, physical = _recovery(
            output / "source",
            plan["row"],
            plan["fault"],
            read(Path(plan["input_directory"]) / "recipe.json"),
        )
        physical_error = None
    except (ValueError, OSError, KeyError, TypeError) as error:
        physical = None
        physical_error = f"{type(error).__name__}: {error}"
    assert physical == result["proof"]
    terminal = read(output / "wall-terminal.json")
    assert terminal["actual_authority"] is True and terminal["cpu_scripted"] is False
    steps = records(output / "raw-step-journal.jsonl")
    physics = [event["payload"] for event in steps if event["kind"] == "PHYSICS"]
    assert all(row["physics_step"] == index for index, row in enumerate(physics))
    last = physics[-1]
    initial = physics[0]
    assert all(row["episode_id"] == initial["episode_id"] for row in physics)
    dispatches = read_teacher_dispatches(output, plan, initial["episode_id"])
    checks = records(output / "raw-wall-checks.jsonl")
    ages = [row["payload"]["age_upper_ns"] for row in checks if "age_upper_ns" in row["payload"]]
    assert ages
    pair = read(private / "cloud-pair-geometry-exclusion.json")["geometry"]
    initial_pair_distance = math.dist(initial["object_position_m"], pair["object_position_m"])
    assert initial_pair_distance > 0
    originals = verify_originals(private, ROOT / reg["source"])
    process = read(private / "process-observed.json")
    libraries = {
        Path(name).name: sha(Path(name))
        for name in process["mapped_egl_and_mujoco_libraries"]
        if Path(name).is_file()
    }
    native_exit = int((private / "native.exit").read_text())
    assert native_exit == process["exit"]
    origins = imported_project_files(private, runtime, manifest)
    receipt = {
        "status": result["status"],
        "native_exit": native_exit,
        "reason": result["reason"],
        "protocol_hash": plan["protocol_hash"],
        "assignment": plan["row"]["assignment_id"],
        "group_id": plan["row"]["scene"]["group_id"],
        "scene_hash": plan["row"]["scene_hash"],
        "private_allocations": 1,
        "private_unallocated": 199,
        **originals,
        "allocation_sha256": sha(allocated[0]),
        "result_sha256": sha(output / "result.json"),
        "retained_payload_sha256": result["payload_hashes"],
        "retained_bytes": result["retained_bytes"],
        "physics_counts": dict(Counter(row["kind"] for row in steps)),
        "raw_wall_check_counts": dict(Counter(row["kind"] for row in checks)),
        "fault_records": read(output / "raw-fault-events.json"),
        "wall_readback": wall,
        "max_check_age_upper_ns": max(ages),
        "action_wall_upper_windows": durations(checks),
        "dispatch_readback": dispatches,
        "last_step": last["physics_step"],
        "last_sim_time_s": last["sim_time_s"],
        "initial_object_position_m": initial["object_position_m"],
        "initial_object_distance_from_prior_cloud_pair_m": initial_pair_distance,
        "terminal_object_position_m": last["object_position_m"],
        "terminal_gripper_open": last["gripper_open"],
        "physical_readback": physical,
        "physical_readback_error": physical_error,
        "runtime_files": len(manifest),
        "actual_imported_project_files": origins,
        "mapped_libraries_sha256": libraries,
        "process_elapsed_boottime_ns": process["process_elapsed_boottime_ns"],
        "provider_calls": 0,
        "formal_g4_added": 0,
    }
    save(private, receipt_name, receipt)
    print(
        json.dumps(
            {
                k: receipt[k]
                for k in (
                    "status",
                    "native_exit",
                    "reason",
                    "physics_counts",
                    "last_step",
                    "last_sim_time_s",
                    "max_check_age_upper_ns",
                    "action_wall_upper_windows",
                    "dispatch_readback",
                    "terminal_object_position_m",
                    "terminal_gripper_open",
                    "physical_readback",
                    "physical_readback_error",
                    "wall_readback",
                )
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--receipt-name",
        choices=("independent-readback.json", "independent-readback-repeat.json"),
        default="independent-readback.json",
    )
    run(parser.parse_args().receipt_name)
