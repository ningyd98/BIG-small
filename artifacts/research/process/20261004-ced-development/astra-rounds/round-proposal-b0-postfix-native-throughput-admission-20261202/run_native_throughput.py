"""Measure one preregistered, credential-free native WAIT fixture through the original worker."""

import argparse
import json
import os
import sys
import time
from dataclasses import asdict
from pathlib import Path
from unittest.mock import patch

import yaml
from run_nominal_role import CACHE, HERE, OLD, digest, read, transport, write
from run_nominal_role import OUTPUT as NOMINAL
from scripts.run_rgbd_pilot import PerturbedCapture

from cloud_edge_robot_arm.datasets.rgbd.models import SceneSpec, content_digest
from cloud_edge_robot_arm.datasets.rgbd.scene_sampler import sample_scene
from cloud_edge_robot_arm.research import pilot_worker
from cloud_edge_robot_arm.research.freeze_evidence import verify_role_probe_evidence
from cloud_edge_robot_arm.research.network import NetworkSchedule
from cloud_edge_robot_arm.research.pilot import validate_pilot_pools
from cloud_edge_robot_arm.simulation.mujoco.episode_evaluator import (
    CompletionCriteria,
    evaluate_episode,
    sample_physical_observation,
)
from cloud_edge_robot_arm.vision.evaluation import combine_outcome
from cloud_edge_robot_arm.vision.execution import _VisualEpisode
from cloud_edge_robot_arm.vision.model_resolver import ModelConfigSnapshot, resolve_visual_planner
from cloud_edge_robot_arm.vision.planner import RGBDPlannerAdapter
from cloud_edge_robot_arm.vision.request_control import bounded_model_call
from cloud_edge_robot_arm.vision.role_models import (
    RoleModelBundle,
    RoleProviderSnapshot,
    cloud_request_settings,
)
from cloud_edge_robot_arm.vision.runtime_binding import RoleRuntimeBinding

PREVIOUS = HERE.parent / "round-proposal-b0-single-native-admission-20261202"
sys.path.insert(0, str(PREVIOUS))
import compare_static_placements as placements  # noqa: E402

ROOT = CACHE / "b0-postfix-native-wait-01"
BATCH_STEPS = 32
MAX_WAIT_STEPS = 240


def check_pins():
    plan = read(HERE / "plan.json")
    for name, expected in plan["inputs_sha256"].items():
        assert digest(Path(name)) == expected, name
    return plan


def registered_sources():
    settings = yaml.safe_load(placements.SELECTION_CONFIG.read_text())
    pools = read(placements.POOLS)
    validate_pilot_pools(pools)
    groups, hashes = placements.catalog(settings, pools)
    previous = read(PREVIOUS / "static-candidate.public.json")
    assert hashes == previous["source_catalog_files_sha256"]
    refs = list(placements.native_reference_rows())
    existing = set()
    for source, rows in groups.items():
        refs.extend((source, identity, fields) for identity, fields in rows.items())
        existing.update(rows)
    assert len(refs) == previous["total_geometry_comparisons"] == 4824
    old_native = read(PREVIOUS / "native-run.public.json")
    old_geometry = old_native["reset"]["observed"]
    assert old_native["seed"] == 984562 and old_native["reset"]["passed"]
    refs.append(("prior_consumed_native_slot", old_native["group_id"], old_geometry))
    existing.add(old_native["group_id"])
    current = read(NOMINAL / "probe/attempt-00/observation.json")
    old = read(OLD.parent / "attempt-00/observation.json")
    assert current["physics_state_hash"] == old["physics_state_hash"]
    return settings, pools, refs, existing


