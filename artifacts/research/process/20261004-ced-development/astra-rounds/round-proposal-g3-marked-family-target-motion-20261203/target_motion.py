"""Collect synchronized RGB-D during one bounded MuJoCo target disturbance."""

import argparse
import fcntl
import hashlib
import os
import shutil
import sys
import time
import zlib
from contextlib import ExitStack
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import motion_inputs as data  # noqa: E402
import mujoco  # noqa: E402
from motion_inputs import bridge, np, passive  # noqa: E402

from cloud_edge_robot_arm.simulation.models import PhysicalFault, PhysicalFaultType  # noqa: E402
from cloud_edge_robot_arm.simulation.mujoco.camera import MuJoCoRGBDCamera  # noqa: E402
from cloud_edge_robot_arm.vision.capture import MuJoCoCaptureSession  # noqa: E402


def sweep(xml, prior, camera):
    """Check the registered sweep in a separate zero-integration model."""
    model = mujoco.MjModel.from_xml_string(xml)
    probe = mujoco.MjData(model)
    joint = model.joint("object_free")
    offset = int(joint.qposadr[0])
    assert offset == 9
    probe.qpos[:offset] = prior["joint_positions_rad"] + prior["finger_positions_m"]
    probe.qpos[offset : offset + 7] = [*prior["object_position_m"], 1, 0, 0, 0]
    target = model.geom("object_geom")
    marker = model.geom(data.MARKER_GEOM)
    table = model.geom("table")
    obstacles = [
        geom
        for geom in range(model.ngeom)
        if geom not in (target.id, table.id)
        and (
            int(target.contype[0]) & int(model.geom_conaffinity[geom])
            or int(target.conaffinity[0]) & int(model.geom_contype[geom])
        )
    ]
    assert obstacles
    world_to_camera = np.linalg.inv(np.asarray(camera["camera_to_world"]).reshape(4, 4))
    fx, fy, cx, cy = camera["intrinsics"]
    minimum = 0.3
    optical_margin = min(camera["width"], camera["height"])
    table_margin = 1.0
    closest = None
    for displacement in np.linspace(0, data.DISTANCE, 19):
        probe.qpos[offset + 1] = prior["object_position_m"][1] + displacement
        mujoco.mj_forward(model, probe)
        for obstacle in obstacles:
            separation = mujoco.mj_geomDistance(model, probe, target.id, obstacle, 0.3, None)
            if separation < minimum:
                minimum = separation
                closest = model.geom(obstacle).name
        center, half = probe.geom_xpos[target.id], model.geom_size[target.id]
        margin = model.geom_size[table.id, :2] - abs(center[:2] - probe.geom_xpos[table.id, :2])
        table_margin = min(table_margin, float(min(margin - half[:2])))
        for geom in (target, marker):
            center, half = probe.geom_xpos[geom.id], model.geom_size[geom.id]
            rotation = probe.geom_xmat[geom.id].reshape(3, 3)
            for signs in ((a, b, c) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)):
                point = center + rotation @ (half * signs)
                x, y, z, _ = world_to_camera @ [*point, 1.0]
                if z <= 0:
                    raise ValueError("swept target moves behind the camera")
                u, v = fx * x / z + cx, fy * y / z + cy
                optical_margin = min(
                    optical_margin, u, v, camera["width"] - u, camera["height"] - v
                )
    # A half-grid displacement is the worst unsampled translation between probes.
    unsampled = data.DISTANCE / 36
    if min(minimum - unsampled, table_margin - unsampled) <= 0.012 or optical_margin <= 8:
        raise ValueError("registered physical or optical clearance is insufficient")
    return {
        "steps": 0,
        "grid_count": 19,
        "translation_m": data.DISTANCE,
        "nearest_non_table_collision_geom": closest,
        "grid_clearance_m": minimum,
        "between_grid_translation_allowance_m": unsampled,
        "table_clearance_m": table_margin,
        "in_image_edge_clearance_px": optical_margin,
    }


