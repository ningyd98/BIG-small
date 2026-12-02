"""Replay the exact nodes and both full shards with their frozen historical fixtures."""

import fcntl
import json
import runpy
import subprocess
import time
from contextlib import ExitStack, contextmanager
from functools import partial
from pathlib import Path

HERE = Path(__file__).resolve().parent
VAULT_ROUND = HERE.parent / "round-proposal-full-regression-isolated-vault-20261202"
OFFLINE = runpy.run_path(str(VAULT_ROUND / "run_offline_successor.py"))
ROOT, ORIGINAL, PYTHON, LOCKS, EGL = (
    OFFLINE[key] for key in ("ROOT", "ORIGINAL", "PYTHON", "LOCKS", "EGL")
)
read, write, sha, inventory, recorded, prepared = (
    OFFLINE[key]
    for key in ("read", "write", "sha", "inventory", "run_recorded", "test_environment")
)
DEST = ORIGINAL.with_name("current-5191-full-regression-historical-fixtures-01")
R399 = "tests/test_eteac_retry_lock_regression.py::"
R413 = "tests/test_guarded_execution_v1.py::test_actual_mujoco_guarded_diagnostic_no_render"
CONTROLS = {
    "standard-02": [
        R399 + "test_recovery_initialization_and_conflict_reads_return[memory]",
        R399 + "test_recovery_initialization_and_conflict_reads_return[sqlite]",
        R399 + "test_native_eteac_then_queued_pcsc",
    ],
    "standard-03": [R413],
}


def verify_inputs():
    plan = read(HERE / "plan.json")
    manifest = read(ORIGINAL / "manifest.json")
    assert OFFLINE["RUNNER"]["git"]("rev-parse", "HEAD").decode().strip() == manifest["head"]
    for relative, signature in plan["input_sha256"].items():
        assert sha(ROOT / relative) == signature, relative
    assert inventory() == manifest["file_inventory"]


def historical_environment(label, location, env):
    if label == "standard-02":
        env["PYTHONPATH"] += ":" + str(ROOT.resolve())
        helper_files = [
            ROOT / "tests/test_recovery_lifecycle_module.py",
            ROOT / "tests/test_phase11_1_simulation_runtime.py",
            ROOT / "tests/__init__.py",
        ]
        write(
            location / "fixture.json",
            {"repo_import_sha256": {p.name: sha(p) for p in helper_files}},
        )
    else:
        stage = location / "r413"
        stage.mkdir(mode=0o700)
        env["R413_STAGE_DIR"] = str(stage)
        write(location / "fixture.json", {"r413_stage": str(stage)})


def replay(location, nodes, device, configure, *, is_long=False):
    location.mkdir(mode=0o700)
    selector = location / "selectors.txt"
    selector.write_text("\n".join(nodes) + "\n")
    env, os_root = prepared(location, selector=selector)
    env["MUJOCO_EGL_DEVICE_ID"] = str(device)
    configure(location, env)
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
        str(os_root / "pytest"),
        "--junitxml",
        str(location / "junit.xml"),
        "@" + str(selector),
    ]
    if not is_long:
        cmd[3:3] = ["-o", "faulthandler_timeout=120"]
    code = recorded(cmd, location, env, stop_at_low_disk=True)
    assert read(location / "collected.json")["node_ids"] == nodes
    return code


@contextmanager
def locked_renderer(destination, *, parent_owns_r07=True):
    with ExitStack() as stack:
        for lock in LOCKS if parent_owns_r07 else LOCKS[:1]:
            stream = stack.enter_context(lock.open("rb"))
            while True:
                try:
                    fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    time.sleep(30)
        if not parent_owns_r07:
            with LOCKS[1].open("rb") as inner:
                fcntl.flock(inner, fcntl.LOCK_EX | fcntl.LOCK_NB)
                inner_stat = LOCKS[1].stat()
                fcntl.flock(inner, fcntl.LOCK_UN)
            write(
                destination / "renderer-lock-ownership.json",
                {
                    "global_egl_owned_by_supervisor": True,
                    "r07_successful_precheck_released": True,
                    "global_egl_inode": LOCKS[0].stat().st_ino,
                    "r07_inode": inner_stat.st_ino,
                },
            )
        preflight = destination / "egl-preflight"
        preflight.mkdir(mode=0o700)
        env, _ = prepared(preflight)
        enum = json.loads(
            subprocess.check_output([str(PYTHON), "-I", "-B", str(EGL), "enumerate"], env=env)
        )
        [device] = [row["ordinal"] for row in enum["devices"] if row["software"]]
        env["MUJOCO_EGL_DEVICE_ID"] = str(device)
        context = json.loads(
            subprocess.check_output([str(PYTHON), "-I", "-B", str(EGL), "context"], env=env)
        )
        assert "llvmpipe" in context["renderer"].lower() and "mesa" in context["gl_vendor"].lower()
        write(preflight / "verified.json", {"device": device, "context": context})
        yield device


def run():
    verify_inputs()
    DEST.mkdir(mode=0o700)
    with locked_renderer(DEST) as device:
        verify_inputs()
        for label, nodes in CONTROLS.items():
            configure = partial(historical_environment, label)
            assert replay(DEST / f"{label}-exact", nodes, device, configure) == 0, label
            original_nodes = (ORIGINAL / label / "selectors.txt").read_text().splitlines()
            assert replay(DEST / label, original_nodes, device, configure) == 0, label
        verify_inputs()


if __name__ == "__main__":
    run()
