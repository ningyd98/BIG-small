"""Independently verify G4 fault, repair transport, admitted steps and physical placement."""

from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import math
import re
from collections import Counter
from pathlib import Path

from PIL import Image

from cloud_edge_robot_arm.cloud.replanning.role_visual_repair import VisualRepairIntent, digest
from cloud_edge_robot_arm.research.cost_ledger import RequestCost
from cloud_edge_robot_arm.research.pilot_audit import physical_sample
from cloud_edge_robot_arm.simulation.mujoco.episode_evaluator import (
    CompletionCriteria,
    _inside_region,
    evaluate_evidence,
)

ARMS = ("LOCAL", "FULL_REMAINING")
WINDOWS = {
    "LOCAL": ("move_above", "approach", "grasp"),
    "FULL_REMAINING": (
        "move_above",
        "approach",
        "grasp",
        "lift",
        "move_to_region",
        "place",
        "release",
    ),
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def check(value, reason):
    if not value:
        raise ValueError(reason)


def image_receipt(directory):
    info = read(directory / "observation.json")
    for file, field in [("rgb.png", "rgb_sha256"), ("depth.f32", "depth_sha256")]:
        check(
            sha((directory / file).read_bytes()) == info[field],
            f"capture digest differs for {file}",
        )
    return info


def read_sample(row):
    for key in ("contact_pairs", "self_collision_checked_pairs"):
        samples = row.get(key)
        check(
            isinstance(samples, list)
            and all(
                isinstance(pair, list)
                and len(pair) == 2
                and all(isinstance(name, str) for name in pair)
                for pair in samples
            ),
            f"invalid original physical pair format for {key}",
        )
    return physical_sample(row)


def check_ledger(claims, record, role):
    check(len(claims) == 1, "Sol actual cost ledger denominator differs")
    claim = RequestCost.model_validate(claims[0])
    check(
        claim.model_role == role
        and claim.is_cloud_model
        and claim.deployment == "CLOUD"
        and claim.provider_location == "REMOTE_SERVICE"
        and claim.status == "SUCCESS"
        and bool(re.fullmatch(r"[0-9a-f]{64}", claim.provider_version))
        and claim.serialized_sent_bytes == record["REQUEST"]["bytes"]
        and claim.serialized_received_bytes == record["RESPONSE"]["bytes"],
        "actual remote role, profile digest, completion or wire cost differs",
    )
    return claim


def read_transport(directory, binding, frame, actions, result):
    claims = result["requests"]
    record = read(directory / "wire.json")
    check(set(record) == {"REQUEST", "RESPONSE"}, "missing transport body or envelope")
    claim = check_ledger(claims, record, "REPLANNER")
    wire = {}
    for stage in ("REQUEST", "RESPONSE"):
        data = (directory / f"cloud-{stage.lower()}.body").read_bytes()
        check(
            sha(data) == record[stage]["sha256"] and len(data) == record[stage]["bytes"],
            "raw request or response digest differs",
        )
        wire[stage] = json.loads(data)
    request, response = wire["REQUEST"], wire["RESPONSE"]
    messages = request["messages"]
    images = [
        value["image_url"]["url"]
        for message in messages
        if isinstance(message["content"], list)
        for value in message["content"]
        if value.get("type") == "image_url"
    ]
    dimensions = [
        Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1], validate=True))).size
        for url in images
    ]
    check(dimensions == [(320, 240), (320, 240)], "unexpected transmitted aligned image dimensions")
    check(
        request["model"] == "gpt-6.2-sol"
        and request["reasoning_effort"] == "low"
        and request["max_completion_tokens"] == 4096
        and binding["digest"] in json.dumps(messages)
        and frame["checksum_sha256"] in json.dumps(messages)
        and "role.visual-repair-intent.v1" in json.dumps(messages),
        "actual request did not bind the repair schema and held RGB-D source",
    )
    returned = response.get("model")
    check(
        isinstance(returned, str)
        and (returned == "gpt-6.2-sol" or returned.startswith("gpt-6.2-sol-")),
        "real wire response model differs",
    )
    comparison = {
        "model": returned,
        "provider_snapshot_sha256": claim.provider_version,
        "serialized_sent_bytes": claim.serialized_sent_bytes,
        "serialized_received_bytes": claim.serialized_received_bytes,
        "monetary_cost": claim.monetary_cost,
        "usage": response.get("usage"),
        "wire": record,
        "application_request_count": len(claims),
    }
    path = directory / "candidate.json"
    if path.is_file():
        intent = VisualRepairIntent.model_validate_json(
            response["choices"][0]["message"]["content"], strict=True
        )
        saved = read(path)["intent"]
        check(
            intent.model_dump(mode="json") == saved
            and intent.binding_hash == binding["digest"]
            and {item.step_id for item in intent.replacements}
            == set(binding["bound"]["window"]["replace_step_ids"]),
            "saved candidate does not match the actual Sol reply",
        )
    elif actions:
        raise ValueError("motion saw no bound cloud candidate")
    return comparison


