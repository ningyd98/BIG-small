"""Read the recorded response, durable bootstrap, and existing operational windows."""

import argparse
import json
import sqlite3
import sys
import xml.etree.ElementTree as ET
from contextlib import closing
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "round-proposal-g3-workbench-bound-positive-20261205"))
from run_workbench_bound import (  # noqa: E402
    COMMIT,
    digest,
    options,
    prohibit_network,
    read,
    save,
    setup,
)


def opened(path):
    assert not path.with_name(path.name + "-wal").exists()
    connection = sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)
    connection.execute("PRAGMA query_only=ON")
    assert connection.execute("PRAGMA integrity_check").fetchone() == ("ok",)
    return closing(connection)


def reconstruct_reply(trial, episode, frame_path, previous, role):
    from cloud_edge_robot_arm.cloud.planning.models import InitialPlanningRequest, SceneSummary
    from cloud_edge_robot_arm.research.freeze_evidence import _registered_observation
    from cloud_edge_robot_arm.vision.messages import build_visual_messages
    from cloud_edge_robot_arm.vision.model_resolver import compatible_chat_generation
    from cloud_edge_robot_arm.vision.planner import VisualDecision, compatible_messages

    frame = _registered_observation(frame_path)
    settings = role["request_settings"]
    draft_source = read(trial / "queued.json")["draft"]
    request = InitialPlanningRequest(
        request_id="visual-episode",
        user_instruction=draft_source["user_instruction"],
        observation=frame,
        scene=SceneSummary(scene_version=1, updated_at=frame.captured_at),
    )
    messages = build_visual_messages(
        request.user_instruction,
        frame,
        image_size=tuple(settings["image_size"]),
        coordinate_system=settings["coordinate_system"],
        decision_schema=VisualDecision.model_json_schema(),
    )
    assert len(messages[-1]["images"]) == 2
    expected = {
        "model": settings["model"],
        "messages": compatible_messages(messages),
        **compatible_chat_generation(settings["model"], settings["generation_parameters"]),
        "response_format": {"type": "json_object"},
    }
    wire = trial / "wire-evidence"
    [index] = read(wire / "wire-index.json")
    [cost] = read(wire / "costs.json")["requests"]
    request_path, reply_path = wire / index["request_path"], wire / index["response_path"]
    assert index["response_present"] and cost["status"] == "SUCCESS"
    assert index["request_id"] == cost["request_id"]
    assert digest(request_path) == index["request_sha256"]
    assert digest(reply_path) == index["response_sha256"]
    assert json.dumps(expected).encode() == request_path.read_bytes()
    reply = read(reply_path)
    assert reply["model"] == "gpt-6.2-sol"
    [saved] = [r for r in episode["verification_records"] if r["layer"] == "MODEL_RETURN"]
    planner, binding = options("diagnosis", trial, previous, role)
    observed = planner._ground_response(
        request,
        reply,
        saved["evidence"]["valid_decision_latency_ms"],
        frame,
        messages,
        tuple(settings["image_size"]),
        settings["coordinate_system"],
        settings["grasp_profile"],
    )
    observed.observation_evidence = {
        **observed.observation_evidence,
        "role_bundle_hash": binding.bundle.digest(),
        "role_binding": binding.evidence(),
    }
    assert observed.raw_text == saved["raw_text"] and observed.parse_error == saved["parse_error"]
    assert observed.observation_evidence == saved["evidence"]
    assert observed.parse_error is None and observed.parsed_json is not None
    assert observed.parsed_json["_sentinel"] == "REQUEST_MORE_OBSERVATION"
    assert "steps" not in observed.parsed_json
    return (
        frame,
        observed,
        {
            "model": reply["model"],
            "tokens": reply["usage"]["total_tokens"],
            "http_requests": 1,
            "request_sha256": index["request_sha256"],
            "reply_sha256": index["response_sha256"],
            "request_observation_id": saved["request_observation_id"],
            "grounded_steps": 0,
            "adapter_decision": observed.parsed_json["_sentinel"],
            "model_reason": observed.observation_evidence["visual_decision"]["reason"],
        },
    )