def registration():
    data.check_inputs()
    prior_registration, prior = data.previous_step_zero()
    original, xml = passive.expected_registration()
    passive.validate(prior_registration, original)
    raw = data.PRIOR / "session/frames/0000.json"
    observation = data.RGBDObservation.model_validate(bridge.read(raw))
    # Bound PNG variability conservatively and budget the instance plane at its raw size.
    estimate = (
        len(observation.valid_mask_bytes()) + observation.width * observation.height * 8 + 40 * 1024
    ) * (data.STEPS + 1) + 12 * 1024**2
    assert estimate < data.MAX_BYTES
    limits = sweep(xml, prior, original["camera"])
    source_files = [
        Path(__file__).resolve(),
        data.HERE / "motion_inputs.py",
        data.HERE / "score_motion.py",
    ]
    sources = {path.name: bridge.sha(path) for path in source_files}
    return {
        "schema": "r593.target-motion.v1",
        "scope": "DEVELOPMENT_NATIVE_TARGET_MOTION",
        "assignment": "g3-r593-target-motion-24120301",
        "group": "g3-r593-target-motion-development",
        "excluded_ancestors": ["G3_R593_PASSIVE_YAW_ZERO", "r593-full-horizon-4807"],
        "plan_sha256": bridge.sha(data.HERE / "plan.json"),
        "sources": sources,
        "runtime": {
            "mujoco": mujoco.__version__,
            "numpy": np.__version__,
            "python": sys.version.split()[0],
            "capture_sha256": bridge.sha(
                Path(sys.modules[MuJoCoCaptureSession.__module__].__file__)
            ),
        },
        "scenario": original["scenario"]
        | {
            "scenario_id": "G3_R593_TARGET_MOTION_YAW_ZERO",
            "seed": data.SEED,
        },
        "camera": original["camera"],
        "marker": original["marker"],
        "compiled_overlay_sha256": original["compiled_overlay_sha256"],
        "marker_reference_geom": data.MARKER_GEOM,
        "original_reset_sha256": bridge.sha(data.PRIOR / "session/physics.jsonl"),
        "resets": 1,
        "dt": data.DT,
        "expected_steps": data.STEPS,
        "expected_frames": data.STEPS + 1,
        "fault": data.FAULT,
        "inject_after_frame": data.START,
        "nominal_clear_after_frame": data.NOMINAL_END,
        "sweep": limits,
        "estimated_upper_bytes": estimate,
        "max_bytes": data.MAX_BYTES,
        "wall_cap_s": 120,
        "execution_admitted": False,
    }, xml


def save_frame(session, capture, backend, step, registry, current):
    begins = time.monotonic_ns()
    captured = capture.capture_with_instances()
    capture_end = time.monotonic_ns()
    state = backend._data
    observation = captured.observation
    data.frame_checks(observation, step, backend._episode_id, registry["camera"])
    state_sha = MuJoCoRGBDCamera._physics_state_hash(state)
    assert captured.physics_state_hash == state_sha == current["state_sha256"]
    assert list(captured.pass_state_hashes) == [state_sha] * 3
    name = f"{step:04d}"
    target = session / "blind" / name
    target.mkdir(mode=0o700)
    size = data.write_blind(target, observation)
    raw_instances = np.asarray(captured.instance_ids, dtype="<i4").tobytes()
    ids_file = session / "instances" / (name + ".z")
    with ids_file.open("xb") as file:
        size += file.write(zlib.compress(raw_instances, level=1))
    return {
        "step": step,
        "capture_begin_ns": begins,
        "capture_end_ns": capture_end,
        "captured_at": observation.captured_at.isoformat(),
        "checksum_sha256": observation.checksum_sha256,
        "state_sha256": state_sha,
        "pass_state_sha256": list(captured.pass_state_hashes),
        "files_sha256": {item.name: bridge.sha(item) for item in sorted(target.iterdir())},
        "instances_sha256": bridge.sha(ids_file),
        "restored_instances_sha256": hashlib.sha256(raw_instances).hexdigest(),
        "instance_labels": captured.instance_labels,
        "data_bytes": size,
    }


