"""Use the Standard-07 software EGL environment against explicit isolated checkouts."""

import argparse
import fcntl
import json
import os
import resource
import subprocess
import sys
import tempfile
import time
from contextlib import ExitStack
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
FROZEN_HARNESS = HERE.parent / "round-proposal-current-5192-full-regression-20261203"
sys.path.insert(0, str(FROZEN_HARNESS))


def write(path, payload):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2, sort_keys=True)
        stream.write("\n")


def inside(args):
    from run_suite import egl_probe, loop

    checkout = Path.cwd()
    sys.path[:0] = [str(checkout / "src"), str(checkout)]
    from cloud_edge_robot_arm.model_control.encrypted_secret_store import _check_ancestor
    from cloud_edge_robot_arm.model_control.secret_store import create_secret_store
    from cloud_edge_robot_arm.vision import request_control

    assert Path(request_control.__file__).is_relative_to(checkout / "src")
    gate = loop.preflight(args.parent_network_namespace)
    vault = Path(os.environ["MODEL_CONTROL_SECRET_DIR"])
    for path in (vault, *vault.parents):
        _check_ancestor(path.lstat())
    assert not create_secret_store(Path(os.environ["MODEL_CONTROL_DB"])).has_secret("offline-wait")
    (software,) = [row for row in egl_probe.devices()[0] if row["software"]]
    os.environ["MUJOCO_EGL_DEVICE_ID"] = str(software["ordinal"])
    sys.addaudithook(loop.restrict_socket)
    write(
        args.output / "environment.json",
        {
            "namespace": gate,
            "software_device": software,
            "context": egl_probe.minimal_context(),
            "request_control": str(request_control.__file__),
            "empty_private_vault": True,
        },
    )
    import pytest

    return pytest.main(
        [
            "-p",
            "no:cacheprovider",
            "-o",
            "faulthandler_timeout=25",
            "--basetemp=/tmp/pytest",
            *args.pytest_args,
        ]
    )


def outside(args):
    from run_suite import LOCKS, environment, mount_args

    args.output.mkdir(mode=0o700)
    scratch = Path(tempfile.mkdtemp(prefix="wait-regression-scratch-"))
    for name in ("vault", "xdg-cache", "xdg-data", "xdg-runtime", "datasets"):
        (scratch / name).mkdir(mode=0o700)
    variables = environment("standard-07", args.output)
    variables["PYTHONPATH"] = "/run/wait-checkout/src:/run/wait-checkout"
    launch = mount_args(args.output, scratch, sorted(os.sched_getaffinity(0)), variables) + [
        "--dir",
        "/run",
        "--ro-bind",
        str(args.checkout),
        "/run/wait-checkout",
        "--chdir",
        "/run/wait-checkout",
        str(ROOT / ".venv/bin/python"),
        "-B",
        "-X",
        "faulthandler",
        str(Path(__file__).resolve()),
        "--inside",
        "--output",
        str(args.output),
        "--parent-network-namespace",
        os.readlink("/proc/self/ns/net"),
        "--",
        *args.pytest_args,
    ]
    write(
        args.output / "start.json",
        {
            "checkout": str(args.checkout),
            "scratch": str(scratch),
            "argv": launch,
            "timeout_seconds": args.timeout,
        },
    )
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    started = time.monotonic()
    with ExitStack() as stack:
        for path in LOCKS:
            fcntl.flock(stack.enter_context(path.open("rb")), fcntl.LOCK_EX | fcntl.LOCK_NB)
        stdout = stack.enter_context((args.output / "stdout").open("xb"))
        stderr = stack.enter_context((args.output / "stderr").open("xb"))
        code = subprocess.run(
            ["timeout", "--signal=TERM", "--kill-after=10s", f"{args.timeout}s", *launch],
            stdout=stdout,
            stderr=stderr,
            check=False,
        ).returncode
    write(args.output / "end.json", {"exit": code, "wall_seconds": time.monotonic() - started})
    return code


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inside", action="store_true")
    parser.add_argument("--checkout", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--timeout", type=int, default=90)
    parser.add_argument("--parent-network-namespace")
    parser.add_argument("pytest_args", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    args.pytest_args = args.pytest_args[1:] if args.pytest_args[:1] == ["--"] else args.pytest_args
    os.umask(0o077)
    raise SystemExit(inside(args) if args.inside else outside(args))
