"""Blind decoding and independent motion scoring for the registered G3 episode."""

import argparse
import hashlib
import math
import os
import struct
import sys
import tempfile
from dataclasses import asdict
from itertools import pairwise
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import motion_inputs as data  # noqa: E402
import mujoco  # noqa: E402
from motion_inputs import bridge, np, passive  # noqa: E402

from cloud_edge_robot_arm.vision.pose_markers import (  # noqa: E402
    PoseMarkerRegistration,
    detect_pose_marker,
)


def blind_decode(folder, marker):
    observations = {}
    for path in sorted(folder.iterdir()):
        step = int(path.name)
        assert path.name == f"{step:04d}" and 0 <= step <= data.STEPS
        observation = data.read_blind(path)
        estimate = asdict(detect_pose_marker(observation, PoseMarkerRegistration(**marker)))
        estimate["captured_at"] = estimate["captured_at"].isoformat()
        observations[step] = estimate
    return observations


def state_sha(row):
    digest = hashlib.sha256(struct.pack("<d", row["sim_time_s"]))
    keys = ("qpos", "qvel", "act", "ctrl")
    assert set(row["camera_state"]) == set(keys)
    for key in keys:
        values = np.asarray(row["camera_state"][key], dtype="<f8")
        digest.update(struct.pack("<I", values.size))
        digest.update(values.tobytes())
    return digest.hexdigest()


def verify_frame(row, physical, observation, expected, episode):
    step = row["step"]
    data.frame_checks(observation, step, episode, expected["camera"])
    expected_sha = physical["state_sha256"]
    if (
        row["state_sha256"] != expected_sha
        or row["pass_state_sha256"] != [expected_sha] * 3
        or row["captured_at"] != observation.captured_at.isoformat()
        or row["checksum_sha256"] != observation.checksum_sha256
        or not physical["observed_ns"] <= row["capture_begin_ns"] <= row["capture_end_ns"]
    ):
        raise ValueError("registered observation is not synchronized with its physical step")


def rigid_reference(physical, reference):
    assert reference["definition"] == "quiet-geom-origin"
    assert reference["cube_geom_quaternion"] == [1.0, 0.0, 0.0, 0.0]
    body_rotation = np.asarray(physical["object_geom_rotation_row_major"]).reshape(3, 3)
    local_rotation = np.zeros(9)
    mujoco.mju_quat2Mat(local_rotation, np.asarray(reference["asset_geom_quaternion"]))
    position = np.asarray(physical["object_geom_position_m"]) + body_rotation @ np.asarray(
        reference["origin_from_object_geom_m"]
    )
    rotation = body_rotation @ local_rotation.reshape(3, 3)
    if not np.allclose(position, physical["marker_center_m"], atol=1e-9, rtol=0) or not np.allclose(
        rotation.ravel(), physical["marker_rotation"], atol=1e-9, rtol=0
    ):
        raise ValueError("derived quiet marker geometry differs from its rendered reference")
    return position, rotation


def estimate_error(estimate, position, rotation, labels, ids):
    marker_ids = {int(key) for key, value in labels.items() if value.startswith("pose_marker_")}
    assert set(np.unique(ids)) <= {-1, *(int(key) for key in labels)}
    visible = np.isin(ids, list(marker_ids))
    result = {
        "visible_marker_pixels": int(visible.sum()),
        "status": estimate["status"],
        "reason": estimate["reason"],
        "error": None,
    }
    if estimate["status"] != "OBSERVED":
        return result
    assert estimate["observed_marker_ids"] == [7] and estimate["geometric_error_bound_m"] is None
    corners = np.asarray(estimate["ordered_corners_px"])
    pixel = corners.mean(axis=0)
    supported = []
    for point in (*corners, pixel):
        x, y = np.rint(point).astype(int)
        supported.append(bool(visible[y - 1 : y + 2, x - 1 : x + 2].any()))
    measured = np.asarray(estimate["marker_center_world_m"])
    normal = rotation[:, 2]
    measured_normal = np.asarray(estimate["rotation_marker_to_world"]).reshape(3, 3)[:, 2]
    delta = measured - position
    height = float(delta @ normal)
    result.update(
        {
            "estimated": measured.tolist(),
            "reference": position.tolist(),
            "pixel": pixel.tolist(),
            "supported_corners_and_center": supported,
            "error": {
                "center_m": float(np.linalg.norm(delta)),
                "y_signed_m": float(delta[1]),
                "normal_component_m": abs(height),
                "tangential_m": float(np.linalg.norm(delta - normal * height)),
                "normal_angle_deg": math.degrees(
                    math.acos(np.clip(normal @ measured_normal, -1, 1))
                ),
            },
        }
    )
    return result