def register():
    plan = check_pins()
    settings, pools, refs, existing = registered_sources()
    config = placements.pool_config(settings, existing)
    limit = 2 * read(placements.POLICY)["radius_per_side_m"]
    reasons = []
    for seed in range(984563, 994563):
        candidate = sample_scene(config, seed)
        if candidate.group_id in existing:
            reasons.append({"seed": seed, "reason": "EXISTING_GROUP"})
            continue
        xml, coords = placements.compiled_geometry(candidate)
        nearest = min(
            (placements.separation(coords, row) for row in refs), key=lambda row: row["axis_gap_m"]
        )
        if nearest["axis_gap_m"] > limit:
            break
        reasons.append({"seed": seed, "nearest": nearest})
    else:
        raise RuntimeError("no new source-separated scene in the fixed candidate sequence")
    registration = {
        "scope": "NO_MODEL_NATIVE_WAIT_THROUGHPUT",
        "scene": candidate.model_dump(mode="json"),
        "scene_hash": candidate.scene_hash,
        "scene_xml_sha256": xml,
        "geometry": coords,
        "nearest_reference": nearest,
        "rejected_candidates": reasons,
        "references_compared": len(refs),
        "geometry_radius_limit_m": limit,
        "pool_digest": content_digest(pools),
        "bundle_hash": plan["derived_bundle_hash"],
        "batch_steps": BATCH_STEPS,
        "measurement_max_wait_steps": MAX_WAIT_STEPS,
        "maximum_batch_wall_s": BATCH_STEPS / 240,
        "worker_timeout_s": 120,
        "outer_timeout_s": 60,
        "cloud_requests_allowed": 0,
        "formal_credited": 0,
    }
    os.umask(0o077)
    ROOT.mkdir(mode=0o700)
    write(ROOT / "registration.json", registration)
    print(
        json.dumps(
            {
                "registration": registration["scene_hash"],
                "seed": seed,
                "nearest_reference": nearest,
                "references": len(refs),
            }
        )
    )


def bind_offline_role(plan):
    result = verify_role_probe_evidence(NOMINAL / "probe")
    assert result["available"] and result["scope"] == "NOMINAL_PROBE_ONLY"
    report = result["report"]
    old = report["bundle"]
    cloud = RoleProviderSnapshot(**old["cloud_snapshot"])
    bundle = RoleModelBundle(
        cloud, old["edge_provider_id"], old["edge_provider_hash"], old["device_pipeline_hash"]
    )
    binding = RoleRuntimeBinding(
        bundle,
        RoleProviderSnapshot(**report["edge_snapshot"]),
        report["device_source_hashes"],
        report["edge_policy"],
    )
    settings = report["request_settings"]
    snapshot = ModelConfigSnapshot(
        provider=settings["provider"],
        model=settings["model"],
        endpoint=transport.BASE_URL,
        weight_digest=settings["weight_digest"],
        quantization=settings["quantization"],
        image_size=tuple(settings["image_size"]),
        generation_parameters=settings["generation_parameters"],
        timeout_s=settings["timeout_s"],
        coordinate_system=settings["coordinate_system"],
        grasp_profile=settings["grasp_profile"],
    )
    # The production binding hashes the original paid profile flag. The diagnostic
    # constructs no credential and forbids every planner call and socket.
    planner = resolve_visual_planner(snapshot, chat_path=settings["chat_path"], allow_paid=True)
    planner.role_config_version = settings["config_version"]
    planner.role_snapshot = cloud
    assert planner._api_key == "" and cloud_request_settings(planner) == settings
    binding.validate(planner)
    assert binding.bundle.digest() == plan["derived_bundle_hash"]
    return planner, binding


def assignment(scene, registration):
    name = f"native-wait-throughput-{scene.seed}"
    schedule = NetworkSchedule(schedule_id=name, rtt_ms=0, loss_rate=0.0, seed=scene.seed)
    return {
        "assignment_id": name + "::B0@5",
        "stage": "development",
        "stratum_id": "STATIC_RTT0",
        "group_id": scene.group_id,
        "scene_hash": scene.scene_hash,
        "physics_seed": scene.seed,
        "base_assignment": {
            "assignment_id": name,
            "stratum_id": "STATIC_RTT0",
            "scene": scene.model_dump(mode="json"),
            "scene_hash": scene.scene_hash,
            "perturbation": {
                "movement_speed_m_s": 0.0,
                "noise_m": 0.0,
                "invalid_fraction": 0.0,
                "occlusion_fraction": 0.0,
            },
            "ood_definition": None,
        },
        "network_schedule": schedule.model_dump(mode="json"),
        "period_s": 5.0,
        "role_bundle_hash": registration["bundle_hash"],
        "pools_hash": registration["pool_digest"],
    }