def read_bootstrap(trial, frame, proposal, episode):
    from cloud_edge_robot_arm.repositories.event_autonomy.visual_bootstrap import (
        VisualBootstrapRecord,
        VisualBootstrapTransitionInput,
        _proposal_usable,
    )

    with opened(trial / "simulation/events.sqlite") as events:
        [(raw,)] = events.execute("SELECT payload_json FROM visual_bootstraps")
        for name in ("visual_original_plans", "visual_owner_publications", "command_acks"):
            assert events.execute(f"SELECT count(*) FROM {name}").fetchone() == (0,)
    with opened(trial / "simulation/jobs.sqlite") as jobs:
        [(job, status, worker)] = jobs.execute(
            "SELECT job_id, status, worker_id FROM simulation_jobs"
        )
        assert jobs.execute("SELECT count(*) FROM simulation_job_attempts").fetchone() == (1,)
        [(released,)] = jobs.execute(
            "SELECT released_at FROM simulation_job_leases WHERE job_id=?", (job,)
        )
        assert released
    frozen = VisualBootstrapRecord.from_json(raw)
    decoded = frozen.to_payload()
    history = decoded["history"]
    assert status == "FAILED" and frozen.revision == 3
    assert not frozen.planning_source_usable and decoded["pending"]["effect"] == "PLAN"
    assert [item["request"]["kind"] for item in history] == [
        "RESERVE_INITIAL_CAPTURE",
        "COMPLETE_CAPTURE",
        "RESERVE_PLAN",
    ]
    for item in history:
        assert (
            VisualBootstrapTransitionInput.from_payload(item["request"]).to_payload()
            == (item["request"])
        )
    claim = history[-1]["request"]["current_lease"]
    assert claim["job_id"] == job and claim["worker_id"] == worker
    assert episode["terminal_reason"] == "WORKER_RUNTIME_SOURCE_INVALID"
    [stop] = [r["action"] for r in episode["verification_records"] if r["layer"] == "SAFE_STOP"]
    assert stop["success"] and stop["details"]["physics_steps"] == 0
    assert not stop["state_before"]["estop_engaged"] and stop["state_after"]["estop_engaged"]
    [capture] = [
        row for row in history[1]["request"]["operational_windows"] if row["kind"] == "capture"
    ]
    [age] = capture["age_constraints"]
    reservation = history[2]["request"]["operational_windows"]
    assert reservation[1]["domain"] == capture["domain"]
    assert reservation[1]["age_constraints"] == [age]
    assert age["lower_ns"] + age["max_age_ns"] == age["expiry_upper_ns"]
    assert age["max_age_ns"] == 5_000_000_000
    assert capture["effective_upper"]["value_ns"] == age["expiry_upper_ns"]
    assert frozen.definition.episode_id == frame.episode_id
    assert decoded["observation"]["checksum_sha256"] == frame.checksum_sha256
    assert (
        proposal.observation_evidence["model_snapshot_hash"]
        == frozen.definition.model_snapshot_hash
    )
    assert proposal.observation_evidence["role_bundle_hash"] == frozen.definition.role_bundle_hash
    stop_at = datetime.fromisoformat(stop["started_at"])
    assert not _proposal_usable(proposal.model_dump(mode="json"), frozen.definition, stop_at)
    return {
        "revision": 3,
        "pending_plan": True,
        "plans_adopted": 0,
        "lease_released": True,
        "capture_max_age_s": age["max_age_ns"] / 1e9,
        "capture_origin_bracket_ns": [age["lower_ns"], age["upper_ns"]],
        "capture_expiry_ns": age["expiry_upper_ns"],
        "expiry_inclusive": age["upper_age_inclusive"],
        "task_deadline_ns": capture["deadline_ns"],
        "operational_clock": capture["domain"]["api"],
        "response_side_operational_sample_saved": False,
        "proposal_type_check_at_recorded_stop": "SENTINEL_UNUSABLE_IN_PURE_CHECK",
        "safety_stop_confirmed": True,
    }


