"""Capture paired simulator images and retain auditable metric depth."""

from __future__ import annotations

import base64
import json
import math
import struct
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

from cloud_edge_robot_arm.simulation.backend import SimulatorBackend
from cloud_edge_robot_arm.simulation.config import SimulatorConfig
from cloud_edge_robot_arm.simulation.models import PhysicalScenarioConfig
from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend
from cloud_edge_robot_arm.vision.observations import RGBDObservation, observation_from_sensor_frame

if TYPE_CHECKING:
    from cloud_edge_robot_arm.datasets.rgbd.models import SceneSpec
    from cloud_edge_robot_arm.research.r593_reset_recipe import R593ResetRecipe
    from cloud_edge_robot_arm.simulation.mujoco.backend import BackendOperationBoundary


@dataclass(frozen=True)
class CapturedFrame:
    observation: RGBDObservation
    # Flattened row-major MuJoCo geom IDs; -1 is background. Names map IDs to MJCF geoms.
    instance_ids: tuple[int, ...]
    instance_labels: dict[int, str]
    physics_state_hash: str
    pass_state_hashes: tuple[str, ...]


class MuJoCoCaptureSession:
    """Capture fresh frames, owning a backend unless an episode owner supplies one.

    A borrowed backend must already have an active episode and RGB-D rendering
    enabled. Its configuration and lifecycle remain entirely with the owner.
    """

    def __init__(
        self, config: SimulatorConfig, *, backend: MuJoCoPhysicsBackend | None = None
    ) -> None:
        self._config = config.model_copy(update={"render_rgb": True, "render_depth": True})
        self._owns_backend = backend is None
        self._backend = MuJoCoPhysicsBackend() if backend is None else backend
        self._open = False
        self._dataset_scene: SceneSpec | None = None
        self._dataset_prepared = False
        self._dataset_settled = False

    def __enter__(self) -> MuJoCoCaptureSession:
        self._dataset_scene = None
        self._dataset_prepared = False
        self._dataset_settled = False
        if self._owns_backend:
            try:
                self._backend.initialize(self._config)
                self._backend.reset(
                    PhysicalScenarioConfig.scenario("S01_NORMAL_STATIC", seed=self._config.seed)
                )
            except BaseException:
                self._backend.shutdown()
                raise
        self._open = True
        return self

    def __exit__(self, *_exc: object) -> None:
        self._open = False
        if self._owns_backend:
            self._backend.shutdown()

    def capture(self) -> RGBDObservation:
        return self.capture_with_instances().observation

    def apply_scene(self, scene: SceneSpec) -> None:
        """Apply an offline scene without advancing physics or exposing truth online."""
        if not self._open:
            raise RuntimeError("MuJoCo capture session is closed")
        if not self._owns_backend:
            raise RuntimeError("cannot replace a borrowed backend's episode scene")
        from cloud_edge_robot_arm.datasets.rgbd.capture import apply_scene

        apply_scene(self, scene)

    def capture_with_instances(self) -> CapturedFrame:
        if not self._open:
            raise RuntimeError("MuJoCo capture session is closed")
        frame, ids, labels, pass_hashes = self._backend.capture_sensor_frame_with_instances()
        if len(set(pass_hashes)) != 1:
            raise RuntimeError("render passes observed different physics states")
        return CapturedFrame(
            observation=observation_from_sensor_frame(frame, source="mujoco_camera"),
            instance_ids=ids,
            instance_labels=labels,
            physics_state_hash=pass_hashes[0],
            pass_state_hashes=pass_hashes,
        )


