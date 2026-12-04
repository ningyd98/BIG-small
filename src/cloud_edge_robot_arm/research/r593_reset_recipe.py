"""Read-only geometry registration for the selected MuJoCo reset recipe."""

from __future__ import annotations

import hashlib
import json
import math
import xml.etree.ElementTree as ET
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np

from cloud_edge_robot_arm.contracts import Pose
from cloud_edge_robot_arm.experiments.reproducibility import stable_hash
from cloud_edge_robot_arm.experiments.runner import git_sha
from cloud_edge_robot_arm.real_robot.provenance import current_source_tree_hash
from cloud_edge_robot_arm.simulation.models import PhysicalScenarioConfig
from cloud_edge_robot_arm.simulation_runtime.models import RuntimeJobStatus
from cloud_edge_robot_arm.simulation_workbench.models import (
    R593_RESET_RECIPE,
    R593_RESET_RECIPE_PARAMETER,
    ExperimentDraft,
)
from cloud_edge_robot_arm.vision.pose_markers import PoseMarkerRegistration

if TYPE_CHECKING:
    from cloud_edge_robot_arm.simulation_runtime.models import (
        SimulationJobAttempt,
        SimulationJobRecord,
    )
    from cloud_edge_robot_arm.simulation_runtime.repository import SimulationJobRepository

ROOT = Path(__file__).resolve().parents[3]
CONFIG = "configs/research/r593_teacher_reset.json"
CONFIG_SHA = "bca0eb7c8b565f5c2040451f505c6b6f94879d3ffb5dbfe211f24f4cb169e5d1"
MARKER_GEOM = "pose_marker_outboard_v3_"
SOURCE_FILES = (
    CONFIG,
    "src/cloud_edge_robot_arm/research/r593_reset_recipe.py",
    "src/cloud_edge_robot_arm/simulation/models.py",
    "src/cloud_edge_robot_arm/simulation/mujoco/backend.py",
    "src/cloud_edge_robot_arm/simulation/mujoco/camera.py",
    "src/cloud_edge_robot_arm/simulation/mujoco/motion_controller.py",
    "src/cloud_edge_robot_arm/simulation/mujoco/skill_robot.py",
    "src/cloud_edge_robot_arm/simulation_runtime/worker.py",
    "src/cloud_edge_robot_arm/simulation_workbench/models.py",
    "src/cloud_edge_robot_arm/vision/capture.py",
    "src/cloud_edge_robot_arm/vision/pose_markers.py",
    "src/cloud_edge_robot_arm/vision/top_grasp.py",
)


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _read_source(path: Path) -> bytes:
    if not path.is_file() or any(parent.is_symlink() for parent in (path, *path.parents)):
        raise ValueError("r593 reset requires regular registered source files")
    return path.read_bytes()


def _xyz(node: ET.Element, attribute: str) -> np.ndarray:
    values = np.asarray([float(value) for value in node.attrib[attribute].split()])
    if values.shape != (3,) or not np.isfinite(values).all():
        raise ValueError("r593 reset requires complete rigid geometry")
    return values


@dataclass(frozen=True)
class R593ResetRecipe:
    """Registered inputs only. This record carries no execution authority."""

    model_path: Path
    model_xml: str
    config_sha256: str
    compiled_xml_sha256: str
    marker: PoseMarkerRegistration
    marker_center_in_object_m: tuple[float, ...]
    marker_geom_names: tuple[str, ...]
    cube_half_extent_m: tuple[float, ...]
    target_geom_center_m: tuple[float, ...]
    camera: dict[str, Any]
    object_xyz: tuple[float, ...]
    object_yaw_rad: float
    object_quaternion_wxyz: tuple[float, float, float, float]
    source_hashes: dict[str, str]

    def scenario(self, seed: int) -> PhysicalScenarioConfig:
        return replace(
            PhysicalScenarioConfig.scenario("S01_NORMAL_STATIC", seed=seed),
            object_pose=Pose(x=self.object_xyz[0], y=self.object_xyz[1], z=self.object_xyz[2]),
            object_quaternion_wxyz=self.object_quaternion_wxyz,
        )


