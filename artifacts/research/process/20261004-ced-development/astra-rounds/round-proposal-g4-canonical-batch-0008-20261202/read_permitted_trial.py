"""Recompute a retained G4 trial using a separately approved permit."""

import json
import math
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "round-proposal-g4-canonical-offline-batch-20261202"
sys.path[:0] = [str(HERE), str(PREVIOUS)]
from batch_gate import check_preflight, inventory, read, sha, write  # noqa: E402
from batch_permit import admissible_output, admitted_row, load_permit, validate_batch  # noqa: E402

for module, directory in (
    ("batch_gate", PREVIOUS),
    ("run_batch", PREVIOUS),
    ("batch_permit", HERE),
):
    assert Path(sys.modules[module].__file__) == directory / (module + ".py"), module


def records(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def verify(runtime, protocol, trial, authority, attempted, output, permit, permit_sha256):
    start = time.monotonic_ns()
    review = load_permit(permit, permit_sha256, authority)
    row = admitted_row(review, admissible_output(permit), trial, attempted)
    sys.path.insert(0, str(runtime / "src"))
    from cloud_edge_robot_arm.research.recovery_dispatch_readback import read_teacher_dispatches
    from cloud_edge_robot_arm.research.recovery_wall_readback import verify_recovery_wall_receipt

    from cloud_edge_robot_arm.datasets.rgbd.models import canonical_json
    from cloud_edge_robot_arm.research import protocol_generation as gen
    from cloud_edge_robot_arm.research.protocol_evidence import _recovery

    header, origin, ledger = gen._generation_inputs(protocol)
    assert gen.content_digest(header) == authority
    assert sha(protocol / "generation.json") == read(trial / "launch.json")["generation_sha256"]
    plan = read(trial / "preflight.stdout")
    check_preflight(plan, row, authority, attempted)
    schedules = read(origin / "schedules.json")
    pools = read(origin / "pools.json")
    assert row in validate_batch(review, ledger, pools["recovery"], schedules)
    assert schedules[trial.name] == {"eligible": True, "fault": plan["fault"]}
    assert plan["row"] == pools["recovery"][attempted]
    assert plan["row"]["scene_hash"] == row["scene_hash"]
    assert Path(plan["input_directory"]) == origin
    assert Path(plan["allocation_directory"]) == ledger
    assert plan["wall_contract"] == gen._V3_WALL_CONTRACT
    from cloud_edge_robot_arm.research.recovery_successor_execution import live_records

    assert len(live_records(header, ledger, pools)) == attempted + 1
    raw = trial / "raw"
    assert read(raw / "execution-plan.json") == plan
    allocation = ledger / f"{trial.name}-attempt-1.json"
    assert read(allocation) == {
        "assignment_id": trial.name,
        "attempt": 1,
        "state": "ALLOCATED",
        "protocol_hash": authority,
        "output": str(raw),
    }
    result = read(raw / "result.json")
    assert read(trial / "native.stdout") == result
    assert result["assignment_id"] == trial.name and result["attempt"] == 1
    assert (result["attempted"], result["unattempted"], result["denominator"]) == (
        attempted + 1,
        199 - attempted,
        200,
    )
    assert result["provider_calls"] == result["implicit_retries"] == 0
    assert result["formal_wall_accepted"] is result["g4_measured"] is False
    raw_inventory = inventory(raw)
    payload = {name: value for name, value in raw_inventory.items() if name != "result.json"}
    assert result["payload_hashes"] == {name: value["sha256"] for name, value in payload.items()}
    assert result["retained_bytes"] == sum(value["bytes"] for value in payload.values())
    wall = verify_recovery_wall_receipt(raw, plan)
    assert canonical_json(wall) == canonical_json(result["wall_readback"])
    try:
        _, physical = _recovery(
            raw / "source", plan["row"], plan["fault"], read(origin / "recipe.json")
        )
    except (ValueError, OSError, KeyError, TypeError):
        physical = None
    assert canonical_json(physical) == canonical_json(result["proof"])

    placement = None
    counts = {}
    dispatch = None
    if "raw-step-journal.jsonl" in raw_inventory:
        journal = records(raw / "raw-step-journal.jsonl")
        counts = dict(Counter(row["kind"] for row in journal))
        states = [value["payload"] for value in journal if value["kind"] == "PHYSICS"]
        assert [state["physics_step"] for state in states] == list(range(len(states)))
        final = states[-1]
        dest = plan["row"]["scene"]["scene_parameters"]["destination"]["position"]
        placement = {
            "final_center_m": final["object_position_m"],
            "destination_center_m": dest,
            "xy_center_error_m": math.dist(final["object_position_m"][:2], dest[:2]),
            "final_gripper_open": final["gripper_open"],
            "terminal_sim_s": final["sim_time_s"],
        }
        if "teacher-dispatch-01-begin.json" in raw_inventory:
            dispatch = read_teacher_dispatches(raw, plan, final["episode_id"])
    if result["status"] == "PROVEN":
        gen._verify_development_decision(plan["wall_contract"], physical, wall)
        assert dispatch and placement["final_gripper_open"]

    loaded = {}
    for name, module in sorted(sys.modules.items()):
        file = getattr(module, "__file__", None)
        if name.startswith("cloud_edge_robot_arm.") and file:
            source = Path(file)
            rel = source.relative_to(runtime).as_posix()
            loaded[rel] = sha(source)
            assert loaded[rel] == header["source_hashes"][rel]
    report = {
        "status": result["status"],
        "reason": result["reason"],
        "assignment_id": trial.name,
        "stratum_id": row["stratum"],
        "fault": plan["fault"],
        "scene_hash": plan["row"]["scene_hash"],
        "protocol_hash": authority,
        "allocation_sha256": sha(allocation),
        "raw_inventory": raw_inventory,
        "formal_online_g4_added": 0,
        "wall": wall,
        "physical": physical,
        "placement": placement,
        "journal_rows": counts,
        "teacher_dispatches": dispatch,
        "readback_sources": loaded,
        "permit_sha256": permit_sha256,
        "verified_source_manifest_sha256": gen.content_digest(header["source_hashes"]),
    }
    write(trial / output, report)
    print(json.dumps({"status": result["status"], "readback_ns": time.monotonic_ns() - start}))


if __name__ == "__main__":
    root, header, directory, digest, count, name, permit, permit_sha256 = sys.argv[1:]
    verify(
        Path(root),
        Path(header),
        Path(directory),
        digest,
        int(count),
        name,
        Path(permit),
        permit_sha256,
    )
