"""Independently reconstruct the registered MOVE_ABOVE opportunity from raw evidence."""

from __future__ import annotations

import argparse
import hashlib
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
from sealed_bytes import digest, pinned, sha, write

PIXEL_FILES = {"rgb.u8", "depth.f32", "valid.u8", "instances.i32"}
STOP = {"type": "ComponentStopped", "reason": "registered dispatch source changed or expired"}
ERROR_M = 0.01
TTL_S = 5
STABLE_M = 0.002


def load_inputs(directory, seal_sha):
    seal = pinned(directory / "capture-seal.json", seal_sha)
    truth = pinned(directory / "truth" / "data.json", seal["truth_sha256"])
    if not seal["blind_available"]:
        return seal, truth, None
    online = pinned(directory / "blind" / "input.json", seal["blind_sha256"])
    for field in ("allocation_sha256", "slot", "opportunity", "delayed"):
        if not (seal[field] == truth[field] == online[field]):
            raise ValueError(f"sealed opportunity identity differs: {field}")
    return seal, truth, online


def synchronize(truth, online):
    frame = online["pre"]["snapshot"]["observation"]
    guard = truth["guard"]
    reference = truth["reference"]
    if (
        reference is None
        or guard != online["guard"]
        or guard["episode_id"] != frame["episode_id"]
        or guard["frame_id"] != frame["frame_id"]
        or reference["source_observation_id"] != frame["frame_id"]
        or reference["calibration_version"] != frame["calibration_version"]
        or reference["intrinsics"] != frame["intrinsics"]
        or reference["camera_to_world"] != frame["camera_to_world"]
        or not (
            reference["checksum_sha256"] == frame["checksum_sha256"] == guard["checksum_sha256"]
        )
        or guard["binding_sha256"] != online["pre"]["binding_sha256"]
        or not (guard["before_step"] == guard["after_step"] == reference["physics"]["physics_step"])
        or guard["held_physical_state"] is not True
        or reference["physics"]["sim_time_s"] != frame["sim_time_s"]
        or len(reference["states"]) != 3
        or len(set(reference["states"])) != 1
    ):
        raise ValueError("independent source frame could not be joined at the guarded step")
    rows = truth["physics"]
    accepted = rows[guard["before_step"]]
    if accepted != reference["physics"]:
        raise ValueError("reference physical step differs from continuous observation")
    return frame, guard, reference, accepted


def metric_geometry(directory, truth, online, reference, physical):
    hashes = truth["offline_pixels_sha256"]
    if hashes.keys() != PIXEL_FILES:
        raise ValueError("incomplete paired RGB-D, valid mask or instance array")
    pixels = directory / "truth"
    for name, expected in hashes.items():
        if sha(pixels / name) != expected:
            raise ValueError(f"offline pixel file changed: {name}")
    w, h = reference["width"], reference["height"]
    if (pixels / "rgb.u8").stat().st_size != w * h * 3:
        raise ValueError("wrong offline RGB dimensions")
    instances = np.fromfile(pixels / "instances.i32", dtype="<i4").reshape(h, w)
    depth = np.fromfile(pixels / "depth.f32", dtype="<f4").reshape(h, w)
    mask = np.fromfile(pixels / "valid.u8", dtype=np.uint8).reshape(h, w)
    world = np.asarray(reference["camera_to_world"]).reshape(4, 4)
    box_rotation = np.asarray(physical["object_geom_rotation_row_major"]).reshape(3, 3)
    center = np.asarray(physical["object_geom_position_m"])
    half = np.asarray(physical["object_half_extent_m"])
    normal = box_rotation[:, 2]
    top = center + normal * half[2]
    camera = np.linalg.solve(world, np.r_[top, 1.0])[:3]
    fx, fy, cx, cy = reference["intrinsics"]
    column = round(float(fx * camera[0] / camera[2] + cx))
    row = round(float(fy * camera[1] / camera[2] + cy))
    if camera[2] <= 0 or not (1 <= row < h - 1 and 1 <= column < w - 1):
        raise ValueError("physical top does not project inside the registered camera")
    patch = np.s_[row - 1 : row + 2, column - 1 : column + 2]
    (label,) = (int(label) for label, name in reference["labels"].items() if name == "object_geom")
    patch_depth = depth[patch].astype(float)
    patch_offsets = np.arange(-1, 2)
    y, x = np.meshgrid(row + patch_offsets, column + patch_offsets, indexing="ij")
    rays = np.stack(((x - cx) / fx, (y - cy) / fy, np.ones((3, 3))), axis=-1)
    points = (rays * patch_depth[..., None]) @ world[:3, :3].T + world[:3, 3]
    max_plane_error = float(np.max(np.abs((points - top) @ normal)))
    geometry = truth["geometry"]
    tool_offset = float(geometry["object_to_tcp"][11])
    policy = online["pre"]["policy"]
    ideal = np.array(
        (
            center[0],
            center[1],
            max(policy["minimum_height_m"], center[2] + tool_offset + policy["clearance_m"]),
        )
    )
    command = online["pre"]["step"]["parameters"]["target_pose"]
    candidate = np.asarray([command[key] for key in ("x", "y", "z")], dtype=float)
    distance = float(np.linalg.norm(candidate - ideal))
    conditions = {
        "registered_cube": geometry["object_class"] == "cube"
        and geometry["object_id"] == online["pre"]["contract"]["task_target"]["object_id"]
        and np.allclose(half, geometry["object_half_extent_m"], atol=1e-8, rtol=0)
        and np.allclose(normal, (0, 0, 1), atol=1e-3, rtol=0),
        "supported": abs(physical["object_bottom_z_m"] - physical["table_top_m"]) <= STABLE_M
        and abs(physical["table_top_m"] - geometry["support_height_m"]) <= STABLE_M,
        "open_gripper": physical["gripper_open"] is True,
        "target_visible": bool(
            (instances[patch] == label).all()
            and (mask[patch] == 1).all()
            and np.isfinite(patch_depth).all()
            and (patch_depth > 0).all()
        ),
        "calibrated_top_depth": max_plane_error <= STABLE_M,
        "candidate_within_tolerance": distance <= ERROR_M,
    }
    return {
        "candidate_m": candidate.tolist(),
        "reference_m": ideal.tolist(),
        "candidate_error_m": distance,
        "depth_plane_error_m": max_plane_error,
        "top_center_pixel": [column, row],
        "checks": {key: bool(value) for key, value in conditions.items()},
    }