def episode_boundary(backend, registration, refs):
    state = backend.current_physics_observation()
    values = placements.fields(
        state.object_geom_position_m,
        state.region_center_m,
        state.region_half_extent_m,
        state.object_half_extent_m,
    )
    nearest = min(
        (placements.separation(values, row) for row in refs), key=lambda row: row["axis_gap_m"]
    )
    limit = registration["geometry_radius_limit_m"]
    assert state.physics_step == 120 and not backend.command_records
    assert backend.model_parameter_evidence["spec_xml_sha256"] == registration["scene_xml_sha256"]
    assert all(
        abs(observed - registration["geometry"][name])
        <= (limit / 2 if name in ("target_x", "target_y") else 0)
        for name, observed in values.items()
    )
    assert nearest["axis_gap_m"] > limit
    return {
        "physics_step": 120,
        "sim_time_s": state.sim_time_s,
        "nearest": nearest,
        "observed_geometry": values,
        "commands": 0,
    }


class DiagnosticLimit(RuntimeError):
    """Keep the no-model fixture inside its own physics budget."""


def diagnose_episode(planner, robot, capture, policy, registration, refs):
    backend = robot._backend
    runtime = policy.worker_runtime
    assert runtime is not None and not runtime._local_mode
    assert runtime.source.task_timeout_s == 120 and len(runtime.source.source_hashes) == 53
    reset = episode_boundary(backend, registration, refs)
    limits = CompletionCriteria("object", "target_region")
    samples = [sample_physical_observation(backend.current_physics_observation(), limits)]
    step_timestamps = []
    run = _VisualEpisode(planner, robot, capture, policy)
    supervisor = run.supervision
    assert supervisor is not None and run.wait_clock is not None

    def collect(snapshot):
        samples.append(sample_physical_observation(snapshot, limits))
        run.monitor_physics_state()
        step_timestamps.append(time.monotonic_ns())

    batches, delivery = [], None
    reason = "DIAGNOSTIC_WAIT_THROUGHPUT_PASSED_NO_MODEL"
    with supervisor, backend.observe_physics_steps(collect):
        observation = run.recapture()
        assert observation.episode_id == backend._episode_id
        claim = runtime.reserve_plan(robot.get_state())
        run._worker_plan_wait_claim = claim
        try:
            for _ in range(3):
                start_step = backend.total_physics_steps
                start_count = len(step_timestamps)
                began = time.monotonic_ns()
                run._advance_wait_steps(BATCH_STEPS)
                elapsed = (time.monotonic_ns() - began) / 1e9
                batch = {
                    "actual_steps": backend.total_physics_steps - start_step,
                    "wall_s": elapsed,
                    "observer_check_count": len(step_timestamps) - start_count,
                    "step_finish_offsets_ns": [
                        value - began for value in step_timestamps[start_count:]
                    ],
                    "within_budget": elapsed <= registration["maximum_batch_wall_s"],
                }
                assert batch["actual_steps"] == batch["observer_check_count"] == BATCH_STEPS
                batches.append(batch)
                if not batch["within_budget"]:
                    reason = "DIAGNOSTIC_WAIT_BATCH_EXCEEDED_REALTIME"
                    break
            if len(batches) == 3 and all(batch["within_budget"] for batch in batches):
                clock = run.wait_clock
                started_steps = backend.total_physics_steps
                original_advance = clock._advance
                ready_at = []

                def safe_advance(requested):
                    if backend.total_physics_steps + requested - 120 > MAX_WAIT_STEPS:
                        raise DiagnosticLimit("diagnostic total WAIT count reached")
                    return original_advance(requested)

                def ready():
                    time.sleep(0.25)
                    ready_at.append(time.monotonic_ns())
                    return "READY_WITHOUT_PROVIDER"

                clock.begin_wait()
                try:
                    with patch.object(clock, "_advance", safe_advance):
                        status = bounded_model_call(
                            ready,
                            timeout_s=0.6,
                            cancelled=policy.cancelled,
                            resource_key="diagnostic-without-provider",
                            on_wait=clock.advance_wait,
                        )
                    assert status == "READY_WITHOUT_PROVIDER" and len(ready_at) == 1
                    delivery = {
                        "ready_to_return_s": (time.monotonic_ns() - ready_at[0]) / 1e9,
                        "steps": backend.total_physics_steps - started_steps,
                        "accounted_wait_sim_s": clock.sim_elapsed_s(),
                    }
                except (DiagnosticLimit, TimeoutError) as error:
                    reason = type(error).__name__
        finally:
            run._worker_plan_wait_claim = None
    assert not backend.command_records and not backend.fault_records and run.actions == 0
    physical = evaluate_episode(backend, limits, evidence=samples, evaluation_start_step=120)
    write(
        ROOT / "native-timing.json",
        {
            "setup": reset,
            "native_wait_batches": batches,
            "in_process_result": delivery,
            "scope": "NO_MODEL_NATIVE_WAIT_THROUGHPUT",
            "stop_reason": reason,
            "real_matched_frame_captured_at": observation.captured_at.isoformat(),
            "physical_steps_after_settle": samples[-1].physics_step - 120,
            "physical": asdict(physical),
            "cloud_requests": 0,
            "commands": 0,
            "formal_credited": 0,
        },
    )
    return combine_outcome(
        physical,
        online_complete=False,
        records=tuple(run.records),
        terminal_reason=reason,
        model_calls=0,
        executed_actions=0,
        observation_count=run.count,
        episode_id=backend._episode_id,
    )