def measure_stats(values):
    if not values:
        return None
    median, p95, maximum = np.percentile(values, [50, 95, 100])
    return {"median": float(median), "p95": float(p95), "max": float(maximum)}


def coverage_rows(start, stop, readings, frames, minimum_span=0.0):
    expected = list(range(start, stop + 1))
    observed = [step for step in expected if readings.get(step, {}).get("status") == "OBSERVED"]
    captured = [step for step in expected if step in frames]
    missing_run = longest_run = 0
    for step in expected:
        missing_run = 0 if step in observed else missing_run + 1
        longest_run = max(longest_run, missing_run)
    optical_wall = [
        (frames[n]["capture_begin_ns"] - frames[p]["capture_begin_ns"]) / 1e9
        for p, n in pairwise(observed)
    ]
    velocity_error = []
    span = (observed[-1] - observed[0]) * data.DT if observed else None
    if len(observed) >= 3 and span >= minimum_span:
        for former, current in pairwise(observed):
            if current != former + 1:
                continue
            change = (readings[current]["estimated"][1] - readings[former]["estimated"][1]) - (
                readings[current]["reference"][1] - readings[former]["reference"][1]
            )
            velocity_error.append(abs(change) / data.DT)
    errors = {
        key: measure_stats([readings[step]["error"][key] for step in observed])
        for key in (
            "center_m",
            "y_signed_m",
            "normal_component_m",
            "tangential_m",
            "normal_angle_deg",
        )
    }

    def net(key):
        if not observed:
            return None
        return (
            np.asarray(readings[observed[-1]][key]) - np.asarray(readings[observed[0]][key])
        ).tolist()

    return {
        "planned": len(expected),
        "captured": len(captured),
        "observed": len(observed),
        "unknown": len(captured) - len(observed),
        "missing": len(expected) - len(captured),
        "longest_missing_or_unknown_ticks": longest_run,
        "largest_observed_interval_sim_s": max(
            ((n - p) * data.DT for p, n in pairwise(observed)), default=None
        ),
        "largest_observed_interval_wall_s": max(optical_wall, default=None),
        "observed_span_sim_s": span,
        "center_and_orientation_error": errors,
        "consecutive_pair_y_velocity_abs_error_m_s": measure_stats(velocity_error),
        "consecutive_pair_velocity_count": len(velocity_error),
        "reference_net_m": net("reference"),
        "estimated_net_m": net("estimated"),
        "estimated_net_px": net("pixel"),
    }


def validate_physics(rows, actuators, outcome, faults):
    assert len(rows) == outcome["steps"] + 1 and len(actuators) == outcome["steps"]
    expected_force = faults[0]["physics_step"] if faults else data.STEPS
    cleared = faults[1]["physics_step"] if len(faults) == 2 else data.STEPS
    allowed_extra = {
        "begin_ns",
        "observed_ns",
        "hard_safety",
        "qpos_object_y",
        "force_y_n",
        "marker_center_m",
        "marker_rotation",
        "state_sha256",
        "camera_state",
    }
    for step, row in enumerate(rows):
        assert row["physics_step"] == step and row["episode_id"] == rows[0]["episode_id"]
        assert math.isclose(row["sim_time_s"], step * data.DT, abs_tol=1e-9)
        assert state_sha(row) == row["state_sha256"]
        assert -2 <= row["force_y_n"] <= 2
        if not expected_force < step <= cleared:
            assert row["force_y_n"] == 0
        physical = passive.PhysicsStepObservation(
            **{key: value for key, value in row.items() if key not in allowed_extra}
        )
        assert passive.safety(physical) == row["hard_safety"]
        if outcome["status"] == "NATIVE_COMPLETE":
            assert not row["hard_safety"]
        if step:
            act = actuators[step - 1]
            assert act["episode_id"] == row["episode_id"] and act["physics_step"] == step
            assert act["applied_joint_targets_rad"] == outcome["initial_joint_targets"]
            assert act["pre_joint_positions_rad"] == rows[step - 1]["joint_positions_rad"]
            assert act["control_rad"] == row["camera_state"]["ctrl"][:7]


