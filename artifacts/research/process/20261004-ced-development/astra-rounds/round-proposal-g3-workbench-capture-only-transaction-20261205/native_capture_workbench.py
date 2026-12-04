"""Replay frozen cloud text offline through real Workbench, Boottime, SQLite and MuJoCo."""

import argparse
import fcntl
import json
import os
import sqlite3
import sys
import time
from contextlib import ExitStack, closing
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

from _pytest.monkeypatch import MonkeyPatch
from native_stop import RENDERER_LOCKS, select_renderer


def role(output, qualified):
    from cloud_edge_robot_arm.simulation_runtime.worker import VISUAL_WORKER_FACTORY_SOURCE_PATHS
    from cloud_edge_robot_arm.vision.model_resolver import resolve_visual_planner
    from cloud_edge_robot_arm.vision.raw_recorder_v3 import RECORDER_SOURCE_PATHS
    from cloud_edge_robot_arm.vision.role_models import cloud_request_settings, configuration_hash
    from cloud_edge_robot_arm.vision.worker_runtime import REQUIRED_WORKER_RUNTIME_SOURCES
    from tests.test_ced_runtime_binding import role_binding

    sources = output / "source"
    sources.mkdir()
    fixture, binding = role_binding(sources)
    snapshot = replace(
        fixture.model_snapshot,
        image_size=tuple(qualified["image_size"]),
        coordinate_system=qualified["coordinate_system"],
        grasp_profile=qualified["grasp_profile"],
    )
    planner = resolve_visual_planner(snapshot, api_key="", allow_paid=False)
    cloud = replace(
        binding.bundle.cloud_snapshot,
        request_config_hash=configuration_hash(cloud_request_settings(planner)),
    )
    planner.role_snapshot = cloud
    binding = replace(
        binding,
        bundle=replace(binding.bundle, cloud_snapshot=cloud),
        edge_policy=binding.evidence()["edge_policy"],
    )
    for name in (
        REQUIRED_WORKER_RUNTIME_SOURCES | VISUAL_WORKER_FACTORY_SOURCE_PATHS | RECORDER_SOURCE_PATHS
    ):
        target = sources / name
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes(Path(name).read_bytes())
    binding.validate(planner)
    return planner, binding


