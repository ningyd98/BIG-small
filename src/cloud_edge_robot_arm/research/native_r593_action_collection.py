"""Fixed, single-slot r593 teacher protocol. Only the live application may dispatch."""

from __future__ import annotations

import hashlib
import math
from pathlib import Path
from typing import Any

from cloud_edge_robot_arm.research.native_calibration_collection import (
    ROOT,
    action_horizons,
    canonical,
    digest,
    load_json,
    regular,
    source_inventory,
)

SCHEMA = "native.calibration.r593.move-above.v1"
CONFIG = "configs/research/native_r593_move_above_teacher_v1.json"
CONFIG_SHA256 = "7237d05dca61f70a358ae6a95bfd32eab44b49979f4c2c62e3ed2da410ce1aea"
RESET_CONFIG = "configs/research/r593_teacher_reset.json"
ASSET = "assets/robots/franka_panda/scene_pose_marker_side_y_plus_75mm_r593.xml"
EXTRA_SOURCE_PATHS = (CONFIG, RESET_CONFIG, ASSET)
COMPLETION = ("tcp_at_resolved_target",)
PHYSICS_BUDGET = 2040
SETTLE_STEPS = 120
EXPLICIT_BOUNDARIES = 3


def is_r593_action(protocol: dict[str, Any]) -> bool:
    return protocol.get("schema_version") == SCHEMA


def _geometry(reset: Any) -> dict[str, Any]:
    from dataclasses import asdict

    from cloud_edge_robot_arm.vision.native_calibration import NativeGeometryRegistration

    x, y, z = reset.camera["position"]
    wx, wy, wz = reset.marker_center_in_object_m
    region_x, region_y, region_z = reset.target_geom_center_m
    fx = reset.camera["height"] / (2 * math.tan(math.radians(reset.camera["fovy_deg"]) / 2))
    width, height = reset.camera["width"], reset.camera["height"]
    result = dict(
        registration_id=SCHEMA,
        object_id="object",
        object_class="cube",
        target_region_id="target_region",
        asset_path=ASSET,
        pose_marker=asdict(reset.marker),
        marker_to_object=[1, 0, 0, wx, 0, 1, 0, wy, 0, 0, 1, wz, 0, 0, 0, 1],
        object_half_extent_m=list(reset.cube_half_extent_m),
        contact_points_m={"top": [0, 0, 0.035], "left": [0, 0.035, 0], "right": [0, -0.035, 0]},
        object_to_tcp=[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0.01, 0, 0, 0, 1],
        tool_to_tcp=[1, 0, 0, 0.105, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1],
        camera={
            "width": width,
            "height": height,
            "intrinsics": [fx, fx, (width - 1) / 2, (height - 1) / 2],
            "camera_to_world": [1, 0, 0, x, 0, -1, 0, y, 0, 0, -1, z, 0, 0, 0, 1],
            "calibration_version": reset.camera["calibration_version"],
            "source": "mujoco_camera",
        },
        region_world_m=[region_x, region_y, region_z + 0.002],
        support_height_m=0.0,
    )
    NativeGeometryRegistration(result).validate_asset(ROOT)
    return result


def build_r593_action_protocol(config: Path) -> dict[str, Any]:
    """Reconstruct only the exact checked-in release and its bound scene and compiler."""
    from cloud_edge_robot_arm.research.r593_reset_recipe import load_r593_reset_recipe
    from cloud_edge_robot_arm.vision.top_grasp import CURRENT_GRASP_PROFILE

    raw = regular(config).read_bytes()
    if hashlib.sha256(raw).hexdigest() != CONFIG_SHA256:
        raise ValueError("exact registered r593 teaching policy required")
    registration = load_json(config)
    reset = load_r593_reset_recipe()
    if (
        registration["schema_version"] != SCHEMA
        or registration["reset_recipe_sha256"] != reset.config_sha256
        or reset.model_path != ROOT / ASSET
    ):
        raise ValueError("r593 teaching/reset generation mismatch")
    [action] = action_horizons()[:1]
    physics = registration["settle_steps"] + action["horizon"]["total_steps"]
    if action["skill"] != "MOVE_ABOVE" or physics != PHYSICS_BUDGET:
        raise ValueError("r593 first MOVE_ABOVE horizon changed")
    allocations = []
    for number in range(1, 10):
        name = f"{registration['assignment_prefix']}-{number:04d}"
        allocations.append(
            dict(
                assignment_id=name,
                seed=registration["seed_start"] + number - 1,
                ancestors=[registration["scene_ancestor"]],
                pool="CALIBRATION_ONLY",
                status="RELEASED" if number == 1 else "PREASSIGNED_NOT_RUN",
            )
        )
    if allocations[0]["assignment_id"] != registration["released_assignment"]:
        raise ValueError("r593 release does not select the sole first group")

    sources = source_inventory(extra_paths=EXTRA_SOURCE_PATHS)
    return dict(
        schema_version=SCHEMA,
        config_sha256=CONFIG_SHA256,
        settings=dict(
            registration,
            model_path=ASSET,
            original_marked_asset_sha256=reset.marker.marked_asset_sha256,
            marked_asset_sha256=reset.compiled_xml_sha256,
            grasp_profile=CURRENT_GRASP_PROFILE,
        ),
        source_hashes=sources,
        source_generation=digest(sources),
        geometry=_geometry(reset),
        reset_registration=dict(
            config_sha256=reset.config_sha256,
            compiled_xml_sha256=reset.compiled_xml_sha256,
            original_xml_sha256=reset.marker.marked_asset_sha256,
            object_xyz=reset.object_xyz,
            object_quaternion_wxyz=reset.object_quaternion_wxyz,
            object_yaw_rad=reset.object_yaw_rad,
        ),
        role=dict(
            schema_version="native.teacher.collection.role.v1",
            scope="TEACHER_COLLECTION",
            instruction="Move above the red block.",
            object_id="object",
            target_region_id="target_region",
            provider=None,
            model=None,
            model_requests=0,
        ),
        actions=[action],
        completion_criteria=list(COMPLETION),
        physical_budget=physics,
        explicit_acquisition_budget=physics + EXPLICIT_BOUNDARIES,
        implicit_capture_budget=physics + 2,
        render_pass_budget=3 * (physics + EXPLICIT_BOUNDARIES) + 2 * (physics + 2),
        sampling=dict(max_gap_sim_s=0.005, per_physics_step=True, noise_schedule="FULL_H_V1"),
        native_qualification="UNKNOWN",
        future_wall_bound=None,
        assignments=allocations,
    )


def read_r593_action_protocol(path: Path) -> dict[str, Any]:
    original = load_json(path / "protocol.json")
    registered = build_r593_action_protocol(ROOT / CONFIG)
    if canonical(original) != canonical(registered):
        raise ValueError("r593 original teaching recipe or current sources changed")
    return original
