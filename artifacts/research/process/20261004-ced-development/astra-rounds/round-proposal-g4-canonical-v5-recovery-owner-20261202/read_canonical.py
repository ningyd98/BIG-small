"""Read the one canonical offline attempt from frozen files in a cold process."""

import json
import math
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_canonical_once import (  # noqa: E402
    ASSIGNMENT,
    ORIGIN,
    OUTPUT,
    PRIVATE,
    PROTOCOL,
    RUNTIME,
    frozen_inputs,
    read,
    save,
    sha,
    verify_runtime,
)


def records(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def run(name):
    manifest = read(PRIVATE / "runtime.sha256.json")
    verify_runtime(RUNTIME, manifest)
    sys.path.insert(0, str(RUNTIME / "src"))
    from cloud_edge_robot_arm.research.recovery_dispatch_readback import read_teacher_dispatches
    from cloud_edge_robot_arm.research.recovery_wall_readback import verify_recovery_wall_receipt

    from cloud_edge_robot_arm.datasets.rgbd.models import canonical_json
    from cloud_edge_robot_arm.research import protocol_generation as gen
    from cloud_edge_robot_arm.research.protocol_evidence import _recovery

    plan = read(PRIVATE / "preflight-live.stdout")
    header_path = PROTOCOL / "generation.json"
    header = read(header_path)
    review = read(PRIVATE / "canonical-review.json")
    authority = gen.content_digest(header)
    assert authority == plan["protocol_hash"] == review["h5"]
    assert sha(header_path) == review["generation_sha256"]
    frozen_inputs(header)
    after = gen.preflight_generation(PROTOCOL, "recovery-0004", 1)
    assert after["protocol_hash"] == authority
    assert (after["attempted"], after["unattempted"], after["actual_calls"]) == (3, 197, 0)
    try:
        gen.preflight_generation(PROTOCOL, ASSIGNMENT, 1)
    except ValueError as exc:
        assert str(exc) == "canonical allocation ordinal already consumed"
    else:
        raise AssertionError("canonical trial can be consumed twice")

    assert read(OUTPUT / "execution-plan.json") == plan
    result = read(OUTPUT / "result.json")
    assert read(PRIVATE / "native.stdout") == result
    code = int((PRIVATE / "native.exit").read_text())
    assert (code == 0) == (result["status"] == "PROVEN")
    assert (result["attempted"], result["unattempted"], result["denominator"]) == (3, 197, 200)
    assert result["provider_calls"] == result["implicit_retries"] == 0
    assert result["formal_wall_accepted"] is result["g4_measured"] is False
    available = {
        path.relative_to(OUTPUT).as_posix(): path
        for path in OUTPUT.rglob("*")
        if path.is_file() and path != OUTPUT / "result.json"
    }
    assert result["payload_hashes"] == {name: sha(path) for name, path in available.items()}
    assert result["retained_bytes"] == sum(path.stat().st_size for path in available.values())
    ledger = sorted((ORIGIN / "allocations").glob("*.json"))
    assert [path.name for path in ledger] == [f"recovery-{n:04d}-attempt-1.json" for n in (1, 2, 3)]
    assert read(ledger[-1]) == {
        "assignment_id": ASSIGNMENT,
        "attempt": 1,
        "state": "ALLOCATED",
        "output": str(OUTPUT),
        "protocol_hash": authority,
    }

    wall = verify_recovery_wall_receipt(OUTPUT, plan)
    assert canonical_json(wall) == canonical_json(result["wall_readback"])
    physical_error = None
    try:
        _, physical = _recovery(
            OUTPUT / "source", plan["row"], plan["fault"], read(ORIGIN / "recipe.json")
        )
    except (ValueError, OSError, KeyError, TypeError) as exc:
        physical = None
        physical_error = f"{type(exc).__name__}: {exc}"
    assert canonical_json(physical) == canonical_json(result["proof"])

    counts = {}
    placement = None
    dispatches = None
    if "raw-step-journal.jsonl" in available:
        journal = records(available["raw-step-journal.jsonl"])
        counts = dict(Counter(row["kind"] for row in journal))
        states = [row["payload"] for row in journal if row["kind"] == "PHYSICS"]
        assert [state["physics_step"] for state in states] == list(range(len(states)))
        final = states[-1]
        x, y, _ = final["object_position_m"]
        dest = plan["row"]["scene"]["scene_parameters"]["destination"]
        center_error = math.hypot(x - dest["position"][0], y - dest["position"][1])
        placement = {
            "object_center_m": final["object_position_m"],
            "destination_center_m": dest["position"],
            "xy_center_error_m": center_error,
            "gripper_open": final["gripper_open"],
            "sim_time_s": final["sim_time_s"],
        }
        if "teacher-dispatch-01-begin.json" in available:
            dispatches = read_teacher_dispatches(OUTPUT, plan, final["episode_id"])
    if result["status"] == "PROVEN":
        gen._verify_development_decision(plan["wall_contract"], physical, wall)
        assert placement["gripper_open"] and dispatches

    loaded = {}
    for module_name, module in sorted(sys.modules.items()):
        path = getattr(module, "__file__", None)
        if module_name.startswith("cloud_edge_robot_arm.") and path:
            source = Path(path)
            rel = source.relative_to(RUNTIME).as_posix()
            assert sha(source) == manifest[rel], source
            loaded[rel] = manifest[rel]
    receipt = {
        "status": result["status"],
        "failure": result["reason"],
        "native_exit": code,
        "h5": authority,
        "h5_sha256": review["generation_sha256"],
        "allocation_sha256": sha(ledger[-1]),
        "original_result_sha256": sha(OUTPUT / "result.json"),
        "verified_historical_files": 33,
        "offline_allocations_before_after": [2, after["attempted"]],
        "offline_remaining": after["unattempted"],
        "formal_online_g4_added": 0,
        "actual_offline_trials": 1,
        "provider_calls": result["provider_calls"],
        "automatic_retries": result["implicit_retries"],
        "scene_hash": plan["row"]["scene_hash"],
        "fault": plan["fault"],
        "physical": physical,
        "physical_error": physical_error,
        "wall": wall,
        "placement": placement,
        "dispatches": dispatches,
        "journal_rows": counts,
        "frames": len(read(available["teacher-frames.json"]))
        if "teacher-frames.json" in available
        else 0,
        "payload_sha256": result["payload_hashes"],
        "retained_bytes": result["retained_bytes"],
        "readback_sources": loaded,
    }
    save(PRIVATE, name, receipt)
    print(json.dumps({key: receipt[key] for key in ("status", "failure", "placement")}, indent=2))


if __name__ == "__main__":
    run(sys.argv[1])
