"""Locate the original 0011 safety violation without replaying motion."""

import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from copy import deepcopy
from dataclasses import asdict
from pathlib import Path
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
OWNER = CACHE / "g4-canonical-v5-owner-01"
BATCH = CACHE / "g4-canonical-prefix-0011-01"
TRIAL = BATCH / "recovery-0011"
TOLERANCE = 0.0001


def read(path):
    return json.loads(path.read_bytes())


def rows(path):
    with path.open("rb") as stream:
        return [json.loads(line) for line in stream]


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def breach(position, limits):
    low, high = limits
    if position < low - TOLERANCE:
        return "LOW", low - position, low - TOLERANCE
    if position > high + TOLERANCE:
        return "HIGH", position - high, high + TOLERANCE
    return None


def joint_catalog(model):
    [world] = model.findall("worldbody")
    expected_names = [f"joint{n}" for n in range(1, 8)] + [
        "finger_left_joint",
        "finger_right_joint",
    ]
    expected_types = ["hinge"] * 7 + ["slide"] * 2
    physical_joints = list(world.iter("joint"))
    assert [entry.get("name") for entry in physical_joints] == expected_names
    assert [entry.get("type") for entry in physical_joints] == expected_types
    catalog = []
    for i, (entry, joint_type) in enumerate(zip(physical_joints, expected_types, strict=True)):
        low, high = (float(part) for part in entry.attrib["range"].split())
        assert math.isfinite(low) and math.isfinite(high) and low <= high
        catalog.append(
            {
                "index": i,
                "name": entry.attrib["name"],
                "range": [low, high],
                "unit": "m" if joint_type == "slide" else "rad",
            }
        )
    return catalog


def catalog_controls(model, initial_observation):
    assert any(entry.get("name") is None for entry in model.find("default").iter("joint"))
    normal_catalog = joint_catalog(model)
    for change in ("missing", "extra", "duplicate", "swapped", "type", "range"):
        candidate = deepcopy(model)
        world = candidate.find("worldbody")
        actual = list(world.iter("joint"))
        left, right = actual[-2:]
        if change == "missing":
            del right.attrib["name"]
        elif change == "extra":
            ElementTree.SubElement(world, "joint", right.attrib)
        elif change == "duplicate":
            right.set("name", left.attrib["name"])
        elif change == "swapped":
            left.attrib["name"], right.attrib["name"] = right.attrib["name"], left.attrib["name"]
        elif change == "type":
            right.set("type", "hinge")
        else:
            right.set("range", "0 0.041")
        try:
            scan([initial_observation], joint_catalog(candidate))
        except (AssertionError, KeyError, ValueError):
            continue
        raise AssertionError(f"invalid body joint catalog was accepted: {change}")
    return normal_catalog, 6


def scan(observations, joints):
    violations = defaultdict(list)
    for state in observations:
        actual = state["joint_positions_rad"] + state["finger_positions_m"]
        limits = state["joint_ranges_rad"] + state["finger_ranges_m"]
        assert limits == [entry["range"] for entry in joints]
        for index, (position, allowed) in enumerate(zip(actual, limits, strict=True)):
            broken = breach(position, allowed)
            if broken:
                side, raw_excess, allowed_boundary = broken
                violations[index, side].append(
                    {
                        "physics_step": state["physics_step"],
                        "sim_time_s": state["sim_time_s"],
                        "position": position,
                        "allowed_boundary": allowed_boundary,
                        "nominal_range_excess": raw_excess,
                        "allowed_boundary_excess": abs(position - allowed_boundary),
                    }
                )
    return violations


def provenance(raw, receipt):
    result = read(raw / "result.json")
    assert (
        result["status"] == receipt["status"] == "FAILED" and result["reason"] == receipt["reason"]
    )
    actual_files = {str(file.relative_to(raw)): file for file in raw.rglob("*") if file.is_file()}
    assert actual_files.keys() == receipt["raw_inventory"].keys()
    assert "result.json" not in result["payload_hashes"]
    for name, file in actual_files.items():
        assert receipt["raw_inventory"][name] == {"sha256": sha(file), "bytes": file.stat().st_size}
        if name != "result.json":
            assert result["payload_hashes"][name] == receipt["raw_inventory"][name]["sha256"]
    return len(actual_files)


