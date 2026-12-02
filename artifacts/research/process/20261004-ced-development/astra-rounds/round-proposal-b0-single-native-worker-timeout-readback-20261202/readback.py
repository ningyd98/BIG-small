"""Read the frozen B0 response and terminal database records without starting a worker."""

import argparse
import base64
import hashlib
import json
import sqlite3
import sys
from collections import Counter
from contextlib import closing
from datetime import datetime
from pathlib import Path

from cloud_edge_robot_arm.cloud.planning.models import InitialPlanningRequest, SceneSummary
from cloud_edge_robot_arm.vision.messages import build_visual_messages
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from cloud_edge_robot_arm.vision.online_intent import validate_grounded_colors
from cloud_edge_robot_arm.vision.planner import (
    RGBDPlannerAdapter,
    VisualDecision,
    compatible_messages,
)
from cloud_edge_robot_arm.vision.tracking import OpenCVTargetTracker, _rgb

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def prohibit_network(event, _):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
        raise PermissionError("B0 forensic readback runs offline")


def read_reply(case, reset, adapter_return_at):
    frame = case / "raw-frames/00001"
    metadata = read(frame / "observation.json")
    original = {name: metadata[name] for name in RGBDObservation.model_fields if name in metadata}
    for name, path in (("rgb_png_base64", "rgb.png"), ("depth_float32_base64", "depth.f32")):
        original[name] = base64.b64encode((frame / path).read_bytes()).decode()
    observation = RGBDObservation.model_validate(original)
    assert observation.checksum_sha256 == reset["frame_sha256"]
    instruction = read(case / "policy.json")["instruction"]
    request = InitialPlanningRequest(
        request_id="visual-episode",
        user_instruction=instruction,
        observation=observation,
        scene=SceneSummary(scene_version=1, updated_at=observation.captured_at),
    )
    original_request = read(case / "wire/00000.request.raw")
    response = read(case / "wire/00000.response.raw")
    messages = build_visual_messages(
        instruction,
        observation,
        image_size=(320, 240),
        coordinate_system="normalized_1000",
        decision_schema=VisualDecision.model_json_schema(),
    )
    assert compatible_messages(messages) == original_request["messages"]
    adapter = RGBDPlannerAdapter(
        provider="openai_compatible",
        base_url="https://api.openai.com",
        model="gpt-6.2-sol",
        chat_path="/v1/chat/completions",
    )
    draft = adapter._ground_response(
        request,
        response,
        0,
        observation,
        messages,
        (320, 240),
        "normalized_1000",
        "mujoco_upright_box_v2",
    )
    evidence = draft.observation_evidence
    frame_age_at_return = (
        datetime.fromisoformat(adapter_return_at) - observation.captured_at
    ).total_seconds()
    result = {
        "scope": "OFFLINE_ARCHIVED_RESPONSE_RECONSTRUCTION",
        "matched_original_message_bytes": True,
        "reply_schema_valid": "visual_decision" in evidence,
        "parse_error": draft.parse_error,
        "disposition": (draft.parsed_json or {}).get("_sentinel", "GROUNDED_TEMPLATE"),
        "template_skill_count": len((draft.parsed_json or {}).get("steps", [])),
        "target_pixel": evidence.get("original_pixel_target"),
        "destination_pixel": evidence.get("original_pixel_destination"),
        "target_relief_above_support_m": evidence.get("target_relief_above_support_m"),
        "target_grounded_point": evidence.get("grounded_target"),
        "destination_grounded_point": evidence.get("grounded_destination"),
        "capture_utc_to_adapter_return_utc_s": frame_age_at_return,
    }
    if result["template_skill_count"]:
        try:
            image = _rgb(observation)
            target_rgb = OpenCVTargetTracker._color(image, tuple(evidence["original_pixel_target"]))
            destination_rgb = OpenCVTargetTracker._color(
                image, tuple(evidence["original_pixel_destination"])
            )
            result["offline_pixel_colors"] = validate_grounded_colors(
                instruction, target_rgb.tolist(), destination_rgb.tolist()
            )
        except ValueError as error:
            result["visible_color_validation_error"] = str(error)
    if evidence.get("grounded_target") and evidence.get("grounded_destination"):
        target, destination = evidence["grounded_target"], evidence["grounded_destination"]
        truth = reset["observed"]
        result["independent_geometry"] = {
            "target_xy_in_reset_footprint": all(
                abs(target[axis] - truth[f"target_{axis}"]) <= truth[f"target_half_{axis}"]
                for axis in "xy"
            ),
            "destination_xy_in_region": all(
                abs(destination[axis] - truth[f"region_{axis}"]) <= truth[f"region_half_{axis}"]
                for axis in "xy"
            ),
        }
    return result