def score(session, registry, blind_receipt):
    outcome = bridge.read(session / "terminal.json")
    expected = bridge.read(registry)
    assert bridge.read(session / "started.json")["registered_sha256"] == bridge.sha(registry)
    assert outcome["cloud_requests"] == outcome["external_commands"] == 0
    assert bridge.read(session / "commands.json") == []
    complete = outcome["status"] == "NATIVE_COMPLETE"
    faults = bridge.read(session / "fault-events.json")
    data.fault_checks(faults, complete=complete)
    physical = data.lines(session / "physics.jsonl")
    act = data.lines(session / "actuators.jsonl")
    validate_physics(physical, act, outcome, faults)
    reference = bridge.read(session / "marker-reference.json")
    frame_records = data.lines(session / "frames.jsonl")
    assert [record["step"] for record in frame_records] == list(range(outcome["frames"]))
    blind = blind_decode(session / "blind", expected["marker"])
    assert bridge.canonical(blind) == bridge.canonical(bridge.read(blind_receipt))
    frames = {}
    measurements = {}
    for frame in frame_records:
        step = frame["step"]
        name = f"{step:04d}"
        path = session / "blind" / name
        assert frame["files_sha256"] == {item.name: bridge.sha(item) for item in path.iterdir()}
        observation = data.read_blind(path)
        verify_frame(frame, physical[step], observation, expected, physical[0]["episode_id"])
        ids_path = session / "instances" / (name + ".z")
        assert bridge.sha(ids_path) == frame["instances_sha256"]
        ids = data.read_instances(ids_path)
        assert hashlib.sha256(ids.tobytes()).hexdigest() == frame["restored_instances_sha256"]
        truth_position, truth_rotation = rigid_reference(physical[step], reference)
        frames[step] = frame
        measurements[step] = estimate_error(
            blind[step], truth_position, truth_rotation, frame["instance_labels"], ids
        )
    assert set(frames) == set(blind)
    stop = faults[-1]["physics_step"] if len(faults) == 2 else data.NOMINAL_END
    driven_m = (
        None
        if len(physical) <= stop
        else physical[stop]["object_geom_position_m"][1]
        - physical[data.START]["object_geom_position_m"][1]
    )
    identifiable = driven_m is not None and driven_m >= 0.02
    phases = {
        name: coverage_rows(begin, end, measurements, frames, minimum_span=sample_span)
        for name, begin, end, sample_span in (
            ("baseline", 0, data.START, 0),
            ("driven", data.START + 1, stop, 1.0 if identifiable else math.inf),
            ("recovery", stop + 1, data.STEPS, 0),
        )
    }
    sample_gaps = [
        physical[b]["sim_time_s"] - physical[a]["sim_time_s"] for a, b in pairwise(frames)
    ]
    gap = max(sample_gaps, default=None)
    if complete:
        assert len(physical) == data.STEPS + 1 == len(frames) and 0 < gap <= 0.005
    origin, final = physical[0]["object_geom_position_m"], physical[-1]["object_geom_position_m"]
    raw_names = (
        "started.json",
        "terminal.json",
        "commands.json",
        "fault-events.json",
        "physics.jsonl",
        "actuators.jsonl",
        "frames.jsonl",
        "marker-reference.json",
    )
    return {
        "status": outcome["status"],
        "physics_steps": outcome["steps"],
        "cloud_requests": 0,
        "robot_commands": 0,
        "formal_g3_added": 0,
        "faults": faults,
        "planned_frames": data.STEPS + 1,
        "captured_frames": len(frames),
        "simulated_s": physical[-1]["sim_time_s"],
        "max_sampling_gap_sim_s": gap,
        "capture_wall_s": (outcome["finished_monotonic_ns"] - outcome["started_monotonic_ns"])
        / 1e9,
        "max_frame_wall_s": max(
            (row["capture_end_ns"] - row["capture_begin_ns"]) / 1e9 for row in frames.values()
        ),
        "max_true_frame_to_frame_displacement_m": max(
            (
                math.dist(
                    physical[a]["object_geom_position_m"], physical[b]["object_geom_position_m"]
                )
                for a, b in pairwise(frames)
            ),
            default=None,
        ),
        "net_motion_m": [b - a for a, b in zip(origin, final, strict=True)],
        "driven_y_displacement_m": driven_m,
        "peak_y_speed_m_s": max(abs(row["object_linear_velocity_m_s"][1]) for row in physical),
        "maximum_force_y_n": max(abs(row["force_y_n"]) for row in physical),
        "marker_truth_half_thickness_m": reference["half_thickness_m"],
        "visible_marker_pixels_min": min(
            row["visible_marker_pixels"] for row in measurements.values()
        ),
        "observed_frames_with_corner_instance_disagreement": sum(
            row["status"] == "OBSERVED" and not all(row["supported_corners_and_center"])
            for row in measurements.values()
        ),
        "phases": phases,
        "raw_sha256": {name: bridge.sha(session / name) for name in raw_names},
        "blind_sha256": bridge.sha(blind_receipt),
        "native_realtime_met": (
            (outcome["finished_monotonic_ns"] - outcome["started_monotonic_ns"]) / 1e9
            <= physical[-1]["sim_time_s"]
        ),
    }


