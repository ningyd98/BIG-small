"""Resume the frozen Python campaign in an OS namespace with working local sockets."""

import fcntl
import json
import os
import runpy
import shutil
import socket
import subprocess
from contextlib import ExitStack
from pathlib import Path

HERE = Path(__file__).resolve().parent
VAULT = runpy.run_path(str(HERE / "verify_vault.py"))
RUNNER = VAULT["RUNNER"]
ROOT, ORIGINAL, PYTHON, EGL, LOCKS = (
    RUNNER[key] for key in ("ROOT", "PRIVATE", "PYTHON", "EGL", "LOCKS")
)
read, write, sha, env_for, inventory, run_recorded, clock, live_process = (
    RUNNER[key]
    for key in (
        "read",
        "write",
        "sha",
        "env_for",
        "inventory",
        "run_recorded",
        "clock",
        "live_process",
    )
)
SUCCESSOR = ORIGINAL.with_name("current-5191-full-regression-offline-successor-01")
TEMP_SUCCESSOR = ORIGINAL.with_name("current-5191-full-regression-audit-temp-01")
STOP = ORIGINAL.with_name("current-5191-full-regression-dashboard-hang-01") / "original-stop-01"
PROOF = VAULT["VAULT_RUN"] / "trusted-root-01"


def test_environment(directory, *, selector=None):
    env = env_for(directory, selector=selector)
    path = VAULT["private_test_root"](env)
    env["XDG_DATA_HOME"] = str(path / "xdg-data")
    sender, receiver = socket.socketpair()
    with sender, receiver:
        sender.settimeout(1)
        receiver.settimeout(1)
        assert sender.send(b"v") == 1 and receiver.recv(1) == b"v"
    return env, path


def run():
    VAULT["verify_inputs"]()
    VAULT["isolated_namespace"]()
    assert read(PROOF / "exact/terminal.json")["exit"] == 0
    assert read(PROOF / "module/terminal.json")["exit"] == 0
    assert read(TEMP_SUCCESSOR / "standard-01/terminal.json")["exit"] == 0
    assert read(STOP / "terminal.json")["events"][-1].startswith("verified supervisor terminated")
    manifest = read(ORIGINAL / "manifest.json")
    assert (
        sha(ORIGINAL / "nodeids.txt")
        == read(HERE.parent / "round-proposal-current-5191-full-regression-20261202/plan.json")[
            "ordered_nodeid_sha256"
        ]
    )
    assert inventory() == manifest["file_inventory"]
    completed = {"fixture-order", "standard-01"}
    slots = [slot for slot in manifest["slots"] if slot["label"] not in completed]
    assert len(slots) == 30 and sum(slot["count"] for slot in slots) == 4981
    SUCCESSOR.mkdir(mode=0o700)
    egl_root = SUCCESSOR / "egl-preflight"
    egl_root.mkdir(mode=0o700)
    with ExitStack() as resources:
        for lock in LOCKS:
            stream = resources.enter_context(lock.open("rb"))
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        env, _ = test_environment(egl_root)
        devices = json.loads(
            subprocess.check_output([str(PYTHON), "-I", "-B", str(EGL), "enumerate"], env=env)
        )
        [device] = [row["ordinal"] for row in devices["devices"] if row["software"]]
        env["MUJOCO_EGL_DEVICE_ID"] = str(device)
        context = json.loads(
            subprocess.check_output([str(PYTHON), "-I", "-B", str(EGL), "context"], env=env)
        )
        assert "llvmpipe" in context["renderer"].lower() and "mesa" in context["gl_vendor"].lower()
        write(
            egl_root / "verified.json", {"devices": devices, "context": context, "chosen": device}
        )
        write(
            SUCCESSOR / "supervisor.json",
            clock()
            | {
                "pid": os.getpid(),
                "process": live_process(os.getpid()),
                "original_manifest_sha256": sha(ORIGINAL / "manifest.json"),
                "vault_proof_sha256": sha(PROOF / "module/junit.xml"),
                "source_head": manifest["head"],
                "shards": [slot["label"] for slot in slots],
                "only_loopback": True,
                "program_sha256": sha(Path(__file__).resolve()),
            },
        )
        statuses = {}
        for slot in slots:
            label = slot["label"]
            if min(shutil.disk_usage("/tmp").free, shutil.disk_usage(ROOT).free) < 10 * 1024**3:
                break
            target = SUCCESSOR / label
            target.mkdir(mode=0o700)
            selector = target / "selectors.txt"
            selector.write_bytes((ORIGINAL / label / "selectors.txt").read_bytes())
            assert sha(selector) == slot["sha256"] and inventory() == manifest["file_inventory"]
            env, private_root = test_environment(target, selector=selector)
            env["MUJOCO_EGL_DEVICE_ID"] = str(device)
            base = private_root / "pytest"
            write(target / "isolation.json", {"pytest_temp": str(base), "only_loopback": True})
            cmd = [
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
                "--basetemp",
                str(base),
                "--junitxml",
                str(target / "junit.xml"),
                "@" + str(selector),
            ]
            if not label.startswith("utc-"):
                cmd[3:3] = ["-o", "faulthandler_timeout=120"]
            print(f"running {label} ({slot['count']})", flush=True)
            statuses[label] = run_recorded(cmd, target, env, stop_at_low_disk=True)
            assert inventory() == manifest["file_inventory"]
            print(f"{label} exit {statuses[label]}", flush=True)
        write(
            SUCCESSOR / "suite-terminal.json",
            clock() | {"statuses": statuses, "expected_shards": len(slots)},
        )


if __name__ == "__main__":
    run()
