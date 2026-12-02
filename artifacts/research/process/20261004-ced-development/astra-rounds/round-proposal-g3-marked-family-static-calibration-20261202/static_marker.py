"""Capture and audit a fixed marked/unmarked static RGB-D pair."""

import argparse
import fcntl
import hashlib
import json
import math
import shutil
import sys
from contextlib import ExitStack
from dataclasses import asdict
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
TREE = CACHE / "g3-live-nominal-offline-01/candidate"
OLD = CACHE / "g3-translated-method-development-01/assigned/P"
FROZEN = Path("/tmp/bigsmall-g3-source-IDgFt5")
LOCKS = (
    ROOT / "cache/worktrees/harness-candidate-v10-phase2-20261121"
    "/experiments/results/g1-visibility-pose-repair-20261124/egl.lock",
    HERE.parent.parent / "astra-repair-execution/R07/producer/renderer.lock",
    CACHE / "g3-native-renderer.lock",
)
MARKED = "assets/robots/franka_panda/scene_pose_marker_side_y_plus_75mm_r593.xml"

sys.path[:0] = [str(TREE / "src"), str(TREE)]


def deny_network(event, _args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
        raise PermissionError("no network in the static optics fixture")


sys.addaudithook(deny_network)

from cloud_edge_robot_arm.vision.observations import (  # noqa: E402
    RGBDObservation,
    observation_from_sensor_frame,
)
from cloud_edge_robot_arm.vision.pose_markers import (  # noqa: E402
    PoseMarkerRegistration,
    detect_pose_marker,
)


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, payload):
    with path.open("x") as stream:
        json.dump(payload, stream, sort_keys=True, allow_nan=False)
        stream.write("\n")


def validate_inputs():
    plan = HERE / "plan.json"
    for name, expected in read(plan)["inputs_sha256"].items():
        assert sha(ROOT / name) == expected, name
    return sha(plan)


def registration():
    plan_sha = validate_inputs()
    allocation = read(OLD.with_suffix(".allocation.json"))
    marker = allocation["geometry"]["pose_marker"]
    optical = allocation["geometry"]["camera"]
    assert marker["marker_id"] == 7 and marker["marker_size_m"] == 0.075
    assert optical["width"] == 320 and optical["height"] == 240
    marked = FROZEN / MARKED
    normal = TREE / "assets/robots/franka_panda/scene.xml"
    assert marker["marked_asset_sha256"] == sha(marked)
    reset = [entry for entry in read(OLD / "native/reset-observed.json") if entry["phase"] == "END"]
    [reset] = reset
    [camera] = read(OLD / "native/camera-setup.json")
    assert camera["accepted"] and camera["physics_step"] == reset["physics_step"] == 0
    position = camera["position_m"]
    assert position == [0.4, 0.08, 1.35]
    fovy = math.degrees(2 * math.atan((optical["height"] / 2) / optical["intrinsics"][1]))
    assert math.isclose(fovy, 50.0, abs_tol=1e-12)
    noise = read(OLD / "native/noise-witness.json")
    assert noise["camera_noise_std_m"] == 0.001
    return {
        "scope": "STATIC_DEVELOPMENT_ZERO_STEP_ONLY",
        "plan_sha256": plan_sha,
        "slots": {
            slot: {"path": str(asset), "sha256": sha(asset)}
            for slot, asset in (
                ("P", marked),
                ("N", normal),
            )
        },
        "camera": optical,
        "camera_position_m": position,
        "fovy_deg": 50.0,
        "marker": marker,
        "reset_request": reset["parameters"]["requested"],
        "robot_qpos": reset["result"]["physics_state"]["joint_positions_rad"],
        "finger_qpos_m": reset["result"]["physics_state"]["finger_positions_m"],
        "robot_and_finger_control_reference": reset["result"]["initial_controller_targets"],
        "static_unobserved_arrays_policy": "ZERO_SPEED_DATA_AND_RECORDED_TARGETS",
        "noise_std_m": noise["camera_noise_std_m"],
        "noise_initial_rng_state": noise["retained_rng_before"],
    }


