"""Collect one registered passive run without a job, skill, or cloud request."""

import argparse
import hashlib
import importlib.util
import json
import math
import os
import shutil
import statistics
import sys
import time
from contextlib import ExitStack
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
BRIDGE = HERE.parent / "round-proposal-g3-marked-family-recipe-bridge-20261202/recipe_bridge.py"
RECIPE = CACHE / "g3-marked-family-recipe-bridge-01/recipe.json"
TREE = CACHE / "g3-live-nominal-offline-01/candidate"
STEPS = 1200
DT = 1 / 240
PERIOD_NS = round(DT * 1e9)
FRAME_STEPS = list(range(0, STEPS + 1, 60))
LIMIT = 512 * 1024**2


def load_local(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


bridge = load_local("g3_registered_recipe_bridge", BRIDGE)

from cloud_edge_robot_arm.contracts import Pose  # noqa: E402
from cloud_edge_robot_arm.simulation.config import SimulatorConfig  # noqa: E402
from cloud_edge_robot_arm.simulation.models import PhysicalScenarioConfig  # noqa: E402
from cloud_edge_robot_arm.simulation.mujoco.backend import (  # noqa: E402
    MuJoCoPhysicsBackend,
    PhysicsStepObservation,
)
from cloud_edge_robot_arm.simulation.mujoco.episode_evaluator import (  # noqa: E402
    CompletionCriteria,
    _safety_events,
    sample_physical_observation,
)
from cloud_edge_robot_arm.vision.observations import (  # noqa: E402
    RGBDObservation,
    observation_from_sensor_frame,
)
from cloud_edge_robot_arm.vision.pose_markers import (  # noqa: E402
    PoseMarkerRegistration,
    detect_pose_marker,
)


def expected_registration():
    plan = HERE / "plan.json"
    for path, digest in bridge.read(plan)["inputs_sha256"].items():
        assert bridge.sha(ROOT / path) == digest, path
    assert Path(MuJoCoPhysicsBackend.step.__code__.co_filename).resolve().is_relative_to(TREE)
    recipe = bridge.read(RECIPE)
    bridge.verify_recipe(recipe, bridge.expected_recipe())
    text = bridge.overlay(bridge.MARKED, recipe)
    prior = bridge.read(CACHE / "g3-marked-family-recipe-bridge-01/cold-a.json")
    overlay_sha = hashlib.sha256(text.encode()).hexdigest()
    assert overlay_sha == prior["overlay_model_sha256"][1]
    scenario = {
        "scenario_id": "G3_R593_PASSIVE_YAW_ZERO",
        "seed": 24112501,
        "object_pose": recipe["permitted_overlay"]["object_xyz"],
        "target_region_pose": {"x": 0.2, "y": 0.25, "z": 0.035},
        "object_mass_kg": 0.08,
        "friction_coefficient": 0.8,
    }
    return {
        "schema": "r593.passive-wait.v1",
        "scope": "DEVELOPMENT_PASSIVE_COLLECTION",
        "plan_sha256": bridge.sha(plan),
        "launcher_sha256": bridge.sha(Path(__file__).resolve()),
        "recipe_sha256": bridge.sha(RECIPE),
        "marked_asset_sha256": bridge.sha(bridge.MARKED),
        "compiled_overlay_sha256": overlay_sha,
        "camera": recipe["effective_camera"],
        "marker": recipe["marker"],
        "scenario": scenario,
        "reset_object_yaw_rad": 0,
        "expected_physics_steps": STEPS,
        "physics_dt_s": DT,
        "frame_steps": FRAME_STEPS,
        "external_actions_allowed": 0,
        "provider_calls_allowed": 0,
        "dynamic_bounds": None,
        "execution_admitted": False,
    }, text


def validate(registry, expected):
    if bridge.canonical(registry) != bridge.canonical(expected):
        raise ValueError("registered passive collection input differs")


def write_row(stream, value):
    stream.write(bridge.canonical(value) + b"\n")


def safety(snapshot):
    condition = CompletionCriteria(object_id="object", target_region_id="target_region")
    sample = sample_physical_observation(snapshot, condition)
    events = _safety_events(sample)
    if snapshot.estop_engaged:
        events.add("EMERGENCY_STOP")
    return sorted(events)


def check_steps(physics, controls, terminal):
    if terminal["steps"] + 1 != len(physics) or terminal["steps"] != len(controls):
        raise ValueError("continuous step records missing")
    episode = terminal["episode"]
    for step, row in enumerate(physics):
        if (
            row["physics_step"] != step
            or row["episode_id"] != episode
            or not math.isclose(row["sim_time_s"], step * DT, rel_tol=0, abs_tol=1e-9)
            or row["safety"]
            != safety(
                PhysicsStepObservation(
                    **{
                        key: value
                        for key, value in row.items()
                        if key not in {"safety", "monotonic_ns", "wall_started_ns"}
                    }
                )
            )
        ):
            raise ValueError("physics episode, safety, or time alignment changed")
    previous_begin = None
    for step, control in enumerate(controls, 1):
        row, preceding = physics[step], physics[step - 1]
        if (
            control["physics_step"] != step
            or control["episode_id"] != episode
            or control["sim_time_s"] != preceding["sim_time_s"]
            or control["pre_joint_positions_rad"] != preceding["joint_positions_rad"]
            or control["applied_joint_targets_rad"] != terminal["initial_joint_targets_rad"]
            or not preceding["monotonic_ns"]
            <= row["wall_started_ns"]
            <= control["monotonic_ns"]
            <= row["monotonic_ns"]
        ):
            raise ValueError("actuator does not match the preceding physics state")
        if previous_begin is not None and row["wall_started_ns"] - previous_begin < PERIOD_NS:
            raise ValueError("passive runner caught up with a burst of steps")
        previous_begin = row["wall_started_ns"]
    if terminal["external_commands"] or terminal["faults"] or terminal["provider_calls"]:
        raise ValueError("passive run contains unexpected effects")


def capture_frame(session, step, backend, settings):
    raw = backend.get_sensor_frame()
    observation = observation_from_sensor_frame(raw, source="mujoco_camera")
    camera = settings["camera"]
    assert observation.episode_id == backend._episode_id
    assert observation.sim_time_s == backend.get_sim_time() and backend.total_physics_steps == step
    assert observation.calibration_version == camera["calibration_version"]
    assert list(observation.camera_to_world) == camera["camera_to_world"]
    assert list(observation.intrinsics) == camera["intrinsics"]
    path = session / "frames" / f"{step:04d}.json"
    bridge.write(path, observation.model_dump(mode="json"))
    return {
        "step": step,
        "observation_file": str(path.relative_to(session)),
        "sha256": bridge.sha(path),
        "frame_checksum": observation.checksum_sha256,
        "captured_at": observation.captured_at.isoformat(),
        "observed_monotonic_ns": time.monotonic_ns(),
    }


def read_egl():
    path = HERE.parent / "round-proposal-g4-sol62-grasp-prefix-20261202/egl_probe.py"
    return load_local("g3_passive_egl", path)


def run(session, registry_file):
    expected, xml = expected_registration()
    validate(bridge.read(registry_file), expected)
    assert Path.cwd() == TREE
    assert shutil.disk_usage(session.parent).free >= 1024**3
    assert os.environ.get("MUJOCO_GL") == "egl" and os.environ.get("LIBGL_ALWAYS_SOFTWARE") == "1"
    egl = read_egl()
    with ExitStack() as af:
        for lock in bridge.LOCKS:
            import fcntl

            handle = af.enter_context(lock.open("rb"))
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        egl.selected_software()
        session.mkdir(mode=0o700)
        (session / "frames").mkdir(mode=0o700)
        bridge.write(
            session / "started.json",
            {
                "registration_sha256": bridge.sha(registry_file),
                "created_utc": datetime.now(UTC).isoformat(),
                "launcher_sha256": bridge.sha(Path(__file__).resolve()),
            },
        )
        backend = MuJoCoPhysicsBackend()
        motion, actuator, frames = [], [], []
        status, reason, finish_ns, origin_ns = "INCOMPLETE", None, None, None
        checks = None
        try:
            backend.initialize(
                SimulatorConfig(
                    model_path=str(bridge.MARKED),
                    physics_dt_s=DT,
                    camera_width=320,
                    camera_height=240,
                    render_rgb=True,
                    render_depth=True,
                    domain_randomization=False,
                    seed=expected["scenario"]["seed"],
                ),
                model_xml=xml,
            )
            payload = expected["scenario"] | {
                field: Pose(**expected["scenario"][field])
                for field in ("object_pose", "target_region_pose")
            }
            backend.reset(PhysicalScenarioConfig(**payload))
            first = backend.current_physics_observation()
            assert first.physics_step == 0 and first.sim_time_s == 0.0
            assert first.gripper_open and not backend.command_records and not backend.fault_records
            assert list(first.object_position_m) == [
                expected["scenario"]["object_pose"][axis] for axis in "xyz"
            ]
            assert tuple(first.object_geom_rotation_row_major) == (
                1.0,
                0.0,
                0.0,
                0.0,
                1.0,
                0.0,
                0.0,
                0.0,
                1.0,
            )
            assert backend._sensor_noise_std_m == 0.001
            assert backend._mjspec_xml_sha256 == expected["compiled_overlay_sha256"]
            assert bridge.matches_calibrated_gripper(backend._model, bridge.CURRENT_GRASP_PROFILE)
            checks = egl.current_fingerprint()
            targets = backend._target_positions.tolist()

            def take_body(row):
                motion.append((row, time.monotonic_ns()))

            def take_actuator(row):
                actuator.append((row, time.monotonic_ns()))

            with (
                (session / "physics.jsonl").open("xb") as phys,
                (session / "actuators.jsonl").open("xb") as act,
                (session / "frames.jsonl").open("xb") as frame_log,
                backend.observe_physics_steps(take_body),
                backend.observe_actuator_steps(take_actuator),
            ):
                start_safety = safety(first)
                write_row(
                    phys,
                    asdict(first)
                    | {
                        "monotonic_ns": time.monotonic_ns(),
                        "wall_started_ns": None,
                        "safety": start_safety,
                    },
                )
                if start_safety:
                    raise ValueError("initial hard safety condition")
                frames.append(capture_frame(session, 0, backend, expected))
                write_row(frame_log, frames[-1])
                origin_ns = last_start = time.monotonic_ns()
                for step in range(1, STEPS + 1):
                    target = max(origin_ns + round(step * DT * 1e9), last_start + PERIOD_NS)
                    while (delay := target - time.monotonic_ns()) > 0:
                        time.sleep(delay / 1e9)
                    begin = last_start = time.monotonic_ns()
                    current = backend.step(steps=1)
                    assert current.physics_steps == 1 and backend.total_physics_steps == step
                    assert len(motion) == len(actuator) == step
                    body, stamp = motion[-1]
                    control, control_stamp = actuator[-1]
                    events = safety(body)
                    write_row(
                        phys,
                        asdict(body)
                        | {
                            "monotonic_ns": stamp,
                            "wall_started_ns": begin,
                            "safety": events,
                        },
                    )
                    write_row(act, asdict(control) | {"monotonic_ns": control_stamp})
                    if events:
                        raise ValueError("hard safety event during passive integration")
                    if (
                        backend.command_records
                        or backend.fault_records
                        or list(control.applied_joint_targets_rad) != targets
                    ):
                        raise ValueError("unexpected target, fault, or command")
                    if step in FRAME_STEPS:
                        frames.append(capture_frame(session, step, backend, expected))
                        write_row(frame_log, frames[-1])
                    if (
                        phys.tell()
                        + act.tell()
                        + frame_log.tell()
                        + sum(
                            (session / item["observation_file"]).stat().st_size for item in frames
                        )
                        > LIMIT
                    ):
                        raise ValueError("registered output budget exceeded")
                finish_ns = time.monotonic_ns()
                assert finish_ns - origin_ns >= 5e9 and math.isclose(
                    backend.get_sim_time(), 5.0, abs_tol=1e-9
                )
            status = "DEVELOPMENT_PASSIVE_COLLECTION_COMPLETE"
        except (AssertionError, ValueError, OSError, RuntimeError) as error:
            reason = {"type": type(error).__name__, "message": str(error)}
            status = "INCOMPLETE"
        finally:
            command_records = list(backend.command_records)
            fault_records = list(backend.fault_records)
            last, last_episode, last_sim = (
                backend.total_physics_steps,
                backend._episode_id,
                (backend.get_sim_time() if backend._data is not None else None),
            )
            backend.shutdown()
            bridge.write(session / "commands.json", command_records)
            bridge.write(session / "fault-events.json", fault_records)
            bridge.write(
                session / "terminal.json",
                {
                    "status": status,
                    "reason": reason,
                    "episode": last_episode,
                    "steps": last,
                    "sim_s": last_sim,
                    "origin_ns": origin_ns,
                    "finished_ns": finish_ns,
                    "frames": len(frames),
                    "external_commands": len(command_records),
                    "faults": len(fault_records),
                    "provider_calls": 0,
                    "initial_joint_targets_rad": targets if "targets" in locals() else [],
                    "renderer": checks,
                    "shutdown_complete": True,
                    "record_sha256": {
                        path.relative_to(session).as_posix(): bridge.sha(path)
                        for path in sorted(session.rglob("*"))
                        if path.is_file()
                    },
                },
            )
    return 0 if status == "DEVELOPMENT_PASSIVE_COLLECTION_COMPLETE" else 3


def rows(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def verify(session, registered, output):
    expected, _ = expected_registration()
    validate(bridge.read(registered), expected)
    result = bridge.read(session / "terminal.json")
    for path, digest in result["record_sha256"].items():
        assert bridge.sha(session / path) == digest, path
    assert bridge.read(session / "started.json")["registration_sha256"] == bridge.sha(registered)
    physics = rows(session / "physics.jsonl")
    controls = rows(session / "actuators.jsonl")
    check_steps(physics, controls, result)
    assert not bridge.read(session / "commands.json") and not bridge.read(
        session / "fault-events.json"
    )
    frame_rows = rows(session / "frames.jsonl")
    assert [row["step"] for row in frame_rows] == FRAME_STEPS[: len(frame_rows)]
    estimates = []
    for row in frame_rows:
        path = session / row["observation_file"]
        assert bridge.sha(path) == row["sha256"]
        frame = RGBDObservation.model_validate(bridge.read(path))
        assert frame.episode_id == result["episode"]
        assert frame.checksum_sha256 == row["frame_checksum"]
        assert frame.calibration_version == expected["camera"]["calibration_version"]
        assert list(frame.camera_to_world) == expected["camera"]["camera_to_world"]
        assert list(frame.intrinsics) == expected["camera"]["intrinsics"]
        recorded = physics[row["step"]]
        assert (
            frame.sim_time_s == recorded["sim_time_s"]
            and recorded["monotonic_ns"] <= row["observed_monotonic_ns"]
        )
        estimate = detect_pose_marker(frame, PoseMarkerRegistration(**expected["marker"]))
        estimates.append(
            {"step": row["step"], "status": estimate.status, "reason": estimate.reason}
        )
    complete = result["status"] == "DEVELOPMENT_PASSIVE_COLLECTION_COMPLETE"
    if complete:
        assert result["steps"] == STEPS and len(estimates) == len(FRAME_STEPS)
        assert not any(row["safety"] for row in physics)
        assert result["finished_ns"] - result["origin_ns"] >= 5e9
        assert math.isclose(physics[-1]["sim_time_s"], 5.0, rel_tol=0, abs_tol=1e-9)
    lags = [
        (row["wall_started_ns"] - result["origin_ns"] - round(row["physics_step"] * DT * 1e9)) / 1e6
        for row in physics[1:]
    ]
    assert all(lag >= 0 for lag in lags)
    drift = [
        math.dist(row["object_position_m"], physics[0]["object_position_m"]) for row in physics
    ]
    actuator_delta = max(
        (
            abs(value - controls[0]["control_rad"][axis])
            for row in controls
            for axis, value in enumerate(row["control_rad"])
        ),
        default=0.0,
    )
    bridge.write(
        output,
        {
            "status": result["status"],
            "reason": result["reason"],
            "elapsed_wall_s": (
                (result["finished_ns"] - result["origin_ns"]) / 1e9
                if result["finished_ns"] is not None
                else None
            ),
            "elapsed_sim_s": result["sim_s"],
            "physics_steps": result["steps"],
            "frame_records": estimates,
            "physics_samples": len(physics),
            "actuator_samples": len(controls),
            "lag_ms": {
                "median": statistics.median(lags),
                "p95": sorted(lags)[math.ceil(0.95 * len(lags)) - 1],
                "maximum": max(lags),
            }
            if lags
            else None,
            "last_object_displacement_m": drift[-1],
            "maximum_object_displacement_m": max(drift),
            "maximum_hold_control_change_rad": actuator_delta,
            "hard_safety_events": [
                {"step": row["physics_step"], "events": row["safety"]}
                for row in physics
                if row["safety"]
            ],
            "external_commands": 0,
            "provider_calls": 0,
            "formal_g3_added": 0,
            "dynamic_bounds": None,
            "execution_admitted": False,
            "terminal_sha256": bridge.sha(session / "terminal.json"),
        },
    )


def check():
    registration, _ = expected_registration()
    for key in ("marked_asset_sha256", "execution_admitted", "expected_physics_steps", "camera"):
        bridge.refusal(
            lambda key=key: validate(registration | {key: None}, registration),
            "registered passive collection input differs",
        )
    terminal = {"steps": 2}
    bridge.refusal(lambda: check_steps([{}], [{}], terminal), "continuous step records missing")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("register", "check", "run", "verify"))
    parser.add_argument("--registration", type=Path)
    parser.add_argument("--session", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.mode == "register":
        settings, _ = expected_registration()
        bridge.write(args.out, settings)
    elif args.mode == "check":
        check()
    elif args.mode == "run":
        raise SystemExit(run(args.out, args.registration))
    else:
        verify(args.session, args.registration, args.out)