def physical_row(backend, physical, begins, stamp):
    state = backend._data
    model = backend._model
    marker = model.geom(data.MARKER_GEOM)
    joint = model.joint("object_free")
    object_dof = int(joint.dofadr[0])
    object_position = int(joint.qposadr[0])
    return asdict(physical) | {
        "begin_ns": begins,
        "observed_ns": stamp,
        "hard_safety": passive.safety(physical),
        "qpos_object_y": float(state.qpos[object_position + 1]),
        "force_y_n": float(state.qfrc_applied[object_dof + 1]),
        "marker_center_m": state.geom_xpos[marker.id].tolist(),
        "marker_rotation": state.geom_xmat[marker.id].tolist(),
        "state_sha256": MuJoCoRGBDCamera._physics_state_hash(state),
        "camera_state": data.state_data(backend),
    }


def check_clearance(row, center):
    x, y, z = row["object_geom_position_m"]
    if (
        row["hard_safety"]
        or abs(x - center[0]) > 0.008
        or not center[1] - 0.004 <= y <= center[1] + data.DISTANCE
        or abs(z - center[2]) > 0.006
        or abs(row["object_bottom_z_m"] - row["table_top_m"]) > 0.007
        or any(
            "object_geom" in pair and any("finger" in item for item in pair)
            for pair in row["contact_pairs"]
        )
        or not -2 <= row["force_y_n"] <= 2
    ):
        raise ValueError("physical observation left the registered safe target corridor")


def collect(backend, capture, session, settings, outcome, deadline):
    with ExitStack() as stack:
        buffers = {
            name: stack.enter_context((session / f"{name}.jsonl").open("xb"))
            for name in ("physics", "actuators", "frames")
        }
        physics, actuators = [], []
        stack.enter_context(backend.observe_physics_steps(lambda row: physics.append(row)))
        stack.enter_context(backend.observe_actuator_steps(lambda row: actuators.append(row)))
        targets = backend._target_positions.tolist()
        outcome["initial_joint_targets"] = targets
        first = backend.current_physics_observation()
        center = [settings["scenario"]["object_pose"][axis] for axis in "xyz"]
        assert first.physics_step == 0 and list(first.object_position_m) == center
        _, prior_reset = data.previous_step_zero()
        assert list(first.joint_positions_rad) == prior_reset["joint_positions_rad"]
        assert list(first.finger_positions_m) == prior_reset["finger_positions_m"]
        prior = None
        outcome["started_monotonic_ns"] = time.monotonic_ns()
        for step in range(data.STEPS + 1):
            begins = time.monotonic_ns()
            if begins >= deadline:
                raise TimeoutError("registered wall deadline reached")
            measured = first
            if step:
                result = backend.step(1)
                assert result.physics_steps == 1 and backend.total_physics_steps == step
                assert len(physics) == len(actuators) == step
                measured = physics[-1]
                control = asdict(actuators[-1])
                assert control["physics_step"] == step and prior is not None
                assert list(control["applied_joint_targets_rad"]) == targets
                assert list(control["pre_joint_positions_rad"]) == prior["joint_positions_rad"]
                passive.write_row(buffers["actuators"], control)
                outcome["cached_step_frames"] += 1
            current = physical_row(backend, measured, begins, time.monotonic_ns())
            passive.write_row(buffers["physics"], current)
            check_clearance(current, center)
            assert measured.physics_step == step and not backend.command_records
            data.fault_checks(backend.fault_records, complete=False)
            secured = save_frame(session, capture, backend, step, settings, current)
            passive.write_row(buffers["frames"], secured)
            outcome["frames"] += 1
            outcome["bytes"] += secured["data_bytes"]
            if (
                outcome["bytes"] + sum(stream.tell() for stream in buffers.values())
                > data.MAX_BYTES
            ):
                raise ValueError("actual motion capture exceeded its declared storage budget")
            if step == data.START:
                before = state_hash(backend)
                backend.inject_fault(
                    PhysicalFault(PhysicalFaultType.TARGET_MOTION, dict(data.FAULT))
                )
                assert before == state_hash(backend)
                data.fault_checks(backend.fault_records, complete=False)
            prior = current
        data.fault_checks(backend.fault_records, complete=True)


