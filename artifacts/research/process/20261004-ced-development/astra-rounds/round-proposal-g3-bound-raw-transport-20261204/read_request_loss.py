"""Independently verify the original pilot record without starting a worker."""

import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
from contextlib import closing
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_request_loss import HERE, HISTORICAL, ROOT, digest, prohibit_network, read, save


def verify_original_inventory(trial):
    round_name = "round-proposal-g3-request-loss-owner-deadline-readback-20261204"
    plan_path = HERE.parent / round_name / "plan.json"
    plan = read(plan_path)
    for name, expected in plan["prior_sha256"].items():
        assert digest(ROOT / name) == expected, name
    files = {}
    for path in trial.rglob("*"):
        assert not path.is_symlink(), path
        if path.is_file():
            files[path.relative_to(trial).as_posix()] = digest(path)
    assert files == plan["inputs_sha256"]
    return len(files)


def inspect_database(directory, worker, registration):
    assignment = registration["assignment"]

    def connection(name):
        path = directory / name
        assert not path.with_name(name + "-wal").exists()
        return closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True))

    with connection("jobs.sqlite") as jobs:
        jobs.execute("PRAGMA query_only=ON")
        assert jobs.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        [(job, run, state, seed, attempt, manifest)] = jobs.execute(
            "SELECT job_id, run_id, status, seed, attempt, manifest_json FROM simulation_jobs"
        )
        assert (job, run, state, seed, attempt) == (
            worker["job_id"],
            worker["run_id"],
            "TIMED_OUT",
            assignment["physics_seed"],
            1,
        )
        manifest = json.loads(manifest)
        assert manifest["source_hashes"] == registration["source_generation"]["sources"]
        assert manifest["compiled_scene_sha256"] == registration["compiled_scene_sha256"]
        assert manifest["pilot_assignment"] == assignment
        [(attempt_worker, closed, result, error)] = jobs.execute(
            "SELECT worker_id, ended_at, result, error FROM simulation_job_attempts"
        )
        assert attempt_worker == worker["worker_id"] and closed
        assert (result, error) == (state, "TimeoutError")
        [(lease, lease_job, lease_worker, acquired, released, expires)] = jobs.execute(
            "SELECT lease_id, job_id, worker_id, acquired_at, released_at, expires_at "
            "FROM simulation_job_leases"
        )
        assert (lease, lease_job, lease_worker) == (worker["lease_id"], job, attempt_worker)
        assert datetime.fromisoformat(acquired) < datetime.fromisoformat(released)
        assert datetime.fromisoformat(released) < datetime.fromisoformat(expires)
        lifecycle = list(
            jobs.execute(
                "SELECT next_status, reason_code FROM simulation_job_events "
                "ORDER BY stream_sequence"
            )
        )
        assert [row[0] for row in lifecycle] == [
            "CREATED",
            "QUEUED",
            "LEASED",
            "STARTING",
            "RUNNING",
            "TIMED_OUT",
        ]
    with connection("events.sqlite") as events:
        events.execute("PRAGMA query_only=ON")
        assert events.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        [(raw,)] = events.execute("SELECT payload_json FROM visual_bootstraps")
        bootstrap = json.loads(raw)
        stages = [row["request"]["kind"] for row in bootstrap["history"]]
        assert stages == ["RESERVE_INITIAL_CAPTURE", "COMPLETE_CAPTURE", "RESERVE_PLAN"]
        assert not bootstrap["planning_source_usable"]
        assert bootstrap["adopted_original_hash"] is None
        for table in ("visual_original_plans", "visual_owner_publications", "command_acks"):
            assert events.execute(f"SELECT count(*) FROM {table}").fetchone() == (0,)
    return {
        "lifecycle": lifecycle,
        "terminal_attempt_error_type": error,
        "lease_released_before_expiration": True,
        "bootstrap_stages": stages,
        "original_plans": 0,
        "command_acks": 0,
    }


def validate_cost_fields(payload):
    from cloud_edge_robot_arm.research.cost_ledger import RequestCost

    if set(payload) != set(RequestCost.model_fields):
        raise ValueError("unexpected historical request cost fields")
    return RequestCost.model_validate(payload)