def capture_simulated_observation(
    *,
    backend: Literal["MUJOCO", "ISAAC_SIM"] = "MUJOCO",
    scenario_id: str = "S01_NORMAL_STATIC",
    seed: int = 0,
) -> RGBDObservation:
    simulator: SimulatorBackend
    if backend == "MUJOCO":
        from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend

        simulator = MuJoCoPhysicsBackend()
        source = "mujoco_camera"
    elif backend == "ISAAC_SIM":
        from cloud_edge_robot_arm.simulation.isaac.backend import IsaacSimBackend

        simulator = IsaacSimBackend()
        source = "isaac_camera"
    else:
        raise ValueError("RGBD_CAMERA_REQUIRED: Mock cannot provide real RGB-D observations")
    try:
        simulator.initialize(SimulatorConfig(render_rgb=True, render_depth=True))
        simulator.reset(PhysicalScenarioConfig.scenario(scenario_id, seed=seed))
        return observation_from_sensor_frame(simulator.get_sensor_frame(), source=source)
    finally:
        simulator.shutdown()



def capture_r593_reset(
    recipe: R593ResetRecipe, *, seed: int
) -> tuple[CapturedFrame, dict[str, Any]]:
    """Capture the registered pose at reset step zero using the normal MuJoCo backend."""
    import numpy as np

    from cloud_edge_robot_arm.simulation.mujoco.motion_controller import MuJoCoMotionController
    from cloud_edge_robot_arm.vision.pose_markers import detect_pose_marker
    from cloud_edge_robot_arm.vision.top_grasp import (
        CURRENT_GRASP_PROFILE,
        matches_calibrated_gripper,
    )

    simulator = MuJoCoPhysicsBackend()
    operations: list[dict[str, Any]] = []

    def record(boundary: BackendOperationBoundary) -> None:
        operations.append({
            "operation_id": boundary.operation_id,
            "kind": boundary.kind,
            "phase": boundary.phase,
            "episode_id": boundary.episode_id,
            "physics_step": boundary.physics_step,
            "sim_time_s": boundary.sim_time_s,
            "error_type": boundary.error_type,
            "monotonic_ns": time.monotonic_ns(),
        })

    started = time.monotonic_ns()
    try:
        simulator.initialize(
            SimulatorConfig(
                render_rgb=True,
                render_depth=True,
                camera_width=recipe.camera["width"],
                camera_height=recipe.camera["height"],
                model_path=str(recipe.model_path),
                physics_dt_s=1 / 240,
                domain_randomization=False,
                seed=seed,
            ),
            model_xml=recipe.model_xml,
        )
        compiled = simulator.model_parameter_evidence()
        if (
            compiled["spec_xml_sha256"] != recipe.compiled_xml_sha256
            or not matches_calibrated_gripper(simulator._model, CURRENT_GRASP_PROFILE)
        ):
            raise ValueError("r593 reset loaded model or gripper differs from the recipe")
        with simulator.observe_operation_boundaries(record):
            simulator.reset(recipe.scenario(seed))
            state = simulator.current_physics_observation()
            frame, ids, labels, hashes = simulator.capture_sensor_frame_with_instances()
            after = simulator.current_physics_observation()
        if (
            len(hashes) != 3
            or len(set(hashes)) != 1
            or frame.episode_id != state.episode_id
            or frame.sim_time_s != 0
            or state.physics_step != 0
            or state.sim_time_s != 0
            or state != after
            or simulator.command_records
            or simulator.fault_records
            or simulator.operation_observer_failures
            or [(row["kind"], row["phase"]) for row in operations] != [
                ("RESET", "BEGIN"), ("CAPTURE", "BEGIN"), ("CAPTURE", "END"),
                ("RESET", "END"), ("CAPTURE", "BEGIN"), ("CAPTURE", "END"),
            ]
        ):
            raise ValueError("r593 reset must retain one unchanged step-zero physical state")

        yaw = recipe.object_yaw_rad
        cosine, sine = math.cos(yaw), math.sin(yaw)
        expected_rotation = [cosine, -sine, 0, sine, cosine, 0, 0, 0, 1]
        if (
            not np.allclose(state.object_position_m, recipe.object_xyz, atol=1e-9, rtol=0)
            or not np.allclose(
                state.object_geom_rotation_row_major, expected_rotation, atol=1e-9, rtol=0
            )
            or state.object_half_extent_m != recipe.cube_half_extent_m
            or state.region_center_m != recipe.target_geom_center_m
        ):
            raise ValueError("r593 reset physical object or support differs from its registration")

        observation = observation_from_sensor_frame(frame, source="mujoco_camera")
        x, y, z = recipe.camera["position"]
        focal = observation.height / (2 * math.tan(math.radians(recipe.camera["fovy_deg"]) / 2))
        width, height = recipe.camera["width"], recipe.camera["height"]
        intrinsics = (focal, focal, (width - 1) / 2, (height - 1) / 2)
        if (
            observation.calibration_version != recipe.camera["calibration_version"]
            or (observation.width, observation.height) != (width, height)
            or observation.camera_to_world != (1, 0, 0, x, 0, -1, 0, y, 0, 0, -1, z, 0, 0, 0, 1)
            or observation.intrinsics != intrinsics
        ):
            raise ValueError("r593 reset camera differs from the loaded registration")
        marked_ids = {key for key, label in labels.items() if label in recipe.marker_geom_names}
        if len(marked_ids) != len(recipe.marker_geom_names):
            raise ValueError("r593 reset loaded model has incomplete marker geometry")
        marker = detect_pose_marker(observation, recipe.marker)
        estimate = asdict(marker)
        estimate["captured_at"] = marker.captured_at.isoformat()
        output_frame = CapturedFrame(observation, ids, labels, hashes[0], hashes)
        evidence = {
            "renderer_input": compiled,
            "controller": f"{MuJoCoMotionController.__module__}.{MuJoCoMotionController.__name__}",
            "operations": operations,
            "physics_state": asdict(state),
            "physics_steps": simulator.total_physics_steps,
            "command_count": len(simulator.command_records),
            "fault_count": len(simulator.fault_records),
            "marker": estimate,
            "marker_visible_pixels": sum(value in marked_ids for value in ids),
        }
    finally:
        simulator.shutdown()
    evidence["capture_interval_ns"] = [started, time.monotonic_ns()]
    return output_frame, evidence