def state_hash(backend):
    return MuJoCoRGBDCamera._physics_state_hash(backend._data)


def execute(session, registry_file):
    settings, xml = registration()
    assert bridge.read(registry_file) == settings
    assert Path.cwd() == data.TREE and shutil.disk_usage(session.parent).free >= 1024**3
    assert os.environ["MUJOCO_GL"] == "egl" and os.environ["LIBGL_ALWAYS_SOFTWARE"] == "1"
    egl = passive.read_egl()
    with ExitStack() as locks:
        for path in bridge.LOCKS:
            stream = locks.enter_context(path.open("rb"))
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        egl.selected_software()
        session.mkdir(mode=0o700)
        for name in ("blind", "instances"):
            (session / name).mkdir(mode=0o700)
        bridge.write(
            session / "started.json",
            {
                "registered_sha256": bridge.sha(registry_file),
                "utc": datetime.now(UTC).isoformat(),
                "launch_monotonic_ns": time.monotonic_ns(),
            },
        )
        outcome = {
            "status": "INCOMPLETE",
            "frames": 0,
            "bytes": 0,
            "cached_step_frames": 0,
            "cloud_requests": 0,
        }
        engine = passive.MuJoCoPhysicsBackend()
        try:
            deadline = time.monotonic_ns() + 113_000_000_000
            config = passive.SimulatorConfig(
                model_path=str(bridge.MARKED),
                physics_dt_s=data.DT,
                camera_width=320,
                camera_height=240,
                render_rgb=True,
                render_depth=True,
                domain_randomization=False,
                seed=data.SEED,
            )
            engine.initialize(config, model_xml=xml)
            scenario = settings["scenario"]
            engine.reset(
                passive.PhysicalScenarioConfig(
                    **(
                        scenario
                        | {
                            name: passive.Pose(**scenario[name])
                            for name in ("object_pose", "target_region_pose")
                        }
                    )
                )
            )
            assert engine._sensor_noise_std_m == 0.001
            assert engine._mjspec_xml_sha256 == settings["compiled_overlay_sha256"]
            assert not engine.command_records and not engine.fault_records
            assert bridge.matches_calibrated_gripper(engine._model, bridge.CURRENT_GRASP_PROFILE)
            bridge.write(session / "egl.json", egl.current_fingerprint())
            marker = engine._model.geom(data.MARKER_GEOM)
            cube = engine._model.geom("object_geom")
            bridge.write(
                session / "marker-reference.json",
                {
                    "definition": "quiet-geom-origin",
                    "origin_from_object_geom_m": (marker.pos - cube.pos).tolist(),
                    "asset_geom_quaternion": marker.quat.tolist(),
                    "cube_geom_quaternion": cube.quat.tolist(),
                    "half_thickness_m": float(marker.size[2]),
                    "marker_geom": data.MARKER_GEOM,
                },
            )
            with MuJoCoCaptureSession(config, backend=engine) as capture:
                collect(engine, capture, session, settings, outcome, deadline)
            outcome["status"] = "NATIVE_COMPLETE"
        except Exception as error:
            outcome["failure"] = {"type": type(error).__name__, "message": str(error)}
            raise
        finally:
            outcome["finished_monotonic_ns"] = time.monotonic_ns()
            outcome["steps"] = engine.total_physics_steps
            outcome["external_commands"] = len(engine.command_records)
            bridge.write(session / "commands.json", engine.command_records)
            bridge.write(session / "fault-events.json", engine.fault_records)
            bridge.write(session / "terminal.json", outcome)
            engine.shutdown()
    print(outcome)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("register", "run"))
    parser.add_argument("--registration", type=Path, required=True)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.stage == "register":
        registry, _xml = registration()
        bridge.write(args.registration, registry)
        print(registry["sweep"])
    else:
        execute(args.out, args.registration)


if __name__ == "__main__":
    main()