def inspect_colors(archive, input_frame):
    import numpy as np
    from PIL import Image

    ledger = read(archive / "allocation-ledger.json")
    matches = []
    for name in ledger["allocated_acquisition_ids"]:
        directory = archive / "frames" / name
        record = read(directory / "source-frame.json")
        if (
            record["observation"]["observation_id"] == input_frame.observation_id
            and record["instances_available"]
        ):
            assert record["observation"]["checksum_sha256"] == input_frame.checksum_sha256
            assert digest(directory / "rgb.png") == input_frame.evidence()["rgb_sha256"]
            matches.append((directory, record))
    [(directory, record)] = matches
    indices = np.frombuffer((directory / "instances.i32").read_bytes(), dtype="<i4")
    with Image.open(directory / "rgb.png") as image:
        rgb = np.asarray(image.convert("RGB")).reshape(-1, 3)
    assert len(rgb) == len(indices)
    geometry = ET.parse("assets/robots/franka_panda/scene.xml").find(".//geom[@name='object_geom']")
    color = tuple(map(float, geometry.attrib["rgba"].split()))
    assert color[0] > max(color[1:3])
    result = {"object_asset_rgba": color, "source_acquisition": directory.name}
    for geometry_name, channel in (("object_geom", 0), ("target_region_geom", 1)):
        [geom] = [
            int(key) for key, label in record["instance_labels"].items() if label == geometry_name
        ]
        selected = rgb[indices == geom]
        other = np.delete(selected, channel, axis=1)
        dominant = int(np.sum(selected[:, channel] > np.max(other, axis=1)))
        assert dominant == len(selected) and dominant > 0
        result[geometry_name] = {
            "pixel_count": len(selected),
            "dominant_channel": channel,
            "median_rgb": np.median(selected, axis=0).tolist(),
        }
    return result


def verify(trial):
    previous, role = setup(Path.cwd())
    outcome = read(trial / "outcome.json")
    run_dir = trial / "simulation" / outcome["artifact_root"] / "rgbd-attempts"
    [lease_dir] = list(run_dir.iterdir())
    episode_dir = lease_dir / "visual_episode"
    episode = read(episode_dir / "episode.json")
    frame, proposal, transport = reconstruct_reply(
        trial, episode, episode_dir / "frames/001", previous, role
    )
    archive = lease_dir / "raw_episode_v3"
    manifest = read(archive / "raw-artifacts.json")
    for name, expected in manifest["file_hashes"].items():
        assert digest(archive / name) == expected
    ledger = read(archive / "allocation-ledger.json")
    assert ledger["source_binding"] == "UNBOUND" and ledger["actual_observed_reset"]
    assert not ledger["allocated_action_span_ids"] and episode["executed_actions"] == 0
    assert not any((archive / name).exists() for name in ("raw-envelope.json", "raw-records.json"))
    boot = read_bootstrap(trial, frame, proposal, episode)
    frame_ages = {record["stage"]: record["age_s"] for record in read(trial / "frame-age.json")}
    assert 5 < frame_ages["RESPONSE"] <= frame_ages["PLAN_AFTER"] <= 10
    instruction = read(trial / "queued.json")["draft"]["user_instruction"]
    assert instruction == "Move the blue block to the green region."
    colors = inspect_colors(archive, frame)
    actual = read(episode_dir / "physical-evidence.json")
    [sample] = actual
    assert sample["physics_step"] == 120 and sample["episode_id"] == frame.episode_id
    half = sample["object_half_extent_xy_m"]
    center = sample["region_center_xy_m"]
    region = sample["region_half_extent_xy_m"]
    in_region = all(
        abs(sample["object_position_m"][i] - center[i]) + half[i] <= region[i] for i in range(2)
    )
    physical = read(episode_dir / "physical-outcome.json")
    assert not physical["success"] and physical["placed_stable_s"] == 0
    return {
        "commit": COMMIT,
        "scope": "ACTUAL_WORKBENCH_PAID_PLAN_READBACK_FIXED_S01",
        "transport": transport,
        "instruction": instruction,
        "real_frame_color_check": colors,
        "outer_frame_age_s": frame_ages,
        "job_status": outcome["status"],
        "bootstrap": boot,
        "terminal_reason": episode["terminal_reason"],
        "bound_raw": False,
        "raw_payload_hashes_verified": len(manifest["file_hashes"]),
        "skill_actions": 0,
        "final_physics_step": sample["physics_step"],
        "object_in_region": in_region,
        "verified_stable_placement_s": physical["placed_stable_s"],
        "formal_g3_increment": 0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trial", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("host_network_namespace")
    args = parser.parse_args()
    assert str(Path("/proc/self/ns/net").readlink()) != args.host_network_namespace
    sys.addaudithook(prohibit_network)
    save(args.output, verify(args.trial))