def load_r593_reset_recipe() -> R593ResetRecipe:
    """Rebuild the bounded camera overlay and named rigid attachment from pinned bytes."""
    config = _read_source(ROOT / CONFIG)
    if sha256(config) != CONFIG_SHA:
        raise ValueError("r593 reset configuration bytes changed")
    settings = json.loads(config)
    model_path = ROOT / settings["model_path"]
    source_xml = _read_source(model_path)
    asset_sha = sha256(source_xml)
    if asset_sha != settings["original_xml_sha256"]:
        raise ValueError("r593 reset asset bytes changed")
    tree = ET.fromstring(source_xml)
    obj = tree.find("./worldbody/body[@name='object']")
    camera = tree.find("./worldbody/camera[@name='rgbd']")
    region = tree.find("./worldbody/body[@name='target_region']")
    if obj is None or camera is None or region is None:
        raise ValueError("r593 reset asset geometry is absent")
    cube = obj.find("./geom[@name='object_geom']")
    destination = region.find("./geom[@name='target_region_geom']")
    if cube is None or destination is None:
        raise ValueError("r593 reset target or region geometry is absent")

    cell_names = tuple(f"{MARKER_GEOM}r{row}c{col}" for row in range(6) for col in range(6))
    quiet_name = MARKER_GEOM + "quiet"
    optical = {
        node.attrib["name"]: node
        for node in obj.findall("./geom")
        if node.get("name", "").startswith(MARKER_GEOM)
    }
    if set(optical) != {*cell_names, quiet_name} or any(
        (geom.get("contype"), geom.get("conaffinity"), geom.get("mass")) != ("0", "0", "0")
        for geom in optical.values()
    ):
        raise ValueError("r593 reset marker attachment is incomplete or collidable")
    cells = [optical[name] for name in cell_names]
    centers = np.stack([_xyz(cell, "pos") for cell in cells]).reshape(6, 6, 3)
    half_sizes = np.stack([_xyz(cell, "size") for cell in cells])
    center = centers.mean(axis=(0, 1))
    quiet = optical[quiet_name]
    width = 12 * half_sizes[0, 0]
    pitch = width / 6
    marker_top = center[2] + half_sizes[0, 2]
    if (
        not np.allclose(np.diff(centers, axis=1), [pitch, 0, 0], atol=1e-12, rtol=0)
        or not np.allclose(np.diff(centers, axis=0), [0, -pitch, 0], atol=1e-12, rtol=0)
        or not np.allclose(half_sizes[:, :2], pitch / 2, atol=1e-12, rtol=0)
        or not np.allclose(half_sizes[:, 2], half_sizes[0, 2], atol=1e-12, rtol=0)
        or not np.allclose(center[:2], _xyz(quiet, "pos")[:2], atol=1e-12, rtol=0)
        or not math.isclose(width, settings["marker"]["marker_size_m"], abs_tol=1e-12)
    ):
        raise ValueError("r593 reset ordered marker axes or scale changed")

    optics = settings["camera"]
    camera.set("pos", " ".join(map(str, optics["position"])))
    camera.set("quat", " ".join(map(str, optics["quaternion_wxyz"])))
    camera.set("fovy", str(optics["fovy_deg"]))
    obj.set("pos", " ".join(map(str, settings["object_xyz"])))
    half_yaw = settings["object_yaw_rad"] / 2
    quaternion = (math.cos(half_yaw), 0.0, 0.0, math.sin(half_yaw))
    obj.set("quat", f"{quaternion[0]} 0 0 {quaternion[3]}")
    model_xml = ET.tostring(tree, encoding="unicode")
    compiled_sha = sha256(model_xml.encode())
    if compiled_sha != settings["compiled_xml_sha256"]:
        raise ValueError("r593 reset compiled model recipe changed")

    # MJCF defaults this registered region geom's local position to the body origin.
    region_center = _xyz(region, "pos")
    if "pos" in destination.attrib:
        region_center += _xyz(destination, "pos")

    return R593ResetRecipe(
        model_path=model_path,
        model_xml=model_xml,
        config_sha256=CONFIG_SHA,
        compiled_xml_sha256=compiled_sha,
        marker=PoseMarkerRegistration(marked_asset_sha256=asset_sha, **settings["marker"]),
        marker_center_in_object_m=(float(center[0]), float(center[1]), float(marker_top)),
        marker_geom_names=(*cell_names, quiet_name),
        cube_half_extent_m=tuple(map(float, _xyz(cube, "size"))),
        target_geom_center_m=tuple(map(float, region_center)),
        camera=optics,
        object_xyz=tuple(settings["object_xyz"]),
        object_yaw_rad=settings["object_yaw_rad"],
        object_quaternion_wxyz=quaternion,
        source_hashes={name: sha256(_read_source(ROOT / name)) for name in SOURCE_FILES}
        | {settings["model_path"]: asset_sha},
    )