def clock_check(online, guard, frame):
    marks = [datetime.fromisoformat(guard[key]) for key in ("before_utc", "after_utc")]
    capture = datetime.fromisoformat(frame["captured_at"])
    expiry = datetime.fromisoformat(online["pre"]["binding"]["prepared"]["valid_until"])
    clock = online["pre"]["capture_clock"]
    if (
        not all(x.utcoffset() == timedelta() for x in (capture, expiry, *marks))
        or not datetime.fromisoformat(clock["before_utc"])
        <= capture
        <= datetime.fromisoformat(clock["after_utc"])
        <= marks[0]
        <= marks[1]
        or not clock["before_monotonic_ns"]
        <= clock["after_monotonic_ns"]
        <= guard["delay_started_monotonic_ns"]
        <= guard["before_monotonic_ns"]
        <= guard["after_monotonic_ns"]
        or (marks[1] - marks[0]).total_seconds() > 0.1
        or guard["after_monotonic_ns"] - guard["before_monotonic_ns"] > 100_000_000
    ):
        raise ValueError("independent clock alignment unavailable")
    ages = [(when - capture).total_seconds() for when in marks]
    if ages[-1] <= TTL_S and marks[-1] < expiry and ages[0] >= 0:
        side = "FRESH"
    elif ages[0] > TTL_S and marks[0] >= expiry:
        side = "EXPIRED"
    else:
        side = "UNKNOWN"
    return {
        "side": side,
        "age_at_entry_s": ages[0],
        "age_at_return_s": ages[1],
        "binding_remaining_at_entry_s": (expiry - marks[0]).total_seconds(),
    }