def read_database(path, tables, queries):
    assert not path.with_name(path.name + "-wal").exists()
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        counts = {
            table: db.execute(f'SELECT count(*) FROM "{table}"').fetchone()[0] for table in tables
        }
        results = {label: db.execute(sql).fetchall() for label, sql in queries.items()}
    return {"sha256": sha(path), "counts": counts, "rows": results}


def restore_terminal_sources(root, case):
    source = read(case / "pilot-worker-source.json")
    runtime = root / source["database_directory"]
    jobs = read_database(
        runtime / "jobs.sqlite",
        (
            "simulation_jobs",
            "simulation_job_attempts",
            "simulation_job_leases",
            "simulation_publication_confirmations_v1",
            "simulation_local_publications_v1",
        ),
        {
            "job_events": "SELECT sequence, event_type, previous_status, next_status, "
            "reason_code, timestamp FROM simulation_job_events ORDER BY sequence",
            "clock": "SELECT started_at, completed_at, timeout_seconds FROM simulation_jobs",
            "lease": "SELECT acquired_at, heartbeat_at, released_at FROM simulation_job_leases",
        },
    )
    event_tables = (
        "visual_bootstraps",
        "visual_original_plans",
        "visual_owner_publications",
        "visual_supervision",
        "visual_verification_routes",
        "visual_local_publications_v1",
        "event_outbox",
        "plan_versions",
    )
    events = read_database(runtime / "events.sqlite", event_tables, {})
    episode = read(case / "episode.json")
    ledger = read(case / "raw_episode_v3/allocation-ledger.json")
    physics = read(case / "physical-evidence.json")
    assert ledger["actual_observed_reset"] and not ledger["allocated_action_span_ids"]
    command_ops = [
        [row["physics_step"], row["phase"]]
        for row in ledger["backend_operation_ledger"]
        if row["kind"] == "COMMAND"
    ]
    records = episode["verification_records"]
    return {
        "jobs": jobs,
        "events": events,
        "online_layers": dict(Counter(row["layer"] for row in records)),
        "raw_source_binding": ledger["source_binding"],
        "raw_command_operation_edges": command_ops,
        "raw_action_allocations": len(ledger["allocated_action_span_ids"]),
        "stop_physics_steps": [
            row["action"]["details"]["physics_steps"]
            for row in records
            if row["layer"] == "SAFE_STOP"
        ],
        "physical_steps_before_and_after_online": [
            physics[0]["physics_step"],
            physics[-1]["physics_step"],
        ],
        "adapter_return_checkpoint": read_jsonl(root / "transport-checkpoints.jsonl")[-1]["utc"],
    }


def read_jsonl(path):
    return [json.loads(row) for row in path.read_text().splitlines()]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    sys.addaudithook(prohibit_network)
    plan = read(HERE / "plan.json")
    assert all(sha(Path(path)) == digest for path, digest in plan["inputs_sha256"].items())
    case = args.root / "cases" / read(args.root / "assignment.json")["assignment_id"]
    reset = read(args.root / "native-reset-recheck.json")
    terminal = restore_terminal_sources(args.root, case)
    report = {
        "inputs_verified": len(plan["inputs_sha256"]),
        "cloud_calls": 0,
        "reply": read_reply(case, reset, terminal["adapter_return_checkpoint"]),
        "terminal": terminal,
    }
    with args.output.open("x") as stream:
        json.dump(report, stream, sort_keys=True, indent=2)
        stream.write("\n")