def check_r593_reset_job(
    repository: SimulationJobRepository,
    job: SimulationJobRecord,
    draft: ExperimentDraft,
    *,
    worker_id: str,
) -> SimulationJobAttempt:
    """Check registration and the single live lease before starting or publishing capture."""
    normalized = draft.model_dump(mode="json")
    if (
        draft.parameter_overrides.get(R593_RESET_RECIPE_PARAMETER) != R593_RESET_RECIPE
        or normalized != job.draft
        or normalized != job.manifest.get("normalized_config")
    ):
        raise ValueError("r593 reset missing or conflicting draft and manifest declaration")
    registration = {
        "normalized_config": normalized,
        "source_commit": job.source_commit,
        "source_tree_hash": job.source_tree_hash,
    }
    registration_hash = stable_hash(registration)
    if (
        job.manifest.get("schema_version") != "phase11.simulation.v1"
        or job.manifest.get("run_count") != 1
        or any(job.manifest.get(key) != value for key, value in registration.items())
        or job.manifest.get("reproducibility_hash") != registration_hash
        or job.reproducibility_hash != registration_hash
        or job.manifest_id != "manifest-" + registration_hash[:12]
        or job.manifest.get("manifest_id") != job.manifest_id
        or job.source_commit != git_sha()
        or job.source_tree_hash != current_source_tree_hash()
        or (job.backend, job.scenario_id, job.control_mode, job.seed)
        != ("MUJOCO", "S01_NORMAL_STATIC", "PCSC", draft.seeds[0])
        or job.timeout_seconds != 120
        or job.max_attempts != 1
        or job.batch_id
    ):
        raise ValueError("r593 reset job differs from the registered source or assignment")

    active = repository.get_job(job.job_id)
    leases = repository.list_leases(job.run_id)
    attempts = repository.list_attempts(job.run_id)
    if (
        active.status != RuntimeJobStatus.RUNNING
        or active.attempt != 1
        or active.cancel_requested
        or not job.lease_id
        or (active.job_id, active.run_id, active.worker_id, active.lease_id)
        != (job.job_id, job.run_id, worker_id, job.lease_id)
        or active.draft != job.draft
        or active.manifest != job.manifest
        or len(leases) != 1
        or len(attempts) != 1
        or (leases[0].job_id, leases[0].worker_id, leases[0].lease_id)
        != (job.job_id, worker_id, job.lease_id)
        or leases[0].released_at is not None
        or leases[0].expires_at <= datetime.now(UTC)
        or (attempts[0].job_id, attempts[0].run_id, attempts[0].attempt, attempts[0].worker_id)
        != (job.job_id, job.run_id, 1, worker_id)
        or attempts[0].ended_at is not None
    ):
        raise ValueError("r593 reset requires the first live Workbench owner and lease")
    return attempts[0]