def control_rows(raw, observations, actions):
    actuators = rows(raw / "raw-actuators.jsonl")
    original_controls = read(raw / "source/actuator-provenance.json")["steps"]
    journal = rows(raw / "raw-step-journal.jsonl")
    assert [item["record_seq"] for item in journal] == list(range(1, len(journal) + 1))
    assert [item["payload"] for item in journal if item["kind"] == "PHYSICS"] == observations
    assert [item["payload"] for item in journal if item["kind"] == "ACTUATOR_PRE"] == actuators
    assert len(actuators) == len(original_controls) == len(observations) - 1
    indexed = {}
    for native, source, observed in zip(
        actuators, original_controls, observations[1:], strict=True
    ):
        assert native["physics_step"] == source["physics_step"] == observed["physics_step"]
        assert native["finger_control_targets_m"] == source["finger_control_targets_m"]
        assert native["control_rad"] == source["control_rad"]
        indexed[native["physics_step"]] = source
    for index, action in enumerate(actions, start=1):
        begin = read(raw / f"teacher-dispatch-{index:02d}-begin.json")
        end = read(raw / f"teacher-dispatch-{index:02d}-end.json")
        assert begin["dispatch_ordinal"] == end["dispatch_ordinal"] == index
        assert begin["start_step"] == action["start_step"] and end["end_step"] == action["end_step"]
        assert begin["command_seq_start"] == action["command_seq_start"]
        assert (
            end["command_seq_end"] == action["command_seq_end"]
            and end["action_id"] == action["action_id"]
        )
    return indexed


def window_groups(evidence, observations, controls, actions, joint):
    windows = []
    for row in evidence:
        step = row["physics_step"]
        [action] = [item for item in actions if item["start_step"] < step <= item["end_step"]]
        control = controls[step]
        assert control["action_id"] == action["action_id"]
        if (
            not windows
            or windows[-1][-1]["physics_step"] != step - 1
            or (windows[-1][-1]["action_id"] != action["action_id"])
        ):
            windows.append([])
        state = observations[step]
        index = joint["index"]
        velocities = state["joint_velocities_rad_s"] + state["finger_velocities_m_s"]
        row.update(
            {
                "action": action["action_type"],
                "action_id": action["action_id"],
                "action_step_bounds": [action["start_step"], action["end_step"]],
                "command_seq_bounds": [action["command_seq_start"], action["command_seq_end"]],
                "current_position_target": (
                    control["applied_joint_targets_rad"] + control["finger_control_targets_m"]
                )[index],
                "velocity": velocities[index],
                "contact_pairs": state["contact_pairs"],
                "recorded_applied_force_or_contact_impulse": None,
            }
        )
        windows[-1].append(row)
    return [
        {
            "steps": len(items),
            "first": items[0],
            "last": items[-1],
            "peak": max(items, key=lambda item: item["allowed_boundary_excess"]),
        }
        for items in windows
    ]


