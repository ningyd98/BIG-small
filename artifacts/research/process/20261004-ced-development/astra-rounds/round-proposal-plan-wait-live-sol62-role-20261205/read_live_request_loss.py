"""Reconstruct the new MuJoCo worker's real request, ownership, and safety outcome."""

import argparse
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
from run_live_role import HERE, digest, load_stage, prohibit_network, read, save


def inspect_worker(worker, assignment, expected_sources):
    case = worker / "case"
    source = read(case / "pilot-worker-source.json")
    database = worker / source["database_directory"]

    def connection(name):
        path = database / name
        assert not path.with_name(name + "-wal").exists()
        result = sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)
        result.execute("PRAGMA query_only=ON")
        assert result.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        return closing(result)

    with connection("jobs.sqlite") as jobs:
        [(job, run, state, seed, attempt, manifest)] = jobs.execute(
            "SELECT job_id, run_id, status, seed, attempt, manifest_json FROM simulation_jobs"
        )
        assert (job, run, seed, attempt) == (
            source["job_id"],
            source["run_id"],
            assignment["physics_seed"],
            1,
        )
        assert state == source["status"]
        manifest = json.loads(manifest)
        assert manifest["source_hashes"] == expected_sources
        assert manifest["pilot_assignment"] == assignment
        [(attempt_owner, closed, result, error)] = jobs.execute(
            "SELECT worker_id, ended_at, result, error FROM simulation_job_attempts"
        )
        assert attempt_owner == source["worker_id"] and closed and result == state
        [(lease, lease_job, lease_worker, acquired, released, expires)] = jobs.execute(
            "SELECT lease_id, job_id, worker_id, acquired_at, released_at, expires_at "
            "FROM simulation_job_leases"
        )
        assert (lease, lease_job, lease_worker) == (source["lease_id"], job, attempt_owner)
        assert datetime.fromisoformat(acquired) < datetime.fromisoformat(released)
        assert datetime.fromisoformat(released) < datetime.fromisoformat(expires)
        events = list(
            jobs.execute(
                "SELECT next_status, reason_code FROM simulation_job_events "
                "ORDER BY stream_sequence"
            )
        )
    with connection("events.sqlite") as event_store:
        [(raw,)] = event_store.execute("SELECT payload_json FROM visual_bootstraps")
        bootstrap = json.loads(raw)
        stages = [row["request"]["kind"] for row in bootstrap["history"]]
        assert stages == ["RESERVE_INITIAL_CAPTURE", "COMPLETE_CAPTURE", "RESERVE_PLAN"]
        assert (
            not bootstrap["planning_source_usable"] and bootstrap["adopted_original_hash"] is None
        )
        for name in ("visual_original_plans", "visual_owner_publications", "command_acks"):
            assert event_store.execute(f"SELECT count(*) FROM {name}").fetchone() == (0,)

    return {
        "state": state,
        "attempt_closed": True,
        "lease_released": True,
        "attempt_message": error,
        "lifecycle": events,
        "bootstrap_stages": stages,
        "task_started_at": source["task_started_at"],
        "task_timeout_s": source["task_timeout_s"],
    }