def forbid_network(event, _args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
        raise PermissionError("no network on the throughput fixture")


def forbid_planner(*_args, **_kwargs):
    raise RuntimeError("the throughput fixture may not invoke a planner")


def run():
    plan = check_pins()
    registration = read(ROOT / "registration.json")
    scene = SceneSpec.model_validate(registration["scene"])
    assert scene.scene_hash == registration["scene_hash"]
    xml, expected = placements.compiled_geometry(scene)
    assert xml == registration["scene_xml_sha256"] and expected == registration["geometry"]
    _, _, refs, existing = registered_sources()
    assert scene.group_id not in existing and len(refs) == registration["references_compared"]
    assert os.environ.get("MUJOCO_GL") == "egl" and os.environ.get("LIBGL_ALWAYS_SOFTWARE") == "1"
    sys.addaudithook(forbid_network)
    planner, binding = bind_offline_role(plan)
    write(ROOT / "native-started.json", {"registration_sha256": digest(ROOT / "registration.json")})
    case = ROOT / "case"
    case.mkdir()

    def loop(planner, robot, capture, policy):
        return diagnose_episode(planner, robot, capture, policy, registration, refs)

    with (
        patch.object(RGBDPlannerAdapter, "plan", forbid_planner),
        patch.object(RGBDPlannerAdapter, "supervise", forbid_planner),
        patch.object(RGBDPlannerAdapter, "_post", forbid_planner),
        patch.object(RGBDPlannerAdapter, "_get", forbid_planner),
        patch.object(pilot_worker, "run_visual_episode", loop),
    ):
        result = pilot_worker.run_pilot_visual_worker(
            planner=planner,
            binding=binding,
            assignment=assignment(scene, registration),
            directory=case,
            runtime_directory=ROOT / "worker-runtime",
            timeout_s=120,
            capture_factory=PerturbedCapture,
        )
    write(ROOT / "worker-source.json", dict(result.worker_source))
    print(
        json.dumps({"reason": result.outcome.terminal_reason, "commands": 0, "cloud_requests": 0})
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("register", "run"))
    args = parser.parse_args()
    if args.stage == "register":
        register()
    else:
        run()
