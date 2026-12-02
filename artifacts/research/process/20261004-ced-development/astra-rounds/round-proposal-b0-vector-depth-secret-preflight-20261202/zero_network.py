"""Run the fixed Sol role preflight or a reset capture with all socket access denied."""

import argparse
import fcntl
import json
import os
import runpy
import sys
from contextlib import ExitStack
from pathlib import Path


def deny(event, args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
        raise PermissionError("network prohibited in this preflight")


def rejected_events():
    for event in ("socket.connect", "socket.getaddrinfo", "socket.sendto"):
        try:
            sys.audit(event)
        except PermissionError:
            continue
        raise AssertionError(event)


def capture_reset(launcher):
    sys.path.insert(0, str(launcher.parent))
    from run_vector_nominal import CONFIG, HERE, LOCKS, TREE, digest, load_local, probe

    from cloud_edge_robot_arm.simulation.config import SimulatorConfig
    from cloud_edge_robot_arm.vision import capture

    assert Path.cwd() == TREE
    assert probe.ROOT == TREE and Path(capture.__file__).resolve().is_relative_to(TREE)
    config = probe.read_role_config(CONFIG)
    simulator = SimulatorConfig(
        camera_width=320,
        camera_height=240,
        render_rgb=True,
        render_depth=True,
        domain_randomization=False,
        seed=config["probe"]["seed"],
    )
    model = Path(simulator.model_path).resolve(strict=True)
    assert model.is_relative_to(TREE)
    assert os.environ["MUJOCO_GL"] == "egl" and os.environ["LIBGL_ALWAYS_SOFTWARE"] == "1"
    egl = load_local(
        "zero_network_egl",
        HERE.parent / "round-proposal-g4-sol62-grasp-prefix-20261202/egl_probe.py",
    )
    egl.selected_software()
    with ExitStack() as stack:
        for lock in LOCKS:
            handle = stack.enter_context(lock.open("rb"))
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        session = stack.enter_context(capture.MuJoCoCaptureSession(simulator))
        assert session._backend.total_physics_steps == 0 and not session._backend.command_records
        frame = session.capture_with_instances()
        assert session._backend.total_physics_steps == 0 and not session._backend.command_records
        assert len(frame.pass_state_hashes) == 3 and set(frame.pass_state_hashes) == {
            frame.physics_state_hash
        }
        obs = frame.observation
        assert obs.source == "mujoco_camera" and obs.scene_id == config["probe"]["scenario_id"]
        assert (obs.width, obs.height) == (320, 240)
        assert obs.checksum_sha256
        assert frame.instance_labels and len(frame.instance_ids) == obs.width * obs.height
        assert obs.rgb_png_base64 and obs.depth_float32_base64
        fingerprint = egl.current_fingerprint()
        print(
            json.dumps(
                {
                    "scene": obs.scene_id,
                    "seed": simulator.seed,
                    "source": obs.source,
                    "width": obs.width,
                    "height": obs.height,
                    "frame_sha256": obs.checksum_sha256,
                    "synchronized_passes": len(frame.pass_state_hashes),
                    "renderer": fingerprint["renderer"],
                    "software_ordinal": fingerprint["device"]["ordinal"],
                    "model_sha256": digest(model),
                    "physics_steps": 0,
                    "commands": 0,
                    "cloud_requests": 0,
                },
                sort_keys=True,
            )
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("deny-test", "vault", "asset"))
    parser.add_argument("launcher", nargs="?", type=Path)
    options = parser.parse_args()
    sys.addaudithook(deny)
    if options.mode == "deny-test":
        rejected_events()
    elif options.mode == "vault":
        sys.argv = [str(options.launcher), "--preflight"]
        runpy.run_path(str(options.launcher), run_name="__main__")
    else:
        capture_reset(options.launcher)