def inspect_physics(case, observation, episode):
    from cloud_edge_robot_arm.simulation.mujoco.episode_evaluator import (
        CompletionCriteria,
        PhysicalSample,
        _inside_region,
        evaluate_evidence,
    )

    raw = case / "raw_episode_v3"
    declaration = read(raw / "raw-artifacts.json")
    for name, expected in declaration["file_hashes"].items():
        path = (raw / name).resolve(strict=True)
        assert path.is_relative_to(raw) and digest(path) == expected
    ledger = read(raw / "allocation-ledger.json")
    assert (
        ledger["source_binding"] == "UNBOUND" and declaration["source_consistency"] == "INCOMPLETE"
    )
    assert ledger["actual_observed_reset"] and not ledger["allocated_action_span_ids"]
    assert not ledger["observer_failures"]
    frames = []
    for name in ledger["allocated_acquisition_ids"]:
        directory = raw / "frames" / name
        metadata = read(directory / "source-frame.json")
        obs = metadata["observation"]
        if obs["observation_id"] == observation.observation_id:
            assert obs["checksum_sha256"] == observation.checksum_sha256
            assert digest(directory / "rgb.png") == observation.evidence()["rgb_sha256"]
            assert digest(directory / "depth.f32") == observation.evidence()["depth_sha256"]
            assert (directory / "mask.u8").read_bytes() == observation.valid_mask_bytes()
            frames.append(name)
    assert frames
    assert not any((raw / name).exists() for name in ("raw-envelope.json", "raw-records.json"))
    operations = ledger["backend_operation_ledger"]
    steps = [
        row["physics_step"]
        for row in operations
        if (row["kind"], row["phase"]) == ("PHYSICS", "END")
    ]
    assert steps == list(range(1, steps[-1] + 1))
    reset = [row for row in operations if (row["kind"], row["phase"]) == ("RESET", "END")]
    assert len(reset) == 1 and reset[0]["episode_id"] == observation.episode_id
    stops = [
        row["action"] for row in episode["verification_records"] if row["layer"] == "SAFE_STOP"
    ]
    [stop] = stops
    assert stop["success"] and not stop["state_before"]["estop_engaged"]
    assert stop["state_after"]["estop_engaged"] and stop["details"]["physics_steps"] == 0
    command_operations = [
        row for row in operations if (row["kind"], row["phase"]) == ("COMMAND", "END")
    ]
    assert len(command_operations) == 2
    assert all(row["physics_step"] == steps[-1] for row in command_operations)
    command_file = case / "commands.json"
    commands = read(command_file) if command_file.exists() else None
    if commands is not None:
        assert [row["type"] for row in commands] == ["hold_current_joints", "emergency_stop"]
        assert [row["physics_step"] for row in commands] == [steps[-1], steps[-1]]
        assert all(row["accepted"] for row in commands)
    fault_file = case / "fault-events.json"
    if fault_file.exists():
        assert read(fault_file) == []

    evidence = []
    for item in read(case / "physical-evidence.json"):
        for key in ("contact_pairs", "self_collision_checked_pairs"):
            item[key] = tuple(tuple(pair) for pair in item[key])
        evidence.append(PhysicalSample(**item))
    assert [row.physics_step for row in evidence] == list(range(120, steps[-1] + 1))
    assert {row.episode_id for row in evidence} == {observation.episode_id}
    evaluation = evaluate_evidence(
        evidence,
        CompletionCriteria(object_id="object", target_region_id="target_region"),
        evaluation_start_step=120,
    )
    assert json.loads(json.dumps(asdict(evaluation))) == read(case / "physical-outcome.json")
    return {
        "settle_steps": 120,
        "wait_steps": steps[-1] - 120,
        "final_physics_step": steps[-1],
        "physical_samples": len(evidence),
        "stable_placement_s": evaluation.placed_stable_s,
        "final_object_inside_region": _inside_region(evidence[-1]),
        "success": evaluation.success,
        "base_safety_assessment": evaluation.safety_assessment,
        "safe_stop": True,
        "safe_stop_started_at": stop["started_at"],
        "protection_command_operations": len(command_operations),
        "normal_command_and_fault_exports": command_file.exists() and fault_file.exists(),
        "post_stop_physics": 0,
        "raw_hashes_verified": len(declaration["file_hashes"]),
        "matched_request_acquisitions": frames,
        "source_binding": ledger["source_binding"],
        "source_consistency": declaration["source_consistency"],
    }


def main(args):
    _, manifest, _ = load_stage(args)
    prior_code = HERE.parent / "round-proposal-g3-bound-raw-transport-20261204"
    current_imports = list(sys.path)
    sys.path.insert(0, str(prior_code))
    from read_request_loss import inspect_wire

    sys.path[:] = current_imports
    trial = args.output
    worker = trial / "worker"
    case = worker / "case"
    intent = read(trial / "worker-preflight-a.json")
    role_report = read(trial / "nominal/probe/role-probe-report.json")
    claim = read(trial / "worker.claim.json")
    assert claim["registration_sha256"] == digest(trial / "worker-preflight-a.json")
    assert claim["candidate_commit"] == manifest["commit"] and claim["network_namespace_isolated"]
    assert (trial / "worker.exit").read_text().strip() == "0"
    network_trace = (trial / "worker-network.strace").read_text()
    assert network_trace.strip() and "socket(AF_INET" not in network_trace
    assert not re.search(r"\b(?:connect|sendto|sendmsg|sendmmsg)\(", network_trace)
    episode = read(case / "episode.json")
    outer = read(worker / "outcome.json")
    costs = read(case / "costs.json")["requests"]
    [cost] = costs
    observation, wire = inspect_wire(case, role_report["request_settings"])
    physics = inspect_physics(case, observation, episode)
    job = inspect_worker(worker, intent["assignment"], intent["worker_sources"])
    delay = (
        datetime.fromisoformat(physics["safe_stop_started_at"])
        - datetime.fromisoformat(cost["finished_at"])
    ).total_seconds()
    assert delay >= 0 and episode["executed_actions"] == 0 and not physics["success"]
    recovered_delivery = (
        job["state"] == "FAILED"
        and outer["terminal_reason"] == "MODEL_REQUEST_FAILED"
        and episode["terminal_reason"] == "MODEL_REQUEST_FAILED"
        and physics["normal_command_and_fault_exports"]
    )
    save(
        args.result,
        {
            "scope": "ACTUAL_QUALIFIED_MUJOCO_WORKER_LOSS_ONLY",
            "commit": manifest["commit"],
            "seed": intent["assignment"]["physics_seed"],
            "independent_geometry_gap_m": intent["nearest_reference"]["axis_gap_m"],
            "role_report_sha256": intent["role_report_sha256"],
            "model_failure_delivered_before_job_deadline": recovered_delivery,
            "job": job,
            "physics": physics,
            "request": wire | {"actual_provider_requests": 0},
            "local_cost_finish_to_safe_stop_s": delay,
            "skill_actions": episode["executed_actions"],
            "terminal_reason": episode["terminal_reason"],
            "outer_pilot_reason": outer["terminal_reason"],
            "pilot_wall_seconds": outer["wall_duration_s"],
            "formal_g3_increment": 0,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("result", type=Path)
    parser.add_argument("host_network_namespace")
    args = parser.parse_args()
    os.umask(0o077)
    assert str(Path("/proc/self/ns/net").readlink()) != args.host_network_namespace
    sys.addaudithook(prohibit_network)
    main(args)
