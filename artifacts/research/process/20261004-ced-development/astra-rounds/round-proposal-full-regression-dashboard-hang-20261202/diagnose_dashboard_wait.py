"""Capture a bounded trace of the exact dashboard test and its asyncio prerequisites."""

import argparse
import os
import runpy
import signal
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.parent / "round-proposal-current-5191-full-regression-20261202"
RUNNER = runpy.run_path(str(ORIGINAL / "run_current_suite.py"))
ROOT, PRIVATE, PYTHON = (RUNNER[name] for name in ("ROOT", "PRIVATE", "PYTHON"))
read, write, sha, env_for, clock, live_process = (
    RUNNER[name] for name in ("read", "write", "sha", "env_for", "clock", "live_process")
)
DIAG = PRIVATE.with_name("current-5191-full-regression-dashboard-hang-01")
PREREQUISITES = """
import asyncio, socket
from current_suite_audit import deny_external_socket
from ipaddress import ip_address

for addr in ('127.0.0.1', '::1'):
    deny_external_socket('socket.connect', (None, (addr, 1)))
assert not ip_address('192.0.2.1').is_loopback
try:
    deny_external_socket('socket.connect', (None, ('192.0.2.1', 1)))
except PermissionError:
    print('external-simulated-denied', flush=True)
else:
    raise AssertionError('non-local synthetic case was not denied')

thing, peer = socket.socketpair()
with thing, peer:
    thing.settimeout(1)
    peer.settimeout(1)
    try:
        thing.send(b'x')
        assert peer.recv(1) == b'x'
    except OSError as error:
        import sys
        print('socketpair wakeup', error.errno, file=sys.stderr, flush=True)
        raise
    print('socketpair-wakeup', flush=True)

async def main():
    assert await asyncio.wait_for(asyncio.to_thread(lambda: 42), 2) == 42
    print('asyncio-thread-result', flush=True)

asyncio.run(main())
"""


def verify_plan():
    plan = read(HERE / "plan.json")
    assert all(sha(ROOT / path) == digest for path, digest in plan["input_sha256"].items())
    assert RUNNER["git"]("rev-parse", "HEAD").decode().strip() == plan["head"]
    return plan


def bounded_run(argv, directory, env):
    signals = []
    with (
        (directory / "stdout").open("xb") as out,
        (directory / "stderr").open("xb") as err,
        subprocess.Popen(
            argv, cwd=ROOT, env=env, stdout=out, stderr=err, start_new_session=True
        ) as proc,
    ):
        identity = live_process(proc.pid)
        assert identity is not None
        write(
            directory / "start.json",
            clock() | {"pid": proc.pid, "start_tick": identity["start_tick"], "argv": argv},
        )
        try:
            proc.wait(timeout=45)
        except subprocess.TimeoutExpired:
            for sig, wait in ((signal.SIGINT, 10), (signal.SIGTERM, 5), (signal.SIGKILL, 5)):
                live = live_process(proc.pid)
                if live is None or proc.poll() is not None:
                    break
                assert live["start_tick"] == identity["start_tick"]
                os.killpg(proc.pid, sig)
                signals.append(sig.name)
                try:
                    proc.wait(timeout=wait)
                    break
                except subprocess.TimeoutExpired:
                    continue
    write(directory / "terminal.json", clock() | {"exit": proc.returncode, "signals": signals})


def run(mode, label):
    plan = verify_plan()
    directory = DIAG / label
    directory.mkdir(mode=0o700)
    selector = directory / "selectors.txt"
    selector.write_text(plan["first_phase"]["nodeid"] + "\n")
    env = env_for(directory, selector=selector)
    if mode == "outside":
        env["TMPDIR"] = tempfile.mkdtemp(prefix="bigsmall-dashboard-exact-", dir="/tmp")
    env["MUJOCO_EGL_DEVICE_ID"] = str(read(PRIVATE / "egl-preflight/verified.json")["chosen"])
    if mode == "prerequisites":
        argv = [str(PYTHON), "-c", PREREQUISITES]
    else:
        argv = [
            str(PYTHON),
            "-m",
            "pytest",
            "-p",
            "no:cacheprovider",
            "-p",
            "current_suite_audit",
            "-q",
            "-ra",
            "--durations=20",
            "-o",
            "faulthandler_timeout=15",
            "--basetemp",
            str(directory / "tmp"),
            "--junitxml",
            str(directory / "junit.xml"),
            "@" + str(selector),
        ]
    bounded_run(argv, directory, env)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("inside", "outside", "prerequisites"))
    parser.add_argument("label")
    args = parser.parse_args()
    assert Path(args.label).name == args.label
    run(args.mode, args.label)
