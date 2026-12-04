"""Exactly one synchronized capture per preregistered passive simulation slot."""

from __future__ import annotations

from dataclasses import asdict
import fcntl
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import signal
import sys
import time

import numpy as np


def h(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


def on_timeout(signum, frame):
    raise TimeoutError("preregistered case watchdog")


signal.signal(signal.SIGALRM, on_timeout)
registry, output = map(Path, sys.argv[1:3])
parent_net, expected_manifest = sys.argv[3:]
assert os.readlink("/proc/self/ns/net") != parent_net
assert h(registry / "manifest.json") == expected_manifest
data = json.loads((registry / "manifest.json").read_bytes())
assert len(data["cases"]) == 9 and data["stamp_steps"] == 120
assert data["scope"] == "DEVELOPMENT_PASSIVE_PAIRED_OCCLUSION"
spec = importlib.util.spec_from_file_location("software_egl", "/tools/egl_probe.py")
egl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(egl)

from cloud_edge_robot_arm.research.r593_reset_recipe import load_r593_reset_recipe
from cloud_edge_robot_arm.simulation.config import SimulatorConfig
from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend
from cloud_edge_robot_arm.vision.capture import MuJoCoCaptureSession, save_captured_frame
from cloud_edge_robot_arm.vision.top_grasp import CURRENT_GRASP_PROFILE, matches_calibrated_gripper

recipe = load_r593_reset_recipe()
assert recipe.config_sha256 == data["reset_config_sha256"]
assert recipe.compiled_xml_sha256 == data["runtime_model_sha256"]
assert recipe.camera == data["camera"]
assert data["source_commit"] == "416286920ece20bc7029e36eee42f25cef345a18"
output.mkdir()
rows = []
with Path("/locks/renderer.lock").open("rb") as lock:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    (software,) = [item for item in egl.devices()[0] if item["software"]]
    os.environ["MUJOCO_EGL_DEVICE_ID"] = str(software["ordinal"])
    save(output / "renderer-preflight.json", egl.minimal_context())
    for case in data["cases"]:
        case_dir = output / case["id"]
        case_dir.mkdir()
        case_file = registry / case["compiled_xml"]
        assert h(case_file) == case["compiled_xml_sha256"]
        save(
            case_dir / "claim.json",
            dict(
                id=case["id"],
                manifest_sha256=expected_manifest,
                compiled_xml_sha256=case["compiled_xml_sha256"],
            ),
        )
        backend = MuJoCoPhysicsBackend()
        started = time.monotonic_ns()
        signal.alarm(data["wall_seconds_per_case"])
        try:
            config = SimulatorConfig(
                model_path=str(recipe.model_path),
                physics_dt_s=1 / 240,
                render_rgb=True,
                render_depth=True,
                seed=case["seed"],
                camera_width=320,
                camera_height=240,
                domain_randomization=False,
            )
            backend.initialize(config, model_xml=case_file.read_text())
            model = backend.model_parameter_evidence
            assert model["spec_xml_sha256"] == case["compiled_xml_sha256"]
            assert model["runtime"]["sensor_noise_std_m"] == 0.001
            assert matches_calibrated_gripper(backend._model, CURRENT_GRASP_PROFILE)
            backend.reset(recipe.scenario(case["seed"]))
            initial = backend.current_physics_observation()
            assert initial.physics_step == 0 and initial.object_position_m == recipe.object_xyz
            yaw = recipe.object_yaw_rad
            c, s = math.cos(yaw), math.sin(yaw)
            assert np.allclose(
                initial.object_geom_rotation_row_major,
                [c, -s, 0, s, c, 0, 0, 0, 1],
                atol=1e-9,
                rtol=0,
            )
            backend.step(data["stamp_steps"])
            previous = backend.current_physics_observation()
            with MuJoCoCaptureSession(config, backend=backend) as capture:
                frame = capture.capture_with_instances()
                context = egl.current_fingerprint()
            after = backend.current_physics_observation()
            assert previous == after and after.episode_id == frame.observation.episode_id
            assert after.physics_step == data["stamp_steps"]
            assert len(frame.pass_state_hashes) == 3 and len(set(frame.pass_state_hashes)) == 1
            assert (
                not backend.command_records
                and not backend.fault_records
                and not backend.estop_engaged
            )
            assert frame.observation.calibration_version == recipe.camera["calibration_version"]
            paths = save_captured_frame(frame, case_dir / "original")
            raw = sum(p.stat().st_size for p in paths.values())
            assert raw <= data["max_case_bytes"]
            terminal = dict(
                id=case["id"],
                registered_case=case,
                initial=asdict(initial),
                state=asdict(after),
                renderer=context,
                model=model,
                physics_steps=backend.total_physics_steps,
                shutter_count=1,
                commands=0,
                faults=0,
                files={p.name: h(p) for p in paths.values()},
                bytes=raw,
                frame_checksum_sha256=frame.observation.checksum_sha256,
                capture_interval_ns=[started, time.monotonic_ns()],
            )
        except BaseException as exc:
            save(case_dir / "failure.json", dict(type=type(exc).__name__, reason=str(exc)))
            raise
        finally:
            signal.alarm(0)
            backend.shutdown()
        save(case_dir / "terminal.json", terminal)
        rows.append(
            dict(
                id=case["id"],
                terminal_sha256=h(case_dir / "terminal.json"),
                shutter_count=1,
                physics_steps=terminal["physics_steps"],
            )
        )
        print(case["id"], "finished", flush=True)
save(
    output / "terminal.json",
    dict(
        registered_manifest_sha256=expected_manifest,
        cases=rows,
        formal_slots=0,
        commands=0,
        cloud_requests=0,
        isolated_network=True,
    ),
)