def first_placed_index(rows, criteria, start):
    baseline = rows[start].object_position_m[2]
    hold_since = placed_since = None
    held_long_enough = False
    for index in range(start, len(rows)):
        row = rows[index]
        stable = (
            row.object_linear_speed_m_s <= criteria.max_stable_linear_speed_m_s
            and row.object_angular_speed_rad_s <= criteria.max_stable_angular_speed_rad_s
        )
        held = (
            row.object_position_m[2] - baseline >= criteria.lift_m - 1e-12
            and row.left_finger_contact
            and row.right_finger_contact
            and not row.gripper_open
            and stable
        )
        hold_since = (row.sim_time_s if hold_since is None else hold_since) if held else None
        if hold_since is not None and row.sim_time_s - hold_since >= criteria.hold_s - 1e-12:
            held_long_enough = True
        placed = (
            held_long_enough
            and row.gripper_open
            and not row.left_finger_contact
            and not row.right_finger_contact
            and stable
            and _inside_region(row)
            and abs(row.object_bottom_z_m - row.table_height_m) <= 0.005
        )
        placed_since = (
            (row.sim_time_s if placed_since is None else placed_since) if placed else None
        )
        if (
            placed_since is not None
            and row.sim_time_s - placed_since >= criteria.placed_stable_s - 1e-12
        ):
            return index
    return None


