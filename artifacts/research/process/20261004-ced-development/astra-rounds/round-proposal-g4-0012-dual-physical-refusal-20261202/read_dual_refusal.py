"""Rebuild the two independent G4 acceptance criteria from the original physics."""

import json
import math
import runpy
import sys
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
OWNER = CACHE / "g4-canonical-v5-owner-01"
ROUNDS = HERE.parent
LIMITS = runpy.run_path(str(ROUNDS / "round-proposal-g4-safety-0011-20261202/read_joint_limits.py"))
DEFECT = runpy.run_path(
    str(ROUNDS / "round-proposal-g4-fault-0010-no-defect-20261202/measure_defect.py")
)
read, sha, rows = (LIMITS[key] for key in ("read", "sha", "rows"))


def displacement(observations, steps, direction):
    start, end = steps
    positions = [direction * row["object_position_m"][1] for row in observations[start : end + 1]]
    deltas = [v - u for u, v in zip(positions[:-1], positions[1:], strict=True)]
    net = positions[-1] - positions[0]
    assert math.isclose(math.fsum(deltas), net, abs_tol=1e-12)
    return net, math.fsum(abs(delta) for delta in deltas)


def compare_case(trial, origin, ledger, model, modules):
    raw = trial / "raw"
    a, b = (trial / name for name in ("cold-a.json", "cold-b.json"))
    assert a.read_bytes() == b.read_bytes()
    cold = read(a)
    count = LIMITS["provenance"](raw, cold)
    decision = read(raw / "result.json")
    allocated = ledger / f"{trial.name}-attempt-1.json"
    allocation = read(allocated)
    assert Path(allocation["output"]) == raw and allocation["assignment_id"] == trial.name
    assert sha(allocated) == cold["allocation_sha256"]
    plan = read(raw / "execution-plan.json")
    assert read(trial / "preflight.stdout") == plan
    assert plan["protocol_hash"] == cold["protocol_hash"] == allocation["protocol_hash"]
    ord = int(trial.name.rsplit("-", 1)[-1])
    scene_pool = read(origin / "pools.json")["recovery"]
    assert plan["row"] == scene_pool[ord - 1]
    assert decision["provider_calls"] == cold["formal_online_g4_added"] == 0
    assert read(origin / "schedules.json")[trial.name] == {"eligible": True, "fault": plan["fault"]}
    recipe = read(origin / "recipe.json")
    threshold = recipe["minimum_measured_displacement_m"]
    assert threshold == 0.005
    fault = read(raw / "raw-fault-events.json")
    assert fault == read(raw / "source/fault-events.json")
    observations = rows(raw / "raw-observations.jsonl")
    assert observations == read(raw / "source/physical-observations.json")
    trace = read(raw / "source/attempt.json")
    assert all(
        row["physics_step"] == step and row["episode_id"] == trace["episode_id"]
        for step, row in enumerate(observations)
    )
    actions = read(raw / "source/teacher-actions.json")
    control = LIMITS["control_rows"](raw, observations, actions)
    expected = plan["fault"]["parameters"]
    window = DEFECT["fault_window"](fault, observations, expected)
    steps = [window[0]["physics_step"], window[-1]["physics_step"]]
    direction = expected["direction_y"]
    net, motion = displacement(observations, steps, direction)
    assert displacement(observations, steps, -direction)[0] == -net
    shifts = [
        displacement(observations, [steps[0] + start, steps[1] + end], direction)[0]
        for start in (-1, 0, 1)
        for end in (-1, 0, 1)
    ]
    for wrong in (expected | {"direction_y": -direction}, expected | {"duration_s": 0.5}):
        try:
            DEFECT["fault_window"](fault, observations, wrong)
        except AssertionError:
            continue
        raise AssertionError("wrong original fault parameters accepted")

    proto, ev = modules
    snapshots = proto._trace(raw / "source", plan["row"], trace)
    criteria = ev.CompletionCriteria("object", "target_region")
    evaluation_start = trace["recovery_start_step"]
    samples = [ev.sample_physical_observation(row, criteria) for row in snapshots]
    before_and_after = ev.evaluate_evidence(
        samples, criteria, evaluation_start_step=evaluation_start
    )
    teacher = ev.evaluate_evidence(samples[evaluation_start:], criteria)
    assert (
        json.loads(json.dumps(asdict(teacher)))
        == read(raw / "physical-terminal.json")["independent_t5_outcome"]
    )
    axes = LIMITS["joint_catalog"](model)
    violations = LIMITS["scan"](observations, axes)
    assert {row["physics_step"] for group in violations.values() for row in group} == {
        row.physics_step for row in samples if row.joint_limit_violation
    }
    joint_sources = []
    for (axis, side), group in violations.items():
        assert axes[axis]["unit"] == ("rad" if axis < 7 else "m")
        joint = axes[axis]
        windows = LIMITS["window_groups"](group, observations, control, actions, joint)
        assert all(
            window["first"]["action_step_bounds"][0]
            < window["first"]["physics_step"]
            <= window["last"]["physics_step"]
            <= window["first"]["action_step_bounds"][1]
            for window in windows
        )
        joint_sources.append({"axis": joint, "side": side, "steps": len(group), "windows": windows})
    try:
        proto._recovery(raw / "source", plan["row"], plan["fault"], recipe)
    except ValueError as failure:
        assert f"ValueError: {failure}" == cold["reason"]
    else:
        raise AssertionError("original _recovery no longer rejected")
    final = observations[-1]
    expected_error = math.dist(
        final["object_position_m"][:2], cold["placement"]["destination_center_m"][:2]
    )
    assert expected_error == cold["placement"]["xy_center_error_m"] and final["gripper_open"]

    return {
        "assignment": trial.name,
        "original_cold_sha256": sha(a),
        "verified_raw_files": count,
        "stored_rejection": cold["reason"],
        "fault_steps": steps,
        "direction_y": direction,
        "duration_s": window[-1]["sim_time_s"] - window[0]["sim_time_s"],
        "projected_fault_net_m": net,
        "projected_total_motion_m": motion,
        "threshold_m": threshold,
        "through_fault_gate": net >= threshold,
        "endpoint_range_m": [min(shifts), max(shifts)],
        "all_safety_events_by_step": dict(
            Counter(event for sample in samples for event in ev._safety_events(sample))
        ),
        "entire_trace_samples": before_and_after.evidence_samples,
        "teacher_samples": teacher.evidence_samples,
        "teacher_status": teacher.status,
        "teacher_safety_state": teacher.safety_assessment,
        "joint_limits": joint_sources,
        "terminal_xy_error_m": expected_error,
        "terminal_lift_m": teacher.measured_lift_m,
        "held_s": teacher.hold_s,
        "placed_stable_s": teacher.placed_stable_s,
        "fault_to_terminal_wall_upper_ns": cold["wall"]["fault_to_terminal_upper_ns"],
    }