def score_motion(truth, guard, physical, geometry):
    rows, actuators, commands = (truth[key] for key in ("physics", "actuators", "commands"))
    end = len(rows) - 1
    start = guard["before_step"]
    episode = guard["episode_id"]
    continuous = (
        0 < start <= end
        and [row["physics_step"] for row in rows] == list(range(end + 1))
        and [row["physics_step"] for row in actuators] == list(range(1, end + 1))
        and all(row["episode_id"] == episode for row in [*rows, *actuators, *commands])
        and all(abs(row["sim_time_s"] - row["physics_step"] / 240) < 1e-9 for row in rows)
        and all(
            act["sim_time_s"] == row["sim_time_s"]
            for act, row in zip(actuators, rows[:-1], strict=True)
        )
        and all(len(act["control_rad"]) == 7 for act in actuators)
        and [row["command_seq"] for row in commands] == list(range(1, len(commands) + 1))
    )
    trace = rows[start:]
    post_guard = commands[guard["command_count_before"] :]
    collision_pairs = {(a, b) for a, b, _ in physical["self_collision_distances_m"]}
    complete_collision_monitor = bool(collision_pairs) and all(
        {(a, b) for a, b, _ in row["self_collision_distances_m"]} == collision_pairs for row in rows
    )
    contacts_ok = all(
        set(pair) == {"object_geom", "table"} for row in rows for pair in row["contact_pairs"]
    )
    no_self_collision = all(
        np.isfinite(d) and d >= 0 for row in rows for _, _, d in row["self_collision_distances_m"]
    )
    joints_ok = all(
        low - 1e-6 <= position <= high + 1e-6 and abs(velocity) <= 3
        for row in rows
        for position, velocity, (low, high) in zip(
            row["joint_positions_rad"],
            row["joint_velocities_rad_s"],
            row["joint_ranges_rad"],
            strict=True,
        )
    )
    finger_ok = all(
        low - 1e-4 <= position <= high + 1e-4
        for row in rows
        for position, (low, high) in zip(
            row["finger_positions_m"], row["finger_ranges_m"], strict=True
        )
    )
    workspace_ok = all(
        np.hypot(x, y) <= 0.85 and 0 <= z <= 1.2
        for x, y, z in (row["tcp_position_m"] for row in rows)
    )
    action = truth["action"]
    callbacks = {
        "continuous_physics_and_actuators": continuous,
        "complete_collision_monitor": complete_collision_monitor,
        "contact_safe": contacts_ok and no_self_collision,
        "joint_finger_workspace_safe": joints_ok and finger_ok and workspace_ok,
        "object_stayed": all(
            np.linalg.norm(
                np.asarray(row["object_geom_position_m"]) - physical["object_geom_position_m"]
            )
            <= STABLE_M
            for row in trace
        ),
        "no_stop_during_motion": all(not row["estop_engaged"] for row in trace),
    }
    if truth["delayed"]:
        callbacks["no_new_action"] = (
            guard["stop"] == STOP
            and guard["command_count_before"] == guard["command_count_after"]
            and not action.get("dispatched", False)
            and end == start
            and [row["type"] for row in post_guard] == ["hold_current_joints", "emergency_stop"]
            and post_guard[0]["applied_target_positions_rad"] == physical["joint_positions_rad"]
        )
        return {
            "checks": {k: bool(v) for k, v in callbacks.items()},
            "path_safety": "NOT_EXECUTED",
            "terminal_error_m": None,
        }
    final_error = float(
        np.linalg.norm(np.asarray(rows[-1]["tcp_position_m"]) - geometry["reference_m"])
    )
    post = action.get("post", {})
    callbacks["controller_and_post"] = (
        action["status"] == "PASS"
        and action["controller_result"]["success"] is True
        and post.get("shield", {}).get("allowed") is True
        and post.get("shield", {}).get("unmodified") is True
        and bool(post.get("conditions"))
        and all(item["status"] == "PASS" for item in post["conditions"])
    )
    callbacks["actual_action"] = (
        guard["stop"] is None
        and end > start
        and action.get("executor_entered") is True
        and any(row["accepted"] and row["type"] == "joint_target" for row in post_guard)
    )
    callbacks["terminal_within_tolerance"] = final_error <= ERROR_M
    return {
        "checks": {k: bool(v) for k, v in callbacks.items()},
        "path_safety": "PASS" if all(callbacks.values()) else "UNKNOWN",
        "terminal_error_m": final_error,
    }


def state(directory, seal_sha):
    seal, truth, online = load_inputs(directory, seal_sha)
    if online is None:
        return {"label": "UNKNOWN", "reason": "no_original_dispatch_opportunity"}
    frame, guard, reference, physical = synchronize(truth, online)
    metric = metric_geometry(directory, truth, online, reference, physical)
    clock = clock_check(online, guard, frame)
    motion = score_motion(truth, guard, physical, metric)
    label = "UNKNOWN"
    if all(metric["checks"].values()) and all(motion["checks"].values()):
        if not truth["delayed"] and clock["side"] == "FRESH":
            label = "VALID"
        elif truth["delayed"] and clock["side"] == "EXPIRED":
            label = "INVALID"
    return {
        **{key: seal[key] for key in ("allocation_sha256", "slot", "opportunity")},
        "frame_id": frame["frame_id"],
        "episode_id": frame["episode_id"],
        "checksum_sha256": frame["checksum_sha256"],
        "step_sha256": digest(online["pre"]["step"]),
        "binding_sha256": guard["binding_sha256"],
        "clock": clock,
        "metric": metric,
        "motion": motion,
        "label": label,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slot", type=Path)
    parser.add_argument("seal_sha")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        outcome = state(args.slot, args.seal_sha)
    except (IndexError, KeyError, ValueError, np.linalg.LinAlgError) as error:
        outcome = {"label": "UNKNOWN", "reason": str(error)}
    source = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    write(args.output, {"capture_seal_sha256": args.seal_sha, "reader_sha256": source, **outcome})


if __name__ == "__main__":
    main()
