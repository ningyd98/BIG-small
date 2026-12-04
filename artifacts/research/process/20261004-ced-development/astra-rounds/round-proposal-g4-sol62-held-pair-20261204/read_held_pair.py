"""Cold-score both held-object arms from the retained physical and wire evidence."""

import argparse
import json
import sys
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_held_pair as experiment

import read_prefix as old

pair, audit = experiment.pair, old.audit
check, read, sha = experiment.check, experiment.read, experiment.sha
PREFIX = ("move_above", "approach", "grasp")
SUFFIX = ("lift", "move_to_region", "place", "release")
EXPECTED = {"LOCAL": ("lift",), "B4": SUFFIX}


def verify_arm(raw, arm, phase):
    result = read(raw / "result.json")
    events = read(raw / "events.json")
    commands = read(raw / "commands.json")
    check(result["arm"] == arm and result["live"] == (phase == "paid") and not result["formal_g4"],
          "phase or arm differs from allocation")
    check([row["command_seq"] for row in commands] == list(range(1, len(commands) + 1))
          and all(row["episode_id"] == result["episode_id"] for row in commands),
          "command stream binding differs")
    samples = [audit.read_sample(row) for row in read(raw / "physics.json")]
    clocks = read(raw / "clocks.json")
    criteria = audit.CompletionCriteria(object_id="object", target_region_id="target_region")
    check([sample.physics_step for sample in samples] == list(range(len(samples)))
          and len(clocks["wall_s"]) == len(clocks["peak_joint_speed_rad_s"]) == len(samples),
          "physical or clock rows missing")
    outcome = audit.evaluate_evidence(samples, criteria, evaluation_start_step=result["fault_start_step"])
    check(experiment.canonical(asdict(outcome)) == experiment.canonical(result["physical"]),
          "physical terminal not independently reproducible")
    faults = [row for row in events if row["stage"] == "FAULT"]
    check(len(faults) == 1 and faults[0]["step"] == result["fault_start_step"],
          "expected single injected scene loss missing")
    attempts = [row for row in events if row["stage"] == "ATTEMPT"]
    reached = [row for row in attempts if row["action"] is not None]
    closes = [index for index, row in enumerate(commands)
              if row["type"] == "gripper" and row["target_open"] is False and row["accepted"]]
    check(len(closes) == 1 and [row["step_id"] for row in reached[:3]] == list(PREFIX)
          and reached[2]["command_index_before"] <= closes[0] < reached[2]["command_index_after"]
          and sum(row["step_id"] == "grasp" for row in reached) == 1,
          "committed grasp lacked a unique physical close or was repeated")
    denied = [row for row in attempts if row["action"] is None and row["step_id"] == "lift"]
    check(len(denied) == 1 and denied[0]["error_code"] == "SAFETY_PAUSE_REQUESTED"
          and denied[0]["error"]["details"]["reason_code"] == "SCENE_MISSING"
          and denied[0]["command_index_before"] == denied[0]["command_index_after"],
          "native rejection or zero command delta missing")
    hold = [row for row in events if row["stage"] in ("HELD_BEFORE_FAULT", "HELD_AFTER_FAULT")]
    check(len(hold) == 2, "required stable hold windows missing")
    for event in hold:
        start, end = event["first_step"], event["last_step"]
        check(samples[end].sim_time_s - samples[start].sim_time_s >= 0.1 - 1e-8
              and max(clocks["peak_joint_speed_rad_s"][start:end + 1]) <= 0.02
              and all(s.left_finger_contact and s.right_finger_contact and not s.gripper_open
                      for s in samples[start:end + 1]), "committed hold not proven")

    binding = read(raw / "binding.json")
    bound = binding["bound"]
    scope = "CURRENT_STEP" if arm == "LOCAL" else "FAILED_STEP_AND_REMAINING"
    check(pair.digest(bound) == binding["digest"] and bound["arm"] == arm
          and bound["replan_scope"] == scope and tuple(bound["window"]["replace_step_ids"]) == EXPECTED[arm]
          and bound["window"]["first_affected_step_id"] == "lift",
          "replan binding or allowed scope differs")
    old.verify_committed(events, bound["committed"], result["episode_id"])
    checkpoint = read(raw / "checkpoint.json")
    original = read(raw / "contract-before.json")
    check(pair.digest(checkpoint) == bound["checkpoint_sha256"]
          and pair.digest(original) == bound["active_contract_sha256"]
          and tuple(checkpoint["completed_step_ids"]) == PREFIX
          and tuple(checkpoint["pending_step_ids"]) == SUFFIX,
          "committed contract or checkpoint binding differs")
    request_frame = old.frame(raw / "request")
    check(request_frame.checksum_sha256 == bound["frame"]["checksum_sha256"],
          "repair frame differs from bound evidence")
    physical_origin = read(raw / "predispatch-original.json")
    evidence = read(raw / "predispatch-vector.json")
    check(physical_origin["current_physics"]["sim_time_s"] == request_frame.sim_time_s
          and physical_origin["commands"] == commands[:len(physical_origin["commands"])]
          and physical_origin["committed"] == bound["committed"], "predispatch prefix witness differs")
    check(experiment.comparable(physical_origin["current_physics"]) == evidence["current_physics"]
          and experiment.comparable(physical_origin["commands"]) == evidence["commands"]
          and experiment.comparable(physical_origin["integration"]) == evidence["integration"],
          "normalized physics or command evidence differs")
    check(experiment.comparable(experiment.normalized_fault(
              physical_origin["fault"], physical_origin["shield"])) == evidence["fault"]
          and physical_origin["shield"]["semantic"] == evidence["shield"],
          "shield parameters do not derive the bound refusal")
    check(evidence["images"] == {
        f"{stage}/{name}": sha(raw / stage / name)
        for stage in ("initial", "request") for name in ("rgb.png", "depth.f32")
    } and evidence["validity"] == pair.sha(request_frame.valid_mask_bytes()), "frame bytes differ")

    wire = old.read_wire(raw, result, binding, request_frame)
    if phase == "paid" and wire is not None:
        recorded = read(raw / "wire.json")
        decoded = read(raw / "cloud-request.body")
        parts = experiment.image_parts(decoded["messages"])
        check(len(parts) == 2 and [pair.sha(part.encode()) for part in parts] == evidence["wire_images"]
              and len(result["requests"]) <= 1 and "REQUEST" in recorded, "actual wire images or ledger differ")
    else:
        check(not result["requests"], "unexpected unbound request ledger")

    approved = first_placed = None
    executed = [row["step_id"] for row in reached]
    if len(executed) > len(PREFIX):
        lift = reached[3]
        merged = read(raw / "merged.json")
        check(tuple(row["step_id"] for row in merged["steps"]) == (*PREFIX, *SUFFIX),
              "merged plan changed total order")
        check(all(old_step == new_step for old_step, new_step in
                  zip(original["steps"], merged["steps"], strict=True)
                  if old_step["step_id"] not in EXPECTED[arm]), "preserved original steps changed")
        local = old.frame(raw / "local-review")
        check(local.observation_id != request_frame.observation_id
              and local.episode_id == request_frame.episode_id, "local RGB-D was not recaptured")
        boundary = datetime.fromisoformat(lift["dispatch_boundary_utc"])
        old.check_age(request_frame.captured_at, local.captured_at, boundary)
        approved = (boundary - request_frame.captured_at).total_seconds()
        intent = pair.VisualRepairIntent.model_validate(read(raw / "intent.json"))
        expected_intent = tuple(row.step_id for row in intent.replacements)
        check(expected_intent == EXPECTED[arm] and intent.binding_hash == binding["digest"],
              "actual model intent had wrong authorized steps")
        first_placed = audit.first_placed_index(samples, criteria, result["fault_start_step"])
    success = (first_placed is not None and clocks["wall_s"][first_placed] <= 60
               and tuple(executed) == (*PREFIX, *SUFFIX) and result["refusal"] is None
               and outcome.success and outcome.safety_assessment == "SCOPED_NO_VIOLATION")
    if phase == "preflight":
        check(success and not wire, "free arm did not complete independently")
    return {
        "arm": arm, "success": success, "refusal": result["refusal"],
        "window": list(EXPECTED[arm]), "executed": executed, "gripper_closes": len(closes),
        "cloud_frame_age_at_dispatch_s": approved,
        "fault_to_first_stable_placement_wall_s": None if not success else clocks["wall_s"][first_placed],
        "wire": wire, "outcome": asdict(outcome), "physics_rows": len(samples),
        "requests": len(result["requests"]), "raw_sha256": experiment.raw_inventory(raw),
        "predispatch_vector_sha256": sha(raw / "predispatch-vector.json"),
    }


