"""Independently join B0 budget, original wire, worker authority and physical samples."""

import argparse
import json
import shutil
import sqlite3
from collections import Counter
from contextlib import closing
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory

from read_development_placements import file_hash, read
from run_single_native import LIMIT, XML

from cloud_edge_robot_arm.datasets.rgbd.models import content_digest
from cloud_edge_robot_arm.research.raw_episode_v3 import (
    RawEpisodeEnvelopeV3,
    RawEpisodeRecordsV3,
    validate_raw_episode_v3,
)
from cloud_edge_robot_arm.simulation.mujoco.episode_evaluator import (
    CompletionCriteria,
    PhysicalSample,
    evaluate_evidence,
)


def physical_readback(case, reset):
    path = case / "physical-evidence.json"
    rows = read(path)
    for row in rows:
        for name in (
            "object_position_m",
            "object_half_extent_xy_m",
            "region_center_xy_m",
            "region_half_extent_xy_m",
        ):
            row[name] = tuple(row[name])
        for name in ("contact_pairs", "self_collision_checked_pairs"):
            row[name] = tuple(tuple(pair) for pair in row[name])
    samples = [PhysicalSample(**row) for row in rows]
    assert samples[0].physics_step == 120
    if reset is not None:
        assert samples[0].episode_id == reset["episode_id"]
        assert samples[0].sim_time_s == reset["sim_time_s"]
    outcome = evaluate_evidence(
        samples, CompletionCriteria("object", "target_region"), evaluation_start_step=120
    )
    recorded = read(case / "physical-outcome.json")
    assert json.loads(json.dumps(asdict(outcome))) == recorded
    final = samples[-1]
    fit_margins = [
        boundary - abs(position - center) - footprint
        for position, center, footprint, boundary in zip(
            final.object_position_m[:2],
            final.region_center_xy_m,
            final.object_half_extent_xy_m,
            final.region_half_extent_xy_m,
            strict=True,
        )
    ]
    return {
        **recorded,
        "final_object_position_m": final.object_position_m,
        "region_center_xy_m": final.region_center_xy_m,
        "final_fit_margins_m": fit_margins,
        "final_supported": abs(final.object_bottom_z_m - final.table_height_m) <= 0.005,
        "final_gripper_open": final.gripper_open,
        "input_sha256": file_hash(path),
    }


def transport_readback(case, root, reset):
    wire = read(case / "wire-index.json")
    costs = read(case / "costs.json")
    budget = read(root / "transport-summary.json")
    original = {record["request_id"]: record for record in costs["requests"]}
    assert len(original) == len(costs["requests"]) == len(wire)
    checkpoint_file = root / "transport-checkpoints.jsonl"
    checkpoints = (
        [json.loads(line) for line in checkpoint_file.read_text().splitlines()]
        if checkpoint_file.is_file()
        else []
    )
    for permit in budget["permits"]:
        events = [
            row["event"] for row in checkpoints if row["permit"]["number"] == permit["number"]
        ]
        sequence = ["RESERVED", "SETTLED"]
        if permit["http_request_entered"]:
            sequence.insert(1, "HTTP_REQUEST_ENTERED")
        assert events == sequence
    used = Counter(permit["request_sha256"] for permit in budget["permits"])
    reads = []
    for packet in wire:
        cost = original[packet["request_id"]]
        request = case / packet["request_path"]
        assert file_hash(request) == packet["request_sha256"] and used[packet["request_sha256"]] > 0
        used[packet["request_sha256"]] -= 1
        assert (
            request.stat().st_size
            == packet["serialized_sent_bytes"]
            == cost["serialized_sent_bytes"]
        )
        assert packet["model_role"] == cost["model_role"]
        assert packet["provider_version"] == cost["provider_version"]
        assert read(request)["model"] == "gpt-6.2-sol" and cost["is_cloud_model"]
        if packet["response_present"]:
            response = case / packet["response_path"]
            assert file_hash(response) == packet["response_sha256"]
            assert packet["response_request_id"] == packet["request_id"]
            assert (
                response.stat().st_size
                == packet["serialized_received_bytes"]
                == cost["serialized_received_bytes"]
            )
            usage = read(response).get("usage")
        else:
            assert cost["serialized_received_bytes"] == 0
            usage = None
        reads.append(
            {
                "request_id": packet["request_id"],
                "role": cost["model_role"],
                "status": cost["status"],
                "request_sha256": packet["request_sha256"],
                "response_sha256": packet["response_sha256"],
                "response_present": packet["response_present"],
                "total_tokens": usage.get("total_tokens") if isinstance(usage, dict) else None,
                "monetary_cost": cost["monetary_cost"],
            }
        )
    assert len(wire) <= budget["reserved_requests"] <= 2 and budget["max_in_flight"] <= 1
    assert sum(row["response_present"] for row in reads) <= budget["http_request_entries"] <= 2
    if budget["http_request_entries"]:
        assert reset["passed"] and reset["nearest_reference"]["axis_gap_m"] > LIMIT
    return {
        "permitted_attempts": budget["reserved_requests"],
        "http_lower_entries": budget["http_request_entries"],
        "max_in_flight": budget["max_in_flight"],
        "local_denials": budget["rejected"],
        "wire_responses": sum(row["response_present"] for row in reads),
        "ledger_settlement": costs["settlement"],
        "requests": reads,
    }