def save_observation(observation: RGBDObservation, directory: Path) -> dict[str, Path]:
    directory.mkdir(parents=True, exist_ok=True)
    paths = {
        "rgb": directory / "rgb.png",
        "depth": directory / "depth.f32",
        "depth_visualization": directory / "depth.png",
        "observation": directory / "observation.json",
    }
    paths["rgb"].write_bytes(base64.b64decode(observation.rgb_png_base64))
    paths["depth"].write_bytes(base64.b64decode(observation.depth_float32_base64))
    paths["depth_visualization"].write_bytes(base64.b64decode(observation.depth_png_base64()))
    metadata = {
        **observation.evidence(),
        "model_image_count": 0,
        "files": {name: path.name for name, path in paths.items() if name != "observation"},
    }
    paths["observation"].write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return paths


def save_captured_frame(frame: CapturedFrame, directory: Path) -> dict[str, Path]:
    """Persist raw registered inputs and offline-only geom IDs for audit."""
    paths = save_observation(frame.observation, directory)
    paths["mask"] = directory / "valid_mask.u8"
    paths["instances"] = directory / "instance_geom_ids.i32"
    paths["mask"].write_bytes(frame.observation.valid_mask_bytes())
    paths["instances"].write_bytes(struct.pack(f"<{len(frame.instance_ids)}i", *frame.instance_ids))
    metadata = json.loads(paths["observation"].read_text(encoding="utf-8"))
    metadata.update(
        {
            "physics_state_hash": frame.physics_state_hash,
            "pass_state_hashes": list(frame.pass_state_hashes),
            "instance_id_convention": "MuJoCo geom ID, -1 background; row-major int32",
            "instance_labels": {str(key): value for key, value in frame.instance_labels.items()},
        }
    )
    metadata["files"].update(
        {
            "mask": paths["mask"].name,
            "instances": paths["instances"].name,
        }
    )
    paths["observation"].write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return paths
