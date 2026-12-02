"""Run the sole preregistered B0 development allocation and retain its local evidence."""

import argparse
import json
import os
import resource
import shutil
import sys
import threading
import time
from datetime import UTC, datetime
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from unittest.mock import patch

import yaml
from compare_static_placements import (
    CACHE,
    POOLS,
    SELECTION_CONFIG,
    catalog,
    compiled_geometry,
    fields,
    native_reference_rows,
    separation,
)
from read_development_placements import file_hash, read
from scripts import run_rgbd_pilot

from cloud_edge_robot_arm.datasets.rgbd.models import SceneSpec, content_digest
from cloud_edge_robot_arm.research.network import NetworkSchedule
from cloud_edge_robot_arm.research.pilot import PilotReport, validate_pilot_pools
from cloud_edge_robot_arm.research.protocol import NETWORKS

HERE = Path(__file__).resolve().parent
SOURCE = CACHE / "b0-g1-original-source-recovery-01"
OUTPUT = SOURCE / "single-native-01"
SEED = 984562
GROUP = "g-859301d94e563f4a39392e7cdf4f9832"
SCENE = "e4d750fc3ab640df74d87926974593bcd8b3ad0db5e6ab1e1999a8068317f47d"
XML = "4a8558ae5b6efae6a14c7edcc421741495359bb442d8ce8056c08471998ae285"
GENERATION = {"reasoning_effort": "low", "max_completion_tokens": 4096}
LIMIT = 0.002
CAPTURE_BUDGET = 2 * 1024**3