def verify_arm(arm, directory, live):
    result = read(directory / "result.json")
    rows = [read_sample(row) for row in read(directory / "physics.json")]
    clocks = read(directory / "clocks.json")
    timeline = read(directory / "events.json")
    faults = read(directory / "faults.json")
    frame = image_receipt(directory / "request")
    initial = image_receipt(directory / "initial")
    check(frame["episode_id"] == initial["episode_id"] == result["episode_id"], "foreign capture")
    check(
        all(
            row.episode_id == frame["episode_id"] and row.physics_step == i
            for i, row in enumerate(rows)
        )
        and len(rows) == len(clocks["wall_s"]) == len(clocks["peak_joint_speed_rad_s"]),
        "native physics or wall sampling gap",
    )
    start, end = faults
    origin, finish = start["physics_step"], end["physics_step"]
    check(
        start["event"] == "TARGET_MOTION_STARTED"
        and end["event"] == "TARGET_MOTION_FINISHED"
        and origin == result["fault_start_step"] == 120
        and (start["speed_m_s"], start["duration_s"], start["direction_y"]) == (0.02, 1.0, 1.0)
        and abs(rows[finish].sim_time_s - rows[origin].sim_time_s - 1.0) <= 1 / 240 + 1e-6,
        "native preregistered target fault differs",
    )
    held = next(row["step"] for row in timeline if row["stage"] == "FAULT_FINISHED_AND_HELD")
    signed_motion = rows[finish].object_position_m[1] - rows[origin].object_position_m[1]
    check(
        held >= finish
        and signed_motion >= 0.005
        and rows[held].sim_time_s - rows[held - 24].sim_time_s >= 0.10 - 1e-8
        and max(clocks["peak_joint_speed_rad_s"][held - 24 : held + 1]) <= 0.02,
        "independent native fault movement or sustained stop did not clear",
    )
    binding = read(directory / "binding.json")
    check(
        binding["digest"] == digest(binding["bound"])
        and binding["bound"]["frame"]["checksum_sha256"] == frame["checksum_sha256"],
        "frame binding did not reproduce",
    )
    check(
        tuple(binding["bound"]["window"]["replace_step_ids"]) == WINDOWS[arm],
        "authority window differs",
    )
    criteria = CompletionCriteria(object_id="object", target_region_id="target_region")
    outcome = evaluate_evidence(rows, criteria, evaluation_start_step=origin)
    check(outcome.status == result["physical"]["status"], "independent placement status differs")
    actions = [row for row in timeline if row["stage"] == "SKILL" and row["action"] is not None]
    counts = Counter(row["step_id"] for row in actions)
    check(
        max(counts.values(), default=0) <= 1,
        "repeated actual dispatch with the same committed identity",
    )
    if actions:
        review = next(row for row in timeline if row["stage"] == "LOCAL_REVIEW")
        local = image_receipt(directory / "local-review")
        check(
            local["episode_id"] == frame["episode_id"]
            and local["observation_id"] != frame["observation_id"]
            and 0 <= review["reply_age_s"] <= 10
            and 0 <= review["local_age_s"] <= 5,
            "execution occurred without valid reply and independent review",
        )
    if not live:
        check(
            not actions
            and not result["requests"]
            and set(result["preflight_gate_checks"])
            == {"wrong_binding", "wrong_pixel", "repeated_grasp"}
            and all(
                row["type"] == "hold_current_joints" for row in read(directory / "commands.json")
            ),
            "preflight leaked motion or transport",
        )
    earliest = first_placed_index(rows, criteria, origin) if outcome.success else None
    if earliest is not None:
        check(
            evaluate_evidence(rows[: earliest + 1], criteria, evaluation_start_step=origin).success
            and not evaluate_evidence(
                rows[:earliest], criteria, evaluation_start_step=origin
            ).success,
            "the independent first-placement boundary is not exact",
        )
    elapsed = None if earliest is None else clocks["wall_s"][earliest]
    return {
        "arm": arm,
        "episode_id": frame["episode_id"],
        "window": list(WINDOWS[arm]),
        "signed_native_displacement_m": signed_motion,
        "first_physical_success_wall_s": elapsed,
        "penalized_recovery_s": elapsed if elapsed is not None and elapsed <= 60 else 60,
        "physical_status": outcome.status,
        "refusal": result["refused"],
        "safety_violation": outcome.safety_violation,
        "placed_stable_sim_s": outcome.placed_stable_s,
        "final_center_xyz_m": rows[-1].object_position_m,
        "native_physics_samples": len(rows),
        "request_rgb_sha256": frame["rgb_sha256"],
        "request_depth_sha256": frame["depth_sha256"],
        "configuration_sha256": sha((directory / "binding.json").read_bytes()),
        "actual_skill_counts": dict(counts),
        "source_matching_preflight_checks": result["preflight_gate_checks"],
        "transport": read_transport(directory, binding, frame, actions, result) if live else None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    producer = read(args.raw / "pair.json")
    rows = [verify_arm(arm, args.raw / arm, producer["live"]) for arm in ARMS]
    left, right = rows
    check(
        left["episode_id"] != right["episode_id"]
        and all(left[key] == right[key] for key in ("request_rgb_sha256", "request_depth_sha256"))
        and math.isclose(
            left["signed_native_displacement_m"],
            right["signed_native_displacement_m"],
            abs_tol=1e-10,
        ),
        "two independent resets did not reproduce the preregistered physical inputs",
    )
    if producer["live"]:
        check(
            left["transport"]["provider_snapshot_sha256"]
            == right["transport"]["provider_snapshot_sha256"],
            "paired arms used different cloud profile snapshots",
        )
    report = {
        "passed": producer["passed"],
        "live": producer["live"],
        "pair_count": 1,
        "plan_sha256": producer["plan_sha256"],
        "runner_sha256": producer["runner_sha256"],
        "raw_pair_sha256": sha((args.raw / "pair.json").read_bytes()),
        "paired_rgb_depth_identical": True,
        "arms": rows,
        "penalized_full_minus_local_s": (
            right["penalized_recovery_s"] - left["penalized_recovery_s"]
            if producer["live"]
            else None
        ),
        "formal_g4_count": 0,
    }
    with args.output.open("x") as stream:
        json.dump(report, stream, sort_keys=True, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
