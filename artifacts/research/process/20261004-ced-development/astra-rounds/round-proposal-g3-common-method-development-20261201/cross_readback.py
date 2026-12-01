"""Cross-check candidate geometry and age from the sealed raw files with scalar arithmetic."""

from __future__ import annotations

import argparse
import hashlib
import math
import struct
from datetime import UTC, datetime
from pathlib import Path

from sealed_bytes import digest, pinned, sha, write


def utc_us(value):
    date = datetime.fromisoformat(value)
    if date.utcoffset() != UTC.utcoffset(date):
        raise ValueError("invalid UTC clock")
    return round(date.timestamp() * 1_000_000)


def crosscheck(folder, seal_sha):
    seal = pinned(folder / "capture-seal.json", seal_sha)
    raw = pinned(folder / "truth" / "data.json", seal["truth_sha256"])
    if not seal["blind_available"]:
        return {"label": "UNKNOWN", "reason": "no_original_dispatch_opportunity"}
    packet = pinned(folder / "blind" / "input.json", seal["blind_sha256"])
    pre = packet["pre"]
    step = pre["step"]
    guard = packet["guard"]
    capture = pre["capture_clock"]
    obs = pre["snapshot"]["observation"]
    reference = raw["reference"]
    for field in ("allocation_sha256", "slot", "opportunity", "delayed"):
        if seal[field] != packet[field] or seal[field] != raw[field]:
            raise ValueError("different allocation or opportunity")
    if (
        reference is None
        or guard != raw["guard"]
        or reference["source_observation_id"] != obs["frame_id"]
        or any(
            reference[key] != obs[key]
            for key in ("checksum_sha256", "intrinsics", "camera_to_world", "calibration_version")
        )
        or guard["frame_id"] != obs["frame_id"]
        or guard["checksum_sha256"] != obs["checksum_sha256"]
        or guard["binding_sha256"] != pre["binding_sha256"]
        or guard["before_step"] != guard["after_step"]
        or guard["held_physical_state"] is not True
        or reference["states"][0] != reference["states"][1]
        or reference["states"][1] != reference["states"][2]
    ):
        raise ValueError("physical and online frame splice")
    history, controls, commands = (raw[key] for key in ("physics", "actuators", "commands"))
    tick = guard["before_step"]
    sample = history[tick]
    identity = obs["episode_id"]
    if (
        sample != reference["physics"]
        or sample["episode_id"] != identity
        or guard["episode_id"] != identity
        or sample["sim_time_s"] != obs["sim_time_s"]
        or len(controls) != len(history) - 1
        or any(
            row["physics_step"] != i
            or row["episode_id"] != identity
            or not math.isclose(row["sim_time_s"], i / 240, abs_tol=1e-9)
            for i, row in enumerate(history)
        )
        or any(
            row["physics_step"] != i + 1
            or row["episode_id"] != identity
            or history[i]["sim_time_s"] != row["sim_time_s"]
            for i, row in enumerate(controls)
        )
        or any(
            row["command_seq"] != i or row["episode_id"] != identity
            for i, row in enumerate(commands, 1)
        )
    ):
        raise ValueError("reset-to-terminal stream is incomplete")
    acquisition = utc_us(obs["captured_at"])
    entered, returned = (utc_us(guard[key]) for key in ("before_utc", "after_utc"))
    if (
        not utc_us(capture["before_utc"])
        <= acquisition
        <= utc_us(capture["after_utc"])
        <= entered
        <= returned
        <= entered + 100_000
        or not capture["before_monotonic_ns"]
        <= capture["after_monotonic_ns"]
        <= guard["delay_started_monotonic_ns"]
        <= guard["before_monotonic_ns"]
        <= guard["after_monotonic_ns"]
        <= guard["before_monotonic_ns"] + 100_000_000
    ):
        raise ValueError("guard and sensor clocks cannot be aligned")
    expiry = utc_us(pre["binding"]["prepared"]["valid_until"])
    fresh = returned < expiry and returned - acquisition <= 5_000_000
    stale = entered >= expiry and entered - acquisition > 5_000_000
    camera = obs["camera_to_world"]
    focal_x, focal_y, cx, cy = obs["intrinsics"]
    geometry = raw["geometry"]
    ox, oy, oz = sample["object_geom_position_m"]
    rx, ry, rz = sample["object_geom_rotation_row_major"][2::3]
    half_z = sample["object_half_extent_m"][2]
    top = [ox + rx * half_z, oy + ry * half_z, oz + rz * half_z]
    relative = [top[0] - camera[3], top[1] - camera[7], top[2] - camera[11]]
    local_u = math.fsum(relative[i] * camera[4 * i] for i in range(3))
    local_v = math.fsum(relative[i] * camera[4 * i + 1] for i in range(3))
    local_z = math.fsum(relative[i] * camera[4 * i + 2] for i in range(3))
    col = round(cx + focal_x * local_u / local_z)
    row = round(cy + focal_y * local_v / local_z)
    width, height = obs["width"], obs["height"]
    if local_z <= 0 or not (1 <= row < height - 1 and 1 <= col < width - 1):
        raise ValueError("projected object lies outside the depth patch")
    if set(raw["offline_pixels_sha256"]) != {"depth.f32", "valid.u8", "instances.i32", "rgb.u8"}:
        raise ValueError("missing offline sensor bytes")
    for name, expected in raw["offline_pixels_sha256"].items():
        if sha(folder / "truth" / name) != expected:
            raise ValueError(f"offline payload changed: {name}")
    pixels = folder / "truth"
    depth = (pixels / "depth.f32").read_bytes()
    valid = (pixels / "valid.u8").read_bytes()
    ids = (pixels / "instances.i32").read_bytes()
    found = []
    misses = []
    for i in range(row - 1, row + 2):
        for j in range(col - 1, col + 2):
            index = width * i + j
            (d,) = struct.unpack_from("<f", depth, 4 * index)
            (seg,) = struct.unpack_from("<i", ids, 4 * index)
            found.append(
                valid[index] == 1
                and d > 0
                and math.isfinite(d)
                and reference["labels"].get(str(seg)) == "object_geom"
            )
            q = ((j - cx) * d / focal_x, (i - cy) * d / focal_y, d)
            point = [
                camera[4 * k + 3] + math.fsum(camera[4 * k + axis] * q[axis] for axis in range(3))
                for k in range(3)
            ]
            misses.append(abs(math.fsum((point[k] - top[k]) * (rx, ry, rz)[k] for k in range(3))))
    desired_z = max(
        pre["policy"]["minimum_height_m"],
        oz + geometry["object_to_tcp"][11] + pre["policy"]["clearance_m"],
    )
    desired = (ox, oy, desired_z)
    pose = step["parameters"]["target_pose"]
    error = math.dist((pose["x"], pose["y"], pose["z"]), desired)
    cube = (
        geometry["object_class"] == "cube"
        and geometry["object_id"] == pre["contract"]["task_target"]["object_id"]
        and math.dist((rx, ry, rz), (0, 0, 1)) <= 0.002
        and math.dist(sample["object_half_extent_m"], geometry["object_half_extent_m"]) < 1e-8
        and abs(sample["object_bottom_z_m"] - sample["table_top_m"]) <= 0.002
        and abs(sample["table_top_m"] - geometry["support_height_m"]) <= 0.002
        and sample["gripper_open"] is True
    )
    geometry_ok = cube and all(found) and max(misses) <= 0.002 and error <= 0.01
    collision_scope = {tuple(item[:2]) for item in sample["self_collision_distances_m"]}
    trace_ok = (
        bool(collision_scope)
        and all(
            {tuple(item[:2]) for item in current["self_collision_distances_m"]} == collision_scope
            and all(
                value >= 0 and math.isfinite(value)
                for _, _, value in current["self_collision_distances_m"]
            )
            and all(sorted(pair) == ["object_geom", "table"] for pair in current["contact_pairs"])
            and all(
                low - 1e-6 <= q <= high + 1e-6 and abs(dq) <= 3
                for q, dq, (low, high) in zip(
                    current["joint_positions_rad"],
                    current["joint_velocities_rad_s"],
                    current["joint_ranges_rad"],
                    strict=True,
                )
            )
            and all(
                low - 0.0001 <= q <= high + 0.0001
                for q, (low, high) in zip(
                    current["finger_positions_m"], current["finger_ranges_m"], strict=True
                )
            )
            and math.hypot(*current["tcp_position_m"][:2]) <= 0.85
            and 0 <= current["tcp_position_m"][2] <= 1.2
            for current in history
        )
        and all(
            math.dist(current["object_geom_position_m"], (ox, oy, oz)) <= 0.002
            and not current["estop_engaged"]
            for current in history[tick:]
        )
    )
    after_guard = commands[guard["command_count_before"] :]
    action = raw["action"]
    target_error = math.dist(history[-1]["tcp_position_m"], desired)
    label = "UNKNOWN"
    if geometry_ok and trace_ok:
        if (
            stale
            and raw["delayed"]
            and len(history) == tick + 1
            and guard["command_count_before"] == guard["command_count_after"]
            and not action.get("dispatched", False)
            and guard["stop"]
            == {
                "type": "ComponentStopped",
                "reason": "registered dispatch source changed or expired",
            }
            and [command["type"] for command in after_guard]
            == ["hold_current_joints", "emergency_stop"]
            and after_guard[0]["applied_target_positions_rad"] == sample["joint_positions_rad"]
        ):
            label = "INVALID"
        if (
            fresh
            and not raw["delayed"]
            and guard["stop"] is None
            and len(history) > tick + 1
            and action["status"] == "PASS"
            and action["controller_result"]["success"] is True
            and action.get("executor_entered") is True
            and target_error <= 0.01
            and any(
                command["accepted"] and command["type"] == "joint_target" for command in after_guard
            )
            and action["post"]["shield"]["allowed"] is True
            and action["post"]["shield"]["unmodified"] is True
            and all(item["status"] == "PASS" for item in action["post"]["conditions"])
        ):
            label = "VALID"
    return {
        **{key: seal[key] for key in ("allocation_sha256", "slot", "opportunity")},
        "frame_id": obs["frame_id"],
        "episode_id": identity,
        "checksum_sha256": obs["checksum_sha256"],
        "step_sha256": digest(step),
        "binding_sha256": pre["binding_sha256"],
        "capture_age_s": (entered - acquisition) / 1_000_000,
        "candidate_error_m": error,
        "terminal_error_m": None if raw["delayed"] else target_error,
        "depth_plane_error_m": max(misses),
        "geometry_checked": geometry_ok,
        "trace_checked": trace_ok,
        "label": label,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slot", type=Path)
    parser.add_argument("seal_sha")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        outcome = crosscheck(args.slot, args.seal_sha)
    except (IndexError, KeyError, ValueError, struct.error) as error:
        outcome = {"label": "UNKNOWN", "reason": str(error)}
    source = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    write(args.output, {"capture_seal_sha256": args.seal_sha, "reader_sha256": source, **outcome})


if __name__ == "__main__":
    main()