def main():
    manifest = read(HERE / "plan.json")["input_sha256"]
    assert all(sha(ROOT / name) == expected for name, expected in manifest.items())
    header = read(OWNER / "v5/generation.json")
    origin, ledger = Path(header["origin_directory"]), Path(header["allocation_directory"])
    frozen = {path.name: sha(path) for path in ledger.glob("*.json")}
    assert set(frozen) == {f"recovery-{index:04d}-attempt-1.json" for index in range(1, 13)}
    runtime = OWNER / "runtime"
    sys.path.insert(0, str(runtime / "src"))
    from cloud_edge_robot_arm.research import protocol_evidence
    from cloud_edge_robot_arm.simulation.mujoco import episode_evaluator

    for module in (protocol_evidence, episode_evaluator):
        path = Path(module.__file__)
        assert sha(path) == header["source_hashes"][str(path.relative_to(runtime))]
    xml = "assets/robots/franka_panda/scene.xml"
    assert sha(runtime / xml) == header["source_hashes"][xml]
    model = ElementTree.parse(runtime / xml).getroot()
    studies = [
        compare_case(
            CACHE / namespace / f"recovery-{index:04d}",
            origin,
            ledger,
            model,
            (protocol_evidence, episode_evaluator),
        )
        for namespace, index in (
            ("g4-canonical-offline-batch-0008-01", 10),
            ("g4-canonical-prefix-0011-01", 11),
            ("g4-canonical-prefix-0012-01", 12),
        )
    ]
    assert [record["through_fault_gate"] for record in studies] == [False, True, False]
    assert [bool(record["joint_limits"]) for record in studies] == [False, True, True]
    assert studies[-1]["joint_limits"][0]["steps"] == 10
    assert studies[-1]["endpoint_range_m"][1] < studies[-1]["threshold_m"]
    assert all(sha(ROOT / name) == expected for name, expected in manifest.items())
    assert frozen == {path.name: sha(path) for path in ledger.glob("*.json")}
    print(
        json.dumps(
            {
                "cases": studies,
                "input_files_verified": len(manifest),
                "canonical_allocated": 12,
                "new_allocations": 0,
                "cloud_calls": 0,
                "formal_online_g4_added": 0,
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