def must_refuse(action):
    try:
        action()
    except (ValueError, AssertionError):
        return True
    raise AssertionError("invalid registered motion evidence was accepted")


def controls():
    prior = bridge.read(data.PRIOR / "registration.json")
    frame = data.RGBDObservation.model_validate(
        bridge.read(data.PRIOR / "session/frames/0000.json")
    )
    base = {
        "event": "TARGET_MOTION_STARTED",
        "physics_step": data.START,
        "sim_time_s": data.START * data.DT,
        "mechanism": "external horizontal force with velocity feedback; no pose writes",
    } | data.FAULT
    end = {
        "event": "TARGET_MOTION_FINISHED",
        "physics_step": data.NOMINAL_END,
        "sim_time_s": data.NOMINAL_END * data.DT,
        "reason": "scheduled_end",
    }
    data.fault_checks([base, end], complete=True)
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        stored_bytes = data.write_blind(root, frame)
        expected = data.read_blind(root)
        assert expected == frame
        (root / "truth.json").write_text("{}")
        truth = must_refuse(lambda: data.read_blind(root))
    camera_changed = prior["camera"] | {"calibration_version": "changed"}
    return {
        "roundtrip_original_checksum": expected.checksum_sha256,
        "stored_media_bytes": stored_bytes,
        "changed_speed_refused": must_refuse(
            lambda: data.fault_checks([base | {"speed_m_s": 0.01}, end], complete=True)
        ),
        "changed_direction_refused": must_refuse(
            lambda: data.fault_checks([base | {"direction_y": -1.0}, end], complete=True)
        ),
        "changed_duration_refused": must_refuse(
            lambda: data.fault_checks([base | {"duration_s": 1.0}, end], complete=True)
        ),
        "extra_fault_refused": must_refuse(
            lambda: data.fault_checks([base, end, end], complete=True)
        ),
        "wrong_episode_refused": must_refuse(
            lambda: data.frame_checks(frame, 0, "changed", prior["camera"])
        ),
        "wrong_optical_time_refused": must_refuse(
            lambda: data.frame_checks(frame, 1, frame.episode_id, prior["camera"])
        ),
        "camera_drift_refused": must_refuse(
            lambda: data.frame_checks(frame, 0, frame.episode_id, camera_changed)
        ),
        "truth_leak_refused": truth,
        "absent_or_unknown_stays_in_denominator": coverage_rows(
            0, 2, {1: {"status": "UNKNOWN"}}, {1: {}}
        ),
    }


def main():
    os.umask(0o077)
    data.check_inputs()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("controls", "decode", "score"))
    parser.add_argument("--registration", type=Path)
    parser.add_argument("--blind", type=Path)
    parser.add_argument("--session", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.stage == "controls":
        result = controls()
    elif args.stage == "decode":
        marker = bridge.read(args.registration)["marker"]
        result = blind_decode(args.blind, marker)
    else:
        result = score(args.session, args.registration, args.blind)
    bridge.write(args.out, result)


if __name__ == "__main__":
    main()