def run(args, egl):
    from cloud_edge_robot_arm.repositories.event_autonomy import SQLiteEventAutonomyRepository
    from cloud_edge_robot_arm.repositories.event_autonomy.visual_capture_only import InitialFrameCaptureRecord
    from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend
    from cloud_edge_robot_arm.simulation_runtime.worker import SimulationWorker
    from cloud_edge_robot_arm.simulation_workbench.models import ExperimentDraft
    from cloud_edge_robot_arm.simulation_workbench.service import SimulationWorkbenchService
    from cloud_edge_robot_arm.vision.raw_recorder_v3 import VisualRawRecorderV3, _digest

    archive = json.loads(args.archived_episode.read_bytes())
    [cloud_reply] = [
        record for record in archive["verification_records"] if record["layer"] == "MODEL_RETURN"
    ]
    raw_text = cloud_reply["raw_text"]
    qualified = cloud_reply["evidence"]["model_snapshot"]
    assert qualified["coordinate_system"] == "normalized_1000"
    assert qualified["image_size"] == [320, 240]
    assert json.loads(raw_text)["skills"] == [
        "MOVE_ABOVE", "APPROACH", "GRASP", "LIFT", "MOVE_TO_REGION", "PLACE", "RELEASE", "RETREAT",
    ]
    args.output.mkdir(mode=0o700)
    os.environ["SIMULATION_RUNTIME_DB"] = str(args.output / "jobs.sqlite")
    planner, binding = role(args.output, qualified)
    draft = ExperimentDraft(
        backend="MUJOCO", run_type="SINGLE", input_mode="RGBD", execution_scope="VISION_CLOSED_LOOP",
        scenarios=["S01_NORMAL_STATIC"], control_modes=["PCSC"], seeds=[args.seed],
        user_instruction="Move the red block to the green region.",
        parameter_overrides={
            "advance_physics_during_wait": False,
            "timeout_seconds": 120,
            "plan_reply_age_policy": "ORIGINAL_FRAME_10S_V1",
            "initial_frame_refresh_policy": "CAPTURE_ONLY_V1",
        },
    )
    service = SimulationWorkbenchService(artifact_root=args.output)
    service.runtime.start()
    service.runtime.dispatcher.stop()
    jobs = service.runtime.repository
    assert not jobs.list_jobs()
    validation = service.validate(draft)
    assert validation.valid and not validation.blockers and validation.run_count == 1
    registered = service.create_run(draft)
    [job] = jobs.list_jobs()
    assert job.seed == args.seed == job.draft["seeds"][0]
    assert job.run_id == registered.run_id and job.status.value == "QUEUED"
    assert job.manifest["normalized_config"]["seeds"] == [args.seed]
    assert job.draft["parameter_overrides"] == job.manifest["normalized_config"]["parameter_overrides"]
    (args.output / "queued.json").write_text(
        json.dumps({"job_seed": job.seed, "manifest_seeds": job.manifest["normalized_config"]["seeds"],
                    "job_id": job.job_id, "run_id": job.run_id, "validation_id": validation.manifest.manifest_id,
                    "source_commit": job.source_commit, "source_tree_hash": job.source_tree_hash}, sort_keys=True)
        + "\n"
    )
    event_path = args.output / "events.db"
    events = SQLiteEventAutonomyRepository(event_path)
    worker = SimulationWorker(
        worker_id=f"capture-only-replay-{args.seed}", backend="MUJOCO", repository=jobs,
        artifact_root=args.output, planner_factory=lambda: planner, visual_role_binding=binding,
        visual_event_repository=events, visual_robot_id=f"capture-only-arm-{args.seed}",
        operational_time_mode="UTC_LEGACY_VETO",
    )
    transport = []
    camera_uses = []
    simulator = []

    original_initialize = MuJoCoPhysicsBackend.initialize
    original_reset = MuJoCoPhysicsBackend.reset

    def initialize_native(owner, config, **kwargs):
        assert config.seed == job.seed == args.seed
        result = original_initialize(owner, config, **kwargs)
        simulator.append({"operation": "initialize", "seed": config.seed})
        return result

    def reset_native(owner, scenario):
        assert scenario.seed == job.seed == args.seed and scenario.scenario_id == "S01_NORMAL_STATIC"
        result = original_reset(owner, scenario)
        assert owner.total_physics_steps == 0
        simulator.append({
            "operation": "reset", "seed": scenario.seed, "episode": owner._episode_id,
            "step": owner.total_physics_steps, "initial_state_sha256": _digest(owner.current_physics_observation()),
        })
        return result

    def report(messages, schema):
        assert len(messages) == 2 and len(messages[1]["images"]) == 2
        assert schema["properties"]["skills"]["anyOf"][1]["prefixItems"]
        transport.append(time.monotonic())
        time.sleep(args.delay)
        return {"choices": [{"message": {"content": raw_text}}]}

    original_capture = VisualRawRecorderV3.capture

    def actual_capture(recorder, *, source_only=False):
        taken = None
        if source_only:
            current = jobs.get_job(job.job_id)
            with closing(sqlite3.connect(f"file:{event_path}?mode=ro", uri=True)) as independent:
                independent.execute("PRAGMA query_only=ON")
                [row] = independent.execute(
                    "SELECT claim_id,status,payload_json,record_hash FROM visual_initial_frame_captures"
                ).fetchall()
            observed_ns = time.clock_gettime_ns(time.CLOCK_BOOTTIME)
            receipt = InitialFrameCaptureRecord.model_validate_json(row[2])
            assert receipt.status == row[1] == "TAKEN" and receipt.origin.claim_id == row[0]
            assert receipt.digest() == row[3] and receipt.captured is None
            assert receipt.origin.task_id == recorder.backend._episode_id
            assert current.lease_id == recorder._identity.owner_identity.lease_id
            assert current.seed == recorder.backend._scenario.seed == args.seed
            taken = {
                "claim_id": row[0], "status": row[1], "record_hash": row[3],
                "observed_before_original_capture_boottime_ns": observed_ns,
            }
        frame = original_capture(recorder, source_only=source_only)
        camera_uses.append({
            "source_only": source_only, "renderer": egl.current_fingerprint()["renderer"],
            "taken_before_camera": taken, "cutoff_boottime_ns": time.clock_gettime_ns(time.CLOCK_BOOTTIME),
        })
        return frame

    try:
        with MonkeyPatch.context() as local:
            local.setattr(planner, "_request_visual", report)
            local.setattr(VisualRawRecorderV3, "capture", actual_capture)
            local.setattr(MuJoCoPhysicsBackend, "initialize", initialize_native)
            local.setattr(MuJoCoPhysicsBackend, "reset", reset_native)
            assert worker.poll_once()
        terminal = jobs.get_job(job.job_id)
        result = {
            "model_transport": "OFFLINE_FROZEN_GPT_6_2_SOL_REPLY", "actual_external_requests": 0,
            "archived_response_sha256": sha256(raw_text.encode()).hexdigest(), "delay_s": args.delay,
            "simulation_job": terminal.job_id, "run_id": terminal.run_id, "job_status": terminal.status.value,
            "job_seed": terminal.seed, "job_error": terminal.error_message,
            "transport_fixture_calls": len(transport), "camera_uses": camera_uses,
            "actual_simulator_initialization": simulator,
            "simulation_entry": "SimulationWorkbenchService.create_run -> SimulationWorker.poll_once",
            "software_episode_calls": 0,
        }
        (args.output / "diagnostic.json").write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result, sort_keys=True))
    finally:
        events.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("archived_episode", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--delay", type=float, required=True)
    args = parser.parse_args()

    def deny_network(event, _args):
        if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
            raise RuntimeError("no external requests permitted in the offline native diagnostic")

    sys.addaudithook(deny_network)
    with ExitStack() as locks:
        for name in RENDERER_LOCKS:
            lock = locks.enter_context((args.workspace / name).open("rb"))
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run(args, select_renderer(args.workspace))