def load_local_module(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def write(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


def verified_inputs(offline):
    plan = read(HERE / "plan.json")
    for path, digest in plan["inputs_sha256"].items():
        if file_hash(Path(path)) != digest:
            raise ValueError(f"frozen B0 input changed: {path}")
    published = read(HERE / "static-candidate.public.json")
    saved = read(SOURCE / "static-candidate-01/summary.json")
    assert all(saved[key] == published[key] for key in ("seed", "group_id", "scene_hash"))
    scene = SceneSpec.model_validate(read(SOURCE / "static-candidate-01/candidate-scene.json"))
    assert (scene.seed, scene.group_id, scene.scene_hash) == (SEED, GROUP, SCENE)
    xml_digest, expected = compiled_geometry(scene)
    assert xml_digest == XML and expected == saved["static_geometry"]
    settings = yaml.safe_load(SELECTION_CONFIG.read_text())
    pools = read(POOLS)
    validate_pilot_pools(pools)
    pools_digest = content_digest(pools)
    assert pools_digest == "180653d504596bde8062345452e946e3b655534cc6c0a81aca5f49165da88b8a"
    inventory, sources = catalog(settings, pools)
    assert sources == saved["source_catalog_files_sha256"]
    references = list(native_reference_rows())
    for source, groups in inventory.items():
        assert GROUP not in groups
        references.extend((source, group, position) for group, position in groups.items())
    comparisons = [separation(expected, row) for row in references]
    assert comparisons == read(SOURCE / "static-candidate-01/reference-comparisons.json")
    assert min(row["axis_gap_m"] for row in comparisons) > LIMIT
    assert settings["timeout_s"] == 120.0 and NETWORKS[0] == (0, 0.0)
    negative_controls = {
        "serial": (2, 2, 2),
        "concurrency": (1, 1, 1),
        "timeout": (2, 2, 1),
        "redirect": (1, 1, 1),
        "repeat": (1, 1, 1),
        "loss": (1, 0, 0),
        "invalid": (1, 0, 0),
    }
    for name, counts in negative_controls.items():
        path = offline / f"{name}.json"
        result = read(path)
        assert (offline / f"{name}.exit").read_text().strip() == "0"
        assert result["offline_mode"] == name and result["actual_cloud_posts"] == 0
        assert result["max_in_flight"] == 1
        assert (
            tuple(
                result[key]
                for key in ("reserved_requests", "http_request_entries", "fake_post_count")
            )
            == counts
        )
        assert result["guard_sha256"] == file_hash(HERE / "sol-request-budget-candidate.py")
    return settings, scene, expected, references, pools_digest


def make_assignment(scene, pools_digest, bundle_hash):
    base_id = f"dev-b0-native-{SEED}"
    network = NetworkSchedule(
        schedule_id=base_id, rtt_ms=0, loss_rate=0.0, seed=scene.seed
    ).model_dump(mode="json")
    return {
        "assignment_id": base_id + "::B0@5",
        "stage": "development",
        "stratum_id": "STATIC_RTT0",
        "group_id": GROUP,
        "scene_hash": SCENE,
        "physics_seed": SEED,
        "base_assignment": {
            "assignment_id": base_id,
            "stratum_id": "STATIC_RTT0",
            "scene": scene.model_dump(mode="json"),
            "scene_hash": SCENE,
            "perturbation": {
                "movement_speed_m_s": 0.0,
                "noise_m": 0.0,
                "invalid_fraction": 0.0,
                "occlusion_fraction": 0.0,
            },
            "ood_definition": None,
        },
        "network_schedule": network,
        "period_s": 5.0,
        "role_bundle_hash": bundle_hash,
        "pools_hash": pools_digest,
    }


def verify_session_budget():
    f20 = CACHE / "f20-runtime-mode-development-01/green-phase12-full/exit"
    assert f20.read_text().strip() == "0"
    assert os.environ.get("MUJOCO_GL") == "egl"
    assert os.environ.get("LIBGL_ALWAYS_SOFTWARE") == "1"
    assert os.environ.get("LP_NUM_THREADS") == "2"
    available = shutil.disk_usage(OUTPUT.parent).free
    memory_kib = int(
        next(
            row.split()[1]
            for row in Path("/proc/meminfo").read_text().splitlines()
            if row.startswith("MemAvailable:")
        )
    )
    assert available >= CAPTURE_BUDGET and memory_kib * 1024 >= CAPTURE_BUDGET
    assert len(os.sched_getaffinity(0)) >= 2
    return {
        "renderer_request": "EGL_SOFTWARE",
        "cpu_count": len(os.sched_getaffinity(0)),
        "available_host_memory_kib": memory_kib,
        "available_disk_bytes": available,
        "required_disk_bytes": CAPTURE_BUDGET,
        "f20_exit_sha256": file_hash(f20),
        "worker_timeout_s": 120,
        "external_timeout_s": 300,
        "maximum_post_entries": 2,
        "maximum_in_flight": 1,
    }


def checkpoint_geometry(backend, observation, expected, references, asset):
    state = backend.current_physics_observation()
    evidence = backend.model_parameter_evidence
    commands = len(backend.command_records)
    observed = fields(
        state.object_geom_position_m,
        state.region_center_m,
        state.region_half_extent_m,
        state.object_half_extent_m,
    )
    nearest = min(
        (separation(observed, row) for row in references), key=lambda row: row["axis_gap_m"]
    )
    xy_axes = ("target_x", "target_y")
    expected_pose = all(abs(observed[axis] - expected[axis]) <= LIMIT / 2 for axis in xy_axes)
    static_geometry = all(
        observed[key] == value for key, value in expected.items() if key not in xy_axes
    )
    asset_match = (
        backend._config is not None
        and file_hash(Path(backend._config.model_path)) == asset
        and evidence["spec_xml_sha256"] == XML
        and evidence["compiler"] == "MjModel.from_xml_string"
    )
    same_frame = (
        state.episode_id == observation.episode_id
        and observation.scene_id == GROUP
        and state.physics_step == backend.total_physics_steps == 120
        and state.sim_time_s == observation.sim_time_s
    )
    return {
        "passed": bool(
            same_frame
            and expected_pose
            and static_geometry
            and asset_match
            and commands == 0
            and nearest["axis_gap_m"] > LIMIT
        ),
        "same_episode_and_step": same_frame,
        "expected_pose": expected_pose,
        "static_geometry": static_geometry,
        "asset_match": asset_match,
        "command_count": commands,
        "physics_step": state.physics_step,
        "sim_time_s": state.sim_time_s,
        "episode_id": state.episode_id,
        "frame_id": observation.frame_id,
        "frame_sha256": observation.checksum_sha256,
        "expected": expected,
        "observed": observed,
        "nearest_reference": nearest,
        "comparisons": len(references),
        "xml_sha256": evidence["spec_xml_sha256"],
    }


def resolve_active_role(settings):
    admission = load_local_module(
        "b0_role_admission",
        HERE.parent / "round-proposal-b0-admission-report-scope-20261201/check_admission.py",
    )
    from cloud_edge_robot_arm.model_control.secret_store import create_secret_store
    from cloud_edge_robot_arm.model_control.service import ModelControlService
    from cloud_edge_robot_arm.model_control.sqlite_repository import SQLiteModelProfileRepository
    from cloud_edge_robot_arm.vision.role_models import (
        RoleModelBundle,
        RoleProviderSnapshot,
        resolve_cloud_role,
    )
    from cloud_edge_robot_arm.vision.runtime_binding import RoleRuntimeBinding

    probe = admission.check_probe()
    settings["role_probe"] = str(admission.PROBE)
    database = Path("data/model_control.db").resolve(strict=True)
    repository = SQLiteModelProfileRepository(database)
    service = ModelControlService(repository=repository, secret_store=create_secret_store(database))
    profile_id = repository.get_active_profile_id()
    profile = service.get_profile(profile_id)
    assert profile.model_name == "gpt-6.2-sol" and profile.enabled and profile.secret_present
    assert profile.config_version == probe["request_settings"]["config_version"] == 3
    cloud_config = admission.read_role_config(Path(settings["role_config"]))["cloud"]
    frozen = probe["bundle"]
    planner, cloud = resolve_cloud_role(
        service,
        profile_id,
        source_hashes=frozen["cloud_snapshot"]["source_hashes"],
        allow_paid=True,
        image_size=tuple(cloud_config["image_size"]),
        coordinate_system=cloud_config["coordinate_system"],
        grasp_profile=cloud_config["grasp_profile"],
        available_model_ids=cloud_config["available_model_ids"],
        expected_model_family=cloud_config["model_family"],
    )
    assert cloud.evidence() == frozen["cloud_snapshot"]
    bundle = RoleModelBundle(
        cloud,
        frozen["edge_provider_id"],
        frozen["edge_provider_hash"],
        frozen["device_pipeline_hash"],
    )
    binding = RoleRuntimeBinding(
        bundle,
        RoleProviderSnapshot(**probe["edge_snapshot"]),
        probe["device_source_hashes"],
        probe["edge_policy"],
    )
    binding.validate(planner)
    assert bundle.digest() == admission.BUNDLE_HASH
    assert planner.model_snapshot.generation_parameters == GENERATION
    return planner, binding


def run(preflight_only, offline):
    settings, scene, expected, references, pools_digest = verified_inputs(offline)
    resources = verify_session_budget()
    if preflight_only:
        print(json.dumps({"result": "STATIC_PREFLIGHT_PASSED", "group_id": GROUP, **resources}))
        return

    os.umask(0o077)
    OUTPUT.mkdir(mode=0o700)
    write(
        OUTPUT / "started.json",
        {"utc": datetime.now(UTC).isoformat(), "pid": os.getpid(), **resources},
    )
    code = load_local_module("b0_sol_budget", HERE / "sol-request-budget-candidate.py")
    geometry_ready = threading.Event()

    class VerifiedResetCapture(run_rgbd_pilot.PerturbedCapture):
        def transform_observation(self, observation):
            if not geometry_ready.is_set():
                check = checkpoint_geometry(
                    self._backend, observation, expected, references, scene.asset_family_hash
                )
                write(OUTPUT / "native-reset-recheck.json", check)
                if not check["passed"]:
                    raise RuntimeError("B0_NATIVE_RESET_RECHECK_FAILED")
                geometry_ready.set()
            return super().transform_observation(observation)

    class GeometryBoundBudget(code.SolRequestBudget):
        def _reserve(self, planner, path, body):
            if not geometry_ready.is_set():
                self._reject("NATIVE_RESET_NOT_VERIFIED")
            return super()._reserve(planner, path, body)

    def checkpoint_transport(row):
        row["utc"] = datetime.now(UTC).isoformat()
        with (OUTPUT / "transport-checkpoints.jsonl").open("a") as stream:
            stream.write(json.dumps(row, sort_keys=True) + "\n")

    planner, binding = resolve_active_role(settings)
    assignment = make_assignment(scene, pools_digest, binding.bundle.digest())
    write(OUTPUT / "assignment.json", assignment)
    write(
        OUTPUT / "launch-sources.json",
        {
            str(path.name): file_hash(path)
            for path in (
                Path(__file__),
                HERE / "sol-request-budget-candidate.py",
                HERE / "plan.json",
            )
        },
    )
    case_dir = OUTPUT / "cases" / assignment["assignment_id"]
    case_dir.mkdir(parents=True)
    budget = GeometryBoundBudget(GENERATION, record_event=checkpoint_transport)
    executor = run_rgbd_pilot._RoleBoundPilotExecutor(settings, planner, binding, OUTPUT)
    started = time.monotonic()
    try:
        with (
            budget.installed(),
            patch.object(run_rgbd_pilot, "PerturbedCapture", VerifiedResetCapture),
        ):
            row = executor(assignment, case_dir)
            pending = run_rgbd_pilot.publish_final_costs(PilotReport(1, [row]), executor.ledgers)
    finally:
        usage = resource.getrusage(resource.RUSAGE_SELF)
        write(
            OUTPUT / "transport-summary.json",
            {
                **budget.report(),
                "host_elapsed_s": time.monotonic() - started,
                "peak_rss_kib": usage.ru_maxrss,
                "user_cpu_s": usage.ru_utime,
                "system_cpu_s": usage.ru_stime,
            },
        )
    write(
        OUTPUT / "development-result.json",
        {
            "scope": "SINGLE_MUJOCO_DEVELOPMENT_CASE",
            "final_cost_ledger_inflight": pending,
            "row": row,
            "formal_rows_executed": 0,
            "formal_accepted": False,
            "selected_period_s": None,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--offline", required=True, type=Path)
    arguments = parser.parse_args()
    run(arguments.preflight, arguments.offline)