def egl_tools():
    path = HERE.parent / "round-proposal-g4-sol62-grasp-prefix-20261202/egl_probe.py"
    spec = spec_from_file_location("static_marker_egl", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def render(registry, slot, out):
    import mujoco
    import numpy as np

    from cloud_edge_robot_arm.simulation.mujoco.camera import MuJoCoRGBDCamera

    assert registry == registration()
    assert shutil.disk_usage(out.parent).free >= 256 * 1024**2
    assert Path(MuJoCoRGBDCamera.capture_with_instances.__code__.co_filename).is_relative_to(TREE)
    egl = egl_tools()
    render_setup = {
        "expected_slot": slot,
        "job": 0,
        "control_commands": 0,
        "physics_steps": 0,
        "cloud": 0,
    }
    asset = registry["slots"][slot]
    with ExitStack() as locks:
        for lock in LOCKS:
            handle = locks.enter_context(lock.open("rb"))
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        egl.selected_software()
        out.mkdir(mode=0o700)
        write(out / "stage-start.json", render_setup | {"asset": asset})
        model_path = Path(asset["path"])
        assert sha(model_path) == asset["sha256"]
        model = mujoco.MjModel.from_xml_path(str(model_path))
        data = mujoco.MjData(model)
        camera_id = model.camera("rgbd").id
        model.cam_pos[camera_id] = registry["camera_position_m"]
        model.cam_quat[camera_id] = (1, 0, 0, 0)
        model.cam_fovy[camera_id] = registry["fovy_deg"]
        requested = registry["reset_request"]
        for number, qpos in enumerate(registry["robot_qpos"], 1):
            data.qpos[model.joint(f"joint{number}").qposadr[0]] = qpos
        for finger, qpos in zip(("left", "right"), registry["finger_qpos_m"], strict=True):
            data.qpos[model.joint(f"finger_{finger}_joint").qposadr[0]] = qpos
        address = model.body("object").jntadr[0]
        qpos = int(model.jnt_qposadr[address])
        yaw = requested["object_yaw_rad"]
        data.qpos[qpos : qpos + 7] = [
            *[requested["object_pose"][key] for key in "xyz"],
            math.cos(yaw / 2),
            0.0,
            0.0,
            math.sin(yaw / 2),
        ]
        ctrl = registry["robot_and_finger_control_reference"]
        data.qvel[:] = 0.0
        data.act[:] = 0.0
        data.ctrl[:] = [*ctrl["joints_rad"], *ctrl["fingers_m"]]
        assert data.time == 0.0
        mujoco.mj_forward(model, data)
        before = MuJoCoRGBDCamera._physics_state_hash(data)
        camera = MuJoCoRGBDCamera(mujoco, model, width=320, height=240)
        rng = np.random.default_rng()
        rng.bit_generator.state = registry["noise_initial_rng_state"]
        try:
            frame, instances, labels, states = camera.capture_with_instances(
                data,
                rng=rng,
                noise_std_m=registry["noise_std_m"],
                episode_id="g3-standalone-static-" + slot,
            )
            fingerprint = egl.current_fingerprint()
        finally:
            camera.close()
        after = MuJoCoRGBDCamera._physics_state_hash(data)
        assert before == after and states == (before,) * 3 and data.time == 0.0
        observation = observation_from_sensor_frame(frame, source="mujoco_camera")
        optical = registry["camera"]
        assert observation.calibration_version == optical["calibration_version"]
        assert np.allclose(observation.intrinsics, optical["intrinsics"], atol=1e-10, rtol=0)
        assert list(observation.camera_to_world) == optical["camera_to_world"]
        marker_truth = None
        if slot == "P":
            geom = model.geom("pose_marker_outboard_v3_quiet").id
            marker_truth = {
                "center_m": data.geom_xpos[geom].tolist(),
                "rotation": data.geom_xmat[geom].reshape(3, 3).tolist(),
            }
        raw = np.asarray(instances, dtype="<i4").tobytes()
        with (out / "instances.i32").open("xb") as stream:
            stream.write(raw)
        blind = out / "blind"
        blind.mkdir(mode=0o700)
        write(blind / "observation.json", observation.model_dump(mode="json"))
        write(
            out / "reference.json",
            render_setup
            | {
                "receipt_scope": registry["scope"],
                "asset": asset,
                "frame_sha256": sha(blind / "observation.json"),
                "instance_sha256": sha(out / "instances.i32"),
                "instance_labels": labels,
                "marker_truth": marker_truth,
                "qpos": data.qpos.tolist(),
                "qvel": data.qvel.tolist(),
                "ctrl": data.ctrl.tolist(),
                "act": data.act.tolist(),
                "time": float(data.time),
                "state_sha256": before,
                "render_pass_sha256": list(states),
                "renderer": fingerprint["renderer"],
                "mujoco_version": mujoco.__version__,
                "numpy_version": np.__version__,
            },
        )
        assert sum(file.stat().st_size for file in out.rglob("*") if file.is_file()) <= 64 * 1024**2


def run_blind(observation, identity, result):
    import cv2

    frame = RGBDObservation.model_validate(read(observation))
    estimate = detect_pose_marker(frame, PoseMarkerRegistration(**read(identity)))
    payload = asdict(estimate)
    payload["captured_at"] = estimate.captured_at.isoformat()
    write(
        result,
        {
            "observation_sha256": sha(observation),
            "opencv_version": cv2.__version__,
            "estimate": payload,
        },
    )


def score(root, output):
    import numpy as np

    registry = read(root / "registration.json")
    assert registry == registration()
    a, b = [read(root / slot / "reference.json") for slot in ("P", "N")]
    assert all(
        a[field] == b[field] for field in ("qpos", "qvel", "act", "ctrl", "time", "state_sha256")
    )
    outcomes = []
    for ref, slot in zip((a, b), ("P", "N"), strict=True):
        folder = root / slot
        depth = folder / "blind/observation.json"
        decision = read(root / f"blind-{slot}.json")
        assert decision["observation_sha256"] == sha(depth) == ref["frame_sha256"]
        assert sha(folder / "instances.i32") == ref["instance_sha256"]
        assert ref["render_pass_sha256"] == [ref["state_sha256"]] * 3
        assert ref["job"] == ref["control_commands"] == ref["physics_steps"] == ref["cloud"] == 0
        frame = RGBDObservation.model_validate(read(depth))
        estimate = detect_pose_marker(frame, PoseMarkerRegistration(**registry["marker"]))
        observed = asdict(estimate)
        observed["captured_at"] = estimate.captured_at.isoformat()
        assert json.loads(json.dumps(observed)) == decision["estimate"]
        ids = np.frombuffer((folder / "instances.i32").read_bytes(), dtype="<i4")
        marker_ids = [
            int(key)
            for key, value in ref["instance_labels"].items()
            if value.startswith("pose_marker_")
        ]
        coverage = int(np.isin(ids, marker_ids).sum())
        truth = ref["marker_truth"]
        errors = None
        if estimate.status == "OBSERVED" and truth is not None:
            corners = np.array(estimate.ordered_corners_px)
            pixels = [*corners, corners.mean(axis=0)]
            depth_values = np.asarray(frame.depth_values()).reshape(frame.height, frame.width)
            transform = np.asarray(frame.camera_to_world).reshape(4, 4)
            fx, fy, cx, cy = frame.intrinsics
            points = []
            for x, y in pixels:
                u, v = round(x), round(y)
                patch = depth_values[v - 1 : v + 2, u - 1 : u + 2]
                assert patch.shape == (3, 3) and np.isfinite(patch).all() and (patch > 0).all()
                z = float(np.median(patch))
                points.append((transform @ [(x - cx) * z / fx, (y - cy) * z / fy, z, 1])[:3])
            measured = np.asarray(points[:4])
            lengths = np.linalg.norm(np.roll(measured, -1, axis=0) - measured, axis=1)
            midpoint = measured.mean(axis=0)
            _, _, basis = np.linalg.svd(measured - midpoint)
            residual_m = max(abs((point - midpoint) @ basis[-1]) for point in points)
            assert np.allclose(lengths, estimate.measured_edge_lengths_m)
            assert residual_m <= 0.002
            normal = np.asarray(estimate.rotation_marker_to_world).reshape(3, 3)[:, 2]
            ref_normal = np.asarray(truth["rotation"])[:, 2]
            errors = {
                "marker_center_error_m": math.dist(
                    estimate.marker_center_world_m, truth["center_m"]
                ),
                "normal_error_deg": math.degrees(
                    math.acos(float(np.clip(normal @ ref_normal, -1, 1)))
                ),
                "maximum_planar_residual_m": float(residual_m),
                "measured_edge_lengths_m": lengths.tolist(),
                "shortest_projected_edge_px": estimate.measured_min_side_px,
            }
        outcomes.append(
            {
                "slot": slot,
                "status": estimate.status,
                "reason": estimate.reason,
                "observed_ids": estimate.observed_marker_ids,
                "visible_marker_pixels": coverage,
                "geometric_checks": errors,
                "frame_sha256": ref["frame_sha256"],
                "asset_sha256": ref["asset"]["sha256"],
                "calibration_version": frame.calibration_version,
                "formal_g3_added": 0,
                "physics_steps": 0,
                "provider_calls": 0,
            }
        )
    write(
        output,
        {
            "scope": registry["scope"],
            "results": outcomes,
            "positive_and_negative_as_expected": (
                outcomes[0]["status"] == "OBSERVED"
                and outcomes[0]["visible_marker_pixels"] > 0
                and outcomes[1]["status"] == "UNKNOWN"
                and outcomes[1]["visible_marker_pixels"] == 0
            ),
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    prep = sub.add_parser("prereg")
    prep.add_argument("--out", required=True, type=Path)
    acquisition = sub.add_parser("render")
    acquisition.add_argument("--registration", required=True, type=Path)
    acquisition.add_argument("--slot", choices=("P", "N"), required=True)
    acquisition.add_argument("--out", required=True, type=Path)
    blind = sub.add_parser("detect")
    blind.add_argument("--observation", required=True, type=Path)
    blind.add_argument("--marker", required=True, type=Path)
    blind.add_argument("--out", required=True, type=Path)
    scoring = sub.add_parser("score")
    scoring.add_argument("--root", required=True, type=Path)
    scoring.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    if args.mode == "prereg":
        write(args.out, registration())
    elif args.mode == "render":
        render(read(args.registration), args.slot, args.out)
    elif args.mode == "detect":
        run_blind(args.observation, args.marker, args.out)
    else:
        score(args.root, args.out)