def inspect_wire(case, settings):
    from cloud_edge_robot_arm.research.freeze_evidence import _registered_observation
    from cloud_edge_robot_arm.vision.messages import build_visual_messages
    from cloud_edge_robot_arm.vision.model_resolver import compatible_chat_generation
    from cloud_edge_robot_arm.vision.planner import VisualDecision, compatible_messages

    frame = _registered_observation(case / "frames/001")
    original = _registered_observation(case / "raw-frames/00001")
    assert frame.evidence() == original.evidence()
    [wire] = read(case / "wire-index.json")
    [cost] = read(case / "costs.json")["requests"]
    validated = validate_cost_fields(cost)
    controls = (cost | {"input_tokens": 1}, {k: v for k, v in cost.items() if k != "status"})
    for changed in controls:
        try:
            validate_cost_fields(changed)
        except ValueError:
            continue
        raise AssertionError("mutated request cost fields accepted")
    assert all(wire[key] == cost[key] for key in ("request_id", "model_role", "provider_version"))
    assert not wire["response_present"]
    assert wire["response_path"] is wire["response_sha256"] is None
    assert not list((case / "wire").glob("*.response.raw"))
    assert validated.status == "TIMEOUT" and validated.serialized_received_bytes == 0
    assert validated.monetary_cost is None
    raw = (case / wire["request_path"]).read_bytes()
    assert len(raw) == wire["serialized_sent_bytes"] == cost["serialized_sent_bytes"]
    assert hashlib.sha256(raw).hexdigest() == wire["request_sha256"]
    model = settings["model"]
    assert model == "gpt-6.2-sol" and settings["chat_path"] == wire["chat_path"]
    messages = build_visual_messages(
        read(case / "policy.json")["instruction"],
        frame,
        image_size=tuple(settings["image_size"]),
        coordinate_system=settings["coordinate_system"],
        decision_schema=VisualDecision.model_json_schema(),
    )
    assert len(messages[-1]["images"]) == 2
    expected = {
        "model": model,
        "messages": compatible_messages(messages),
        **compatible_chat_generation(model, settings["generation_parameters"]),
        "response_format": {"type": "json_object"},
    }
    assert json.dumps(expected).encode() == raw
    elapsed_ms = 1000 * (validated.finished_at - validated.sent_at).total_seconds()
    assert elapsed_ms > 0
    return frame, {
        "model": model,
        "packed_bytes": len(raw),
        "packed_sha256": wire["request_sha256"],
        "image_order": ["RGB", "DEPTH"],
        "local_attempts": 1,
        "local_attempt_status": cost["status"],
        "local_attempt_elapsed_ms": elapsed_ms,
        "cost_schema_negative_controls": len(controls),
        "provider_responses": 0,
    }


def inspect_recording(case, episode, frame):
    from cloud_edge_robot_arm.simulation.mujoco.episode_evaluator import (
        CompletionCriteria,
        PhysicalSample,
        _inside_region,
        evaluate_evidence,
    )

    raw = case / "raw_episode_v3"
    manifest = read(raw / "raw-artifacts.json")
    for name, expected in manifest["file_hashes"].items():
        path = (raw / name).resolve(strict=True)
        assert path.is_relative_to(raw.resolve()) and digest(path) == expected
    ledger = read(raw / "allocation-ledger.json")
    assert ledger["source_binding"] == "UNBOUND" and manifest["source_consistency"] == "INCOMPLETE"
    assert not ledger["observer_failures"] and ledger["actual_observed_reset"]
    assert manifest["allocated_actions"] == 0 and not ledger["allocated_action_span_ids"]
    for name in ("raw-records.json", "raw-envelope.json", "worker-source.json"):
        assert not (raw / name).exists()
    recorded_frame_ids = []
    for acquisition in ledger["allocated_acquisition_ids"]:
        directory = raw / "frames" / acquisition
        metadata = read(directory / "source-frame.json")
        if metadata["observation"]["observation_id"] == frame.observation_id:
            assert metadata["observation"]["checksum_sha256"] == frame.checksum_sha256
            assert (directory / "mask.u8").read_bytes() == frame.valid_mask_bytes()
            assert digest(directory / "rgb.png") == frame.evidence()["rgb_sha256"]
            assert digest(directory / "depth.f32") == frame.evidence()["depth_sha256"]
            recorded_frame_ids.append(acquisition)
    assert recorded_frame_ids

    operations = ledger["backend_operation_ledger"]
    assert not any(row["error_type"] for row in operations)
    stack = []
    matched = set()
    for row in operations:
        key = row["operation_id"], row["kind"]
        if row["phase"] == "BEGIN":
            assert key not in matched
            stack.append(key)
        else:
            assert row["phase"] == "END" and stack.pop() == key
            assert row["episode_id"] == frame.episode_id
            matched.add(key)
    assert not stack and len(matched) == ledger["backend_operation_allocations"]
    [reset] = [row for row in operations if (row["kind"], row["phase"]) == ("RESET", "END")]
    assert reset["physics_step"] == 0 and reset["episode_id"] == frame.episode_id
    integrated = [
        row["physics_step"]
        for row in operations
        if (row["kind"], row["phase"]) == ("PHYSICS", "END")
    ]
    commands = [row for row in operations if row["kind"] == "COMMAND"]
    assert [row["phase"] for row in commands] == ["BEGIN", "END", "BEGIN", "END"]
    assert {row["physics_step"] for row in commands} == {integrated[-1]}
    assert operations[-1] == commands[-1]
    assert operations[-3]["kind"] == operations[-2]["kind"] == "CONTROL"
    [stop] = [
        row["action"] for row in episode["verification_records"] if row["layer"] == "SAFE_STOP"
    ]
    assert stop["success"] and not stop["state_before"]["estop_engaged"]
    assert stop["state_after"]["estop_engaged"] and stop["details"]["physics_steps"] == 0
    assert not (case / "commands.json").exists() and not (case / "fault-events.json").exists()
    [clock] = [row for row in episode["verification_records"] if row["layer"] == "CLOCK_MAPPING"]
    samples = []
    for row in read(case / "physical-evidence.json"):
        for key in ("contact_pairs", "self_collision_checked_pairs"):
            row[key] = tuple(tuple(pair) for pair in row[key])
        samples.append(PhysicalSample(**row))
    steps = [row.physics_step for row in samples]
    assert steps == list(range(120, integrated[-1] + 1))
    assert integrated == list(range(1, integrated[-1] + 1))
    assert {row.episode_id for row in samples} == {frame.episode_id}
    criteria = CompletionCriteria(object_id="object", target_region_id="target_region")
    outcome = evaluate_evidence(samples, criteria, evaluation_start_step=120)
    assert json.loads(json.dumps(asdict(outcome))) == read(case / "physical-outcome.json")
    assert not outcome.success and outcome.placed_stable_s == 0
    gap_result = evaluate_evidence(samples[:1] + samples[2:], criteria)
    assert gap_result.failure_reason == "NONCONTIGUOUS_EVIDENCE"
    return {
        "settle_steps": steps[0],
        "wait_steps": steps[-1] - steps[0],
        "final_physics_step": steps[-1],
        "post_stop_integrations": 0,
        "safe_stop_confirmed": True,
        "protection_command_operations": len(commands) // 2,
        "protection_command_boundaries": len(commands),
        "full_command_payload_file_available": False,
        "standalone_fault_file_available": False,
        "source_binding": ledger["source_binding"],
        "source_consistency": manifest["source_consistency"],
        "verified_raw_payload_hashes": len(manifest["file_hashes"]),
        "acquisition_allocations": len(ledger["allocated_acquisition_ids"]),
        "request_frame_matches": recorded_frame_ids,
        "clock": clock,
        "missing_step_control": gap_result.failure_reason,
        "physical_outcome": {
            "success": outcome.success,
            "stable_placement_seconds": outcome.placed_stable_s,
            "final_object_inside_region": _inside_region(samples[-1]),
            "failure_reason": outcome.failure_reason,
            "safety_assessment": outcome.safety_assessment,
            "evidence_samples": len(samples),
        },
    }