def main():
    manifest = read(HERE / "plan.json")["input_sha256"]
    assert all(sha(ROOT / name) == digest for name, digest in manifest.items())
    header = read(OWNER / "v5/generation.json")
    origin, ledger = Path(header["origin_directory"]), Path(header["allocation_directory"])
    before = {path.name: sha(path) for path in ledger.glob("*.json")}
    assert set(before) == {f"recovery-{index:04d}-attempt-1.json" for index in range(1, 12)}
    assert all(
        value == before[name]
        for name, value in read(BATCH / "admission-before.json")["before_allocation_sha256"].items()
    )
    raw = TRIAL / "raw"
    a, b = TRIAL / "cold-a.json", TRIAL / "cold-b.json"
    assert a.read_bytes() == b.read_bytes()
    receipt = read(a)
    assert before["recovery-0011-attempt-1.json"] == receipt["allocation_sha256"]
    assert Path(read(ledger / "recovery-0011-attempt-1.json")["output"]) == raw
    raw_count = provenance(raw, receipt)

    runtime = OWNER / "runtime"
    sys.path.insert(0, str(runtime / "src"))
    from cloud_edge_robot_arm.research import protocol_evidence
    from cloud_edge_robot_arm.simulation.mujoco import episode_evaluator as ev

    for module in (protocol_evidence, ev):
        path = Path(module.__file__)
        assert sha(path) == header["source_hashes"][str(path.relative_to(runtime))]
    xml_path = "assets/robots/franka_panda/scene.xml"
    assert sha(runtime / xml_path) == header["source_hashes"][xml_path]
    observations = rows(raw / "raw-observations.jsonl")
    assert observations == read(raw / "source/physical-observations.json")
    joints, catalog_negative_controls = catalog_controls(
        ElementTree.parse(runtime / xml_path).getroot(), observations[0]
    )
    trace = read(raw / "source/attempt.json")
    assert [state["physics_step"] for state in observations] == list(range(len(observations)))
    assert all(
        state["episode_id"] == trace["episode_id"]
        and math.isclose(
            state["sim_time_s"], state["physics_step"] * trace["physics_dt_s"], abs_tol=2e-8
        )
        for state in observations
    )
    actions = read(raw / "source/teacher-actions.json")
    controls = control_rows(raw, observations, actions)
    plan = read(raw / "execution-plan.json")
    snapshots = protocol_evidence._trace(raw / "source", plan["row"], trace)
    criteria = ev.CompletionCriteria("object", "target_region")
    samples = [ev.sample_physical_observation(state, criteria) for state in snapshots]
    violations = scan(observations, joints)
    assert {r["physics_step"] for group in violations.values() for r in group} == {
        sample.physics_step for sample in samples if sample.joint_limit_violation
    }
    all_events = Counter(event for sample in samples for event in ev._safety_events(sample))
    assert set(all_events) == {"HARD_JOINT_LIMIT"}
    start = trace["recovery_start_step"]
    full = ev.evaluate_evidence(samples, criteria, evaluation_start_step=start)
    teacher = ev.evaluate_evidence(samples[start:], criteria)
    assert (
        json.loads(json.dumps(asdict(teacher)))
        == read(raw / "physical-terminal.json")["independent_t5_outcome"]
    )
    assert full.safety_assessment == teacher.safety_assessment == "VIOLATION"
    fault = read(raw / "raw-fault-events.json")
    assert fault == read(raw / "source/fault-events.json")
    try:
        protocol_evidence._recovery(
            raw / "source", plan["row"], plan["fault"], read(origin / "recipe.json")
        )
    except ValueError as failure:
        assert f"ValueError: {failure}" == receipt["reason"]
    else:
        raise AssertionError("frozen evaluator accepted a known safety violation")

    high = joints[8]["range"][1] + TOLERANCE
    assert breach(math.nextafter(high, -math.inf), joints[8]["range"]) is None
    assert breach(high, joints[8]["range"]) is None
    assert breach(math.nextafter(high, math.inf), joints[8]["range"])[0] == "HIGH"
    assert list(violations) == [(8, "HIGH")]
    [(key, violation)] = violations.items()
    assert (
        violation[0]["physics_step"] == 1579
        and violation[0]["physics_step"] != violation[1]["physics_step"]
    )
    assert scan(observations[1580:], joints)[key][0]["physics_step"] != 1579
    windows = window_groups(violation, observations, controls, actions, joints[key[0]])
    assert windows[0]["first"]["action"] == "APPROACH"
    assert all(sha(ROOT / name) == digest for name, digest in manifest.items())
    assert before == {path.name: sha(path) for path in ledger.glob("*.json")}
    print(
        json.dumps(
            {
                "assignment": TRIAL.name,
                "status": receipt["status"],
                "cold_original_sha256": sha(a),
                "verified_inputs": len(manifest),
                "verified_raw_files": raw_count,
                "xml_catalog_negative_controls": catalog_negative_controls,
                "prior_ledger_count": len(before),
                "joint": joints[key[0]],
                "side": key[1],
                "violation_steps": len(violation),
                "windows": windows,
                "all_safety_events_by_step": dict(all_events),
                "full_evidence_samples": full.evidence_samples,
                "teacher_evidence_samples": teacher.evidence_samples,
                "final_placement": receipt["placement"],
                "placed_stable_s": teacher.placed_stable_s,
                "fault_steps": [item["physics_step"] for item in fault],
                "max_fault_to_terminal_wall_ns": receipt["wall"]["fault_to_terminal_upper_ns"],
                "new_allocations": 0,
                "new_cloud_calls": 0,
                "formal_online_g4_added": 0,
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
