"""Admit a measured llvmpipe context before running the frozen loopback regression."""

import argparse
import fcntl
import json
import os
import resource
import subprocess
import sys
from contextlib import ExitStack
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE.parent / "round-proposal-rgbd-vector-mask-loopback-regression-20261203"),
    str(HERE.parent / "round-proposal-g4-sol62-grasp-prefix-20261202"),
]
import egl_probe  # noqa: E402
import run_loopback as loop  # noqa: E402

LOCKS = (
    loop.ROOT
    / "cache/worktrees/harness-candidate-v10-phase2-20261121/experiments/results"
    / "g1-visibility-pose-repair-20261124/egl.lock",
    HERE.parent.parent / "astra-repair-execution/R07/producer/renderer.lock",
    loop.CACHE.parent / "g3-native-renderer.lock",
)


def camera(out):
    from cloud_edge_robot_arm.simulation.config import SimulatorConfig
    from cloud_edge_robot_arm.vision import observations
    from cloud_edge_robot_arm.vision.capture import MuJoCoCaptureSession

    sys.addaudithook(loop.restrict_socket)
    assert Path.cwd() == loop.ROOT
    assert resource.getrlimit(resource.RLIMIT_CORE) == (0, 0)
    assert Path(observations.__file__).resolve() == loop.ROOT / loop.OBSERVATIONS
    config = SimulatorConfig(
        camera_width=320,
        camera_height=240,
        render_rgb=True,
        render_depth=True,
        domain_randomization=False,
        seed=0,
    )
    assert Path(config.model_path).resolve() == loop.ROOT / "assets/robots/franka_panda/scene.xml"
    with ExitStack() as stack:
        for path in LOCKS:
            lock = stack.enter_context(path.open("rb"))
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        session = stack.enter_context(MuJoCoCaptureSession(config))
        ctx = egl_probe.current_fingerprint()
        frame = session.capture_with_instances()
        assert ctx == egl_probe.current_fingerprint()
        observation = frame.observation
        assert (observation.width, observation.height) == (320, 240)
        assert tuple(frame.pass_state_hashes) == (frame.physics_state_hash,) * 3
        assert len(frame.instance_ids) == 320 * 240 and frame.instance_labels
        assert observation.sim_time_s == session._backend.total_physics_steps == 0
        assert not session._backend.command_records
    loop.write(
        out,
        {
            "renderer": ctx,
            "three_passes_same_state": True,
            "frame_sha256": observation.checksum_sha256,
            "observations_sha256": loop.sha(Path(observations.__file__)),
            "steps": 0,
            "commands": 0,
            "cloud_requests": 0,
            "core_limit": [0, 0],
            "network_namespace": os.readlink("/proc/self/ns/net"),
        },
    )


def recorded(directory, label, argv, env, timeout):
    loop.write(
        directory / f"{label}.start.json",
        {
            "argv": argv,
            "network_namespace": os.readlink("/proc/self/ns/net"),
            "environment": env,
            "core_limit": [0, 0],
        },
    )
    with (
        (directory / f"{label}.stdout").open("xb") as out,
        (directory / f"{label}.stderr").open("xb") as err,
    ):
        result = subprocess.run(
            ["/usr/bin/timeout", "--kill-after=10s", str(timeout), *argv],
            stdout=out,
            stderr=err,
            env=env,
            check=False,
        )
    loop.write(directory / f"{label}.terminal.json", {"exit": result.returncode})
    if result.returncode:
        print(f"{label} exited {result.returncode}", file=sys.stderr)
        raise SystemExit(1)


def main():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent-namespace")
    parser.add_argument("--scratch", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--camera", action="store_true")
    args = parser.parse_args()
    if args.camera:
        return camera(args.out)
    assert set(os.environ) == {
        "PATH",
        "LC_ALL",
        "TMPDIR",
        "MUJOCO_GL",
        "LIBGL_ALWAYS_SOFTWARE",
        "BIGSMALL_VLM_ALLOW_PAID_CALL",
        "PYTHONDONTWRITEBYTECODE",
    }
    assert (
        os.environ["BIGSMALL_VLM_ALLOW_PAID_CALL"] == "false"
        and os.environ["LIBGL_ALWAYS_SOFTWARE"] == "1"
    )
    assert os.environ["MUJOCO_GL"] == "egl" and Path.cwd() == loop.ROOT
    assert Path(os.environ["TMPDIR"]) == args.scratch
    plan = json.loads((HERE / "plan.json").read_bytes())
    assert all(
        loop.sha(loop.ROOT / path) == digest for path, digest in plan["inputs_sha256"].items()
    )
    args.out.mkdir(mode=0o700)
    loop.write(args.out / "preflight.json", loop.preflight(args.parent_namespace))
    env = dict(os.environ)
    recorded(
        args.out,
        "inventory",
        [sys.executable, "-I", "-B", egl_probe.__file__, "enumerate"],
        env,
        20,
    )
    inventory = json.loads((args.out / "inventory.stdout").read_bytes())["devices"]
    (software,) = [
        row
        for row in inventory
        if row["software"]
        and row["drm_device"] is None
        and "EGL_MESA_device_software" in row["extensions"]
    ]
    env["MUJOCO_EGL_DEVICE_ID"] = str(software["ordinal"])
    recorded(
        args.out, "context", [sys.executable, "-I", "-B", egl_probe.__file__, "context"], env, 20
    )
    recorded(
        args.out,
        "camera",
        [
            sys.executable,
            "-B",
            str(Path(__file__)),
            "--camera",
            "--out",
            str(args.out / "camera.json"),
        ],
        env,
        30,
    )
    context = json.loads((args.out / "context.stdout").read_bytes())
    frame = json.loads((args.out / "camera.json").read_bytes())
    assert context["device"] == frame["renderer"]["device"] == software
    for key in ("renderer", "gl_vendor", "gl_version", "egl_vendor", "egl_version"):
        assert context[key] == frame["renderer"][key], key
    os.environ["MUJOCO_EGL_DEVICE_ID"] = env["MUJOCO_EGL_DEVICE_ID"]
    exact = ["tests/test_rgbd_capture_session.py::test_render_passes_share_frozen_state"]
    result = loop.run_pytest(args.out / "first-camera-test", exact, exact, args.scratch, 45)
    if result:
        return result
    argv = [
        sys.executable,
        "-B",
        loop.__file__,
        "--parent-namespace",
        args.parent_namespace,
        "--scratch",
        str(args.scratch),
        "--out",
        str(args.out / "regression"),
    ]
    recorded(args.out, "regression", argv, env, 380)


if __name__ == "__main__":
    raise SystemExit(main())