def verify(trial):
    original_files = verify_original_inventory(trial)
    assert (trial / "run.exit").read_text().strip() == "0"
    assert (trial / "preflight-a.json").read_bytes() == (trial / "preflight-b.json").read_bytes()
    registration = read(trial / "preflight-a.json")
    claim = read(trial / "claim.json")
    assert claim["registration_sha256"] == digest(trial / "preflight-a.json")
    assert claim["network_namespace_isolated"]
    role_report = trial / "role-probe/role-probe-report.json"
    assert digest(role_report) == registration["role_report_sha256"]
    case = trial / "case"
    outcome = read(trial / "outcome.json")
    worker = read(case / "pilot-worker-source.json")
    assert outcome["worker_source"] == worker
    assert outcome["terminal_reason"] == "PILOT_RUNTIME_TimeoutError"
    episode = read(case / "episode.json")
    assert not episode["success"] and episode["executed_actions"] == 0
    assert episode["terminal_reason"] == "WORKER_RUNTIME_SOURCE_INVALID"
    frame, wire = inspect_wire(case, read(role_report)["request_settings"])
    network_log = (trial / "network.strace").read_text()
    assert not re.search(r"\b(?:connect|sendto|sendmsg|sendmmsg)\(", network_log)
    assert "socket(AF_INET" not in network_log
    assert network_log.strip()
    return {
        "scope": registration["scope"],
        "assignment_id": claim["assignment_id"],
        "seed": registration["assignment"]["physics_seed"],
        "references_compared": registration["references_compared"],
        "nearest_reference_gap_m": registration["nearest_reference"]["axis_gap_m"],
        "matched_historical_sources": len(registration["source_generation"]["sources"]),
        "verified_original_files": original_files,
        "current_source_drift": registration["source_generation"]["current_source_drift"],
        "job": inspect_database(trial / worker["database_directory"], worker, registration),
        "wire": wire
        | {
            "provider_requests": 0,
            "network_trace_sha256": digest(trial / "network.strace"),
        },
        "recording": inspect_recording(case, episode, frame),
        "terminal_reason": episode["terminal_reason"],
        "outer_pilot_reason": outcome["terminal_reason"],
        "pilot_wall_seconds": outcome["wall_duration_s"],
        "skill_actions": episode["executed_actions"],
        "formal_g3_added": 0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trial", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("host_network_namespace")
    args = parser.parse_args()
    os.umask(0o077)
    assert Path.cwd() == HISTORICAL
    assert str(Path("/proc/self/ns/net").readlink()) != args.host_network_namespace
    sys.addaudithook(prohibit_network)
    save(args.output, verify(args.trial))