def verify_pair(root, phase):
    qualification = read(root / "audit/qualification.json")
    check(qualification == experiment.qualify_sources(), "current runtime qualification drift")
    arms, vectors = {}, {}
    for arm in EXPECTED:
        raw = root / phase / arm / "raw"
        if not (raw / "result.json").is_file():
            check(phase == "paid", "free fixture missing")
            arms[arm] = {"status": "NOT_RUN", "requests": 0}
            continue
        arms[arm] = verify_arm(raw, arm, phase)
        vectors[arm] = read(raw / "predispatch-vector.json")
    paired = set(vectors) == set(EXPECTED) and experiment.canonical(vectors["LOCAL"]) == experiment.canonical(vectors["B4"])
    total = sum(row["requests"] for row in arms.values())
    if phase == "preflight":
        check(paired and total == 0, "free arms are not true predispatch matches")
    if phase == "paid":
        for arm, vector in vectors.items():
            baseline = read(root / "preflight" / arm / "raw/predispatch-vector.json")
            check(experiment.canonical(vector) == experiment.canonical(baseline), "actual arm differs from free baseline")
        check(total <= 2 and all(row["requests"] <= 1 for row in arms.values()), "pair budget was exceeded")
    return {
        "phase": phase, "qualification": qualification, "total_requests": total,
        "pair_matched": paired, "preflight_pass": phase == "preflight",
        "arms": arms, "formal_g4_added": 0,
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("phase", choices=("preflight", "paid"))
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    proof = verify_pair(experiment.PRIVATE, args.phase)
    with experiment.checked_private(args.out.absolute(), absent=True).open("x") as stream:
        json.dump(proof, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    main()