def read_raw(case, reset):
    folder = case / "raw_episode_v3"
    report = read(folder / "raw-artifacts.json")
    for relative, expected in report["file_hashes"].items():
        assert file_hash(folder / relative) == expected
    envelope_path = folder / "raw-envelope.json"
    records_path = folder / "raw-records.json"
    shape = {"source_consistency": report["source_consistency"], "reasons": report["reasons"]}
    if envelope_path.is_file() and records_path.is_file():
        envelope = RawEpisodeEnvelopeV3.from_json(envelope_path.read_text())
        records = RawEpisodeRecordsV3.from_json(records_path.read_text())
        view = validate_raw_episode_v3(envelope, records)
        assert view.to_payload() == read(folder / "raw-consistency.json")
        shape["validated_raw_status"] = view.status
        shape["raw_episode_id"] = envelope.identity.episode_id
        if reset is not None:
            assert shape["raw_episode_id"] == reset["episode_id"]
        shape["intervals"] = dict(Counter(row.kind for row in records.intervals))
    return shape


def read_job(root, source):
    database = root / source["database_directory"] / "jobs.sqlite"
    with TemporaryDirectory(prefix="bigsmall-b0-job-read-") as temporary:
        copy = Path(temporary) / database.name
        shutil.copy2(database, copy)
        wal = database.with_name(database.name + "-wal")
        if wal.is_file():
            shutil.copy2(wal, copy.with_name(wal.name))
        with closing(sqlite3.connect(copy.as_uri() + "?mode=ro", uri=True)) as connection:
            jobs = connection.execute(
                "SELECT status, attempt, timeout_seconds FROM simulation_jobs WHERE job_id=?",
                (source["job_id"],),
            ).fetchall()
            attempts = connection.execute(
                "SELECT result, ended_at FROM simulation_job_attempts WHERE job_id=?",
                (source["job_id"],),
            ).fetchall()
            leases = connection.execute(
                "SELECT acquired_at, heartbeat_at, released_at FROM simulation_job_leases "
                "WHERE job_id=?",
                (source["job_id"],),
            ).fetchall()
    assert jobs == [(source["status"], 1, 120)]
    assert len(attempts) == len(leases) == 1
    result, ended_at = attempts[0]
    acquired_at, heartbeat_at, released_at = leases[0]
    assert result == source["attempt_result"] and ended_at and released_at
    return {
        "status": source["status"],
        "attempt": 1,
        "attempt_result": result,
        "attempt_closed": bool(ended_at),
        "lease_released": bool(released_at),
        "heartbeat_observed": heartbeat_at > acquired_at,
        "task_timeout_s": 120,
        "database_sha256": file_hash(database),
    }


def read_case(root):
    assignment = read(root / "assignment.json")
    case = root / "cases" / assignment["assignment_id"]
    reset_path = root / "native-reset-recheck.json"
    reset = read(reset_path) if reset_path.is_file() else None
    source = read(case / "pilot-worker-source.json")
    assert source["compiled_scene_sha256"] == XML
    assert source["pilot_assignment_hash"] == content_digest(assignment)
    assert source["attempt"] == 1 and source["task_timeout_s"] == 120
    assert source["research_acceptance"] == "NOT_ACCEPTED"
    policy_path = case / "policy.json"
    episode_path = case / "episode.json"
    commands_path = case / "commands.json"
    if policy_path.is_file():
        policy = read(policy_path)
        assert policy["advance_physics_during_wait"] and policy["supervision_period_s"] == 5
        assert policy["device_pipeline"] == "OPENCV"
    outcome = read(episode_path) if episode_path.is_file() else None
    timeline = None
    if outcome is not None:
        records = outcome["verification_records"]
        timeline = {
            "counts_by_layer": dict(Counter(row["layer"] for row in records)),
            "safe_stops": [
                {"success": row["action"]["success"], "type": row["action"]["action_type"]}
                for row in records
                if row["layer"] == "SAFE_STOP"
            ],
            "supervision": [row for row in records if row["layer"] == "SUPERVISION_SUMMARY"],
            "clock": [row for row in records if row["layer"] == "CLOCK_MAPPING"],
            "online_reported_complete": outcome["online_reported_complete"],
            "executed_actions": outcome["executed_actions"],
            "reason": outcome["terminal_reason"],
        }
    return {
        "scope": "SINGLE_MUJOCO_DEVELOPMENT_CASE",
        "model": "gpt-6.2-sol",
        "formal_credited": 0,
        "seed": assignment["physics_seed"],
        "scene_hash": assignment["scene_hash"],
        "group_id": assignment["group_id"],
        "reset": reset,
        "transport": transport_readback(case, root, reset),
        "physical": physical_readback(case, reset) if outcome is not None else None,
        "native_decision": timeline,
        "native_commands": len(read(commands_path)) if commands_path.is_file() else None,
        "job": read_job(root, source),
        "raw": read_raw(case, reset),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.output.open("x") as output:
        json.dump(read_case(args.input), output, sort_keys=True, indent=2)
        output.write("\n")
