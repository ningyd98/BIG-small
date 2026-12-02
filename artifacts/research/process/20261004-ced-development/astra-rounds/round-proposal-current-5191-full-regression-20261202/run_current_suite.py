"""Freeze the current Python suite and supervise all registered shards serially."""

import argparse
import fcntl
import hashlib
import json
import os
import shutil
import subprocess
import time
from collections import defaultdict
from contextlib import ExitStack
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
PRIVATE = ROOT / "cache/research/proposal-all-tests-sol62-20261130/current-5191-full-regression-01"
PYTHON = ROOT / ".venv/bin/python"
EGL = HERE.parent / "round-proposal-g4-sol62-grasp-prefix-20261202/egl_probe.py"
LOCKS = (
    ROOT / "cache/worktrees/harness-candidate-v10-phase2-20261121"
    "/experiments/results/g1-visibility-pose-repair-20261124/egl.lock",
    HERE.parent.parent / "astra-repair-execution/R07/producer/renderer.lock",
)
UTC_NODE = (
    "tests/test_operational_runtime_closure.py::"
    "test_local_new_schema_ignores_utc_jump_but_external_does_not"
)
FIXTURE_MODULES = (
    "tests/test_sqlite_bootstrap_exact_row.py",
    "tests/test_sqlite_bootstrap_projection.py",
)
DEPLOY = (
    ROOT / "cache/research/proposal-all-tests-sol62-20261130/current-regression-after-g3-sink-01"
)


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, indent=2, sort_keys=True, ensure_ascii=False)
        stream.write("\n")


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def clock():
    return {"utc": datetime.now(UTC).isoformat(), "monotonic_ns": time.monotonic_ns()}


def live_process(pid):
    try:
        raw = Path(f"/proc/{pid}/stat").read_text()
    except FileNotFoundError:
        return None
    rest = raw[raw.rindex(")") + 2 :].split()
    return {
        "start_tick": int(rest[19]),
        "user_ticks": int(rest[11]),
        "system_ticks": int(rest[12]),
        "rss_pages": int(rest[21]),
    }


def inventory():
    paths = (
        git(
            "ls-files",
            "-z",
            "src",
            "tests",
            "scripts",
            "configs",
            "assets",
            "pyproject.toml",
            "AGENTS.md",
            "dashboard/package.json",
            "dashboard/package-lock.json",
        )
        .decode()
        .split("\0")
    )
    return {name: sha(ROOT / name) for name in paths if name and (ROOT / name).is_file()}


def env_for(directory, *, selector=None):
    local = directory / "local"
    local.mkdir(mode=0o700)
    env = os.environ.copy()
    for key in tuple(env):
        if (
            key.endswith(("_API_KEY", "_TOKEN"))
            or key.startswith(("OPENAI_", "CODEX_", "AWS_", "GITHUB_"))
            or key
            in {"PYTHONPATH", "PYTEST_ADDOPTS", "PYTEST_PLUGINS", "BIGSMALL_RGBD_INTEGRATION_ROOT"}
        ):
            env.pop(key, None)
    env.update(
        PYTHONPATH=str(HERE),
        PYTHONDONTWRITEBYTECODE="1",
        TMPDIR=str(local),
        XDG_DATA_HOME=str(local / "xdg-data"),
        MODEL_CONTROL_DB=str(local / "model-control.db"),
        MODEL_CONTROL_SECRET_DIR=str(local / "vault"),
        BIGSMALL_DATA_ROOT=str(local / "datasets"),
        BIGSMALL_VLM_ALLOW_PAID_CALL="false",
        BIGSMALL_TEST_AUDIT_ROOT=str(ROOT),
        BIGSMALL_TEST_AUDIT_DIRECTORY=str(directory),
        MUJOCO_GL="egl",
        PYOPENGL_PLATFORM="egl",
        LIBGL_ALWAYS_SOFTWARE="1",
        EGL_PLATFORM="device",
        __EGL_VENDOR_LIBRARY_FILENAMES="/usr/share/glvnd/egl_vendor.d/50_mesa.json",
    )
    if selector is not None:
        env["BIGSMALL_TEST_AUDIT_SELECTORS"] = str(selector)
    return env


def run_recorded(argv, directory, env, *, stop_at_low_disk=False):
    with (
        (directory / "stdout").open("xb") as out,
        (directory / "stderr").open("xb") as err,
        subprocess.Popen(
            argv, cwd=ROOT, env=env, stdout=out, stderr=err, start_new_session=True
        ) as process,
    ):
        identity = live_process(process.pid)
        write(
            directory / "start.json",
            clock()
            | {
                "argv": argv,
                "pid": process.pid,
                "pgid": process.pid,
                "identity": identity,
            },
        )
        while True:
            try:
                code = process.wait(timeout=60)
                break
            except subprocess.TimeoutExpired:
                disk = shutil.disk_usage(PRIVATE)
                entry = clock() | {
                    "pid": process.pid,
                    "process": live_process(process.pid),
                    "disk_free_bytes": disk.free,
                    "stdout_bytes": out.tell(),
                }
                with (directory / "poll.jsonl").open("a") as update:
                    update.write(json.dumps(entry, sort_keys=True) + "\n")
                if stop_at_low_disk and disk.free < 5 * 1024**3:
                    import signal

                    os.killpg(process.pid, signal.SIGINT)
                    code = process.wait(timeout=60)
                    break
    write(directory / "terminal.json", clock() | {"exit": code, "pid": process.pid})
    return code


def select_shards(nodes):
    groups = defaultdict(list)
    heavy = {f"{UTC_NODE}[{backend}]" for backend in ("sqlite", "memory")}
    for node in nodes:
        if node not in heavy:
            groups[node.split("::", 1)[0]].append(node)
    anchors = groups.pop(FIXTURE_MODULES[0]) + groups.pop(FIXTURE_MODULES[1])
    shards = [("fixture-order", anchors)]
    current = []
    for group in groups.values():
        if current and len(current) + len(group) > 200:
            shards.append((f"standard-{len(shards):02d}", current))
            current = []
        current.extend(group)
    if current:
        shards.append((f"standard-{len(shards):02d}", current))
    shards.extend(
        (f"utc-{backend}", [f"{UTC_NODE}[{backend}]"]) for backend in ("sqlite", "memory")
    )
    assert sorted(node for _, group in shards for node in group) == sorted(nodes)
    return shards


def prepare():
    plan = read(HERE / "plan.json")
    assert git("rev-parse", "HEAD").decode().strip() == plan["head"]
    for path, digest in plan["input_sha256"].items():
        assert sha(ROOT / path) == digest, path
    PRIVATE.mkdir(mode=0o700)
    registered = PRIVATE / "collection"
    registered.mkdir(mode=0o700)
    env = env_for(registered)
    assert (
        run_recorded(
            [
                str(PYTHON),
                "-m",
                "pytest",
                "-p",
                "no:cacheprovider",
                "-p",
                "current_suite_audit",
                "--collect-only",
                "-q",
                "tests",
            ],
            registered,
            env,
        )
        == 0
    )
    nodes = read(registered / "collected.json")["node_ids"]
    assert (
        len(nodes) == len(set(nodes)) == 5191
        and len({node.split("::")[0] for node in nodes}) == 319
    )
    (PRIVATE / "nodeids.txt").write_text("\n".join(nodes) + "\n")
    assert sha(PRIVATE / "nodeids.txt") == plan["ordered_nodeid_sha256"]
    shards = select_shards(nodes)
    for label, selected in shards:
        directory = PRIVATE / label
        directory.mkdir(mode=0o700)
        (directory / "selectors.txt").write_text("\n".join(selected) + "\n")
    write(
        PRIVATE / "manifest.json",
        {
            "head": plan["head"],
            "tree": git("rev-parse", "HEAD^{tree}").decode().strip(),
            "git_status_before": git("status", "--short", "--untracked-files=no").decode(),
            "file_inventory": inventory(),
            "slots": [
                {
                    "label": label,
                    "count": len(selected),
                    "sha256": sha(PRIVATE / label / "selectors.txt"),
                }
                for label, selected in shards
            ],
            "plan_sha256": sha(HERE / "plan.json"),
            "rail_sha256": sha(HERE / "current_suite_audit.py"),
            "supervisor_sha256": sha(Path(__file__).resolve()),
            "external_dataset_default": "EXPLICIT_ROOT_UNSET",
        },
    )


def run():
    manifest = read(PRIVATE / "manifest.json")
    assert sha(Path(__file__).resolve()) == manifest["supervisor_sha256"]
    assert sha(HERE / "current_suite_audit.py") == manifest["rail_sha256"]
    assert sha(HERE / "plan.json") == manifest["plan_sha256"]
    assert git("rev-parse", "HEAD").decode().strip() == manifest["head"]
    assert inventory() == manifest["file_inventory"]
    preflight = PRIVATE / "egl-preflight"
    preflight.mkdir(mode=0o700)
    with ExitStack() as locks:
        for lock in LOCKS:
            handle = locks.enter_context(lock.open("rb"))
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        env = env_for(preflight)
        enumerated = subprocess.check_output(
            [str(PYTHON), "-I", "-B", str(EGL), "enumerate"], env=env, cwd=ROOT
        )
        devices = json.loads(enumerated)
        [device] = [row["ordinal"] for row in devices["devices"] if row["software"]]
        env["MUJOCO_EGL_DEVICE_ID"] = str(device)
        context = json.loads(
            subprocess.check_output(
                [str(PYTHON), "-I", "-B", str(EGL), "context"],
                env=env,
                cwd=ROOT,
            )
        )
        assert "llvmpipe" in context["renderer"].lower() and "mesa" in context["gl_vendor"].lower()
        write(
            preflight / "verified.json", {"devices": devices, "context": context, "chosen": device}
        )
        write(
            PRIVATE / "supervisor.json",
            clock()
            | {
                "pid": os.getpid(),
                "process": live_process(os.getpid()),
                "manifest_sha256": sha(PRIVATE / "manifest.json"),
            },
        )
        prior_disk = shutil.disk_usage(PRIVATE).free
        statuses = {}
        for slot in manifest["slots"]:
            label = slot["label"]
            directory = PRIVATE / label
            selector = directory / "selectors.txt"
            if shutil.disk_usage(PRIVATE).free < 10 * 1024**3:
                break
            assert sha(selector) == slot["sha256"] and inventory() == manifest["file_inventory"]
            lane_env = env_for(directory, selector=selector)
            lane_env["MUJOCO_EGL_DEVICE_ID"] = str(device)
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
                str(directory / "tmp"),
                "--junitxml",
                str(directory / "junit.xml"),
                "@" + str(selector),
            ]
            print(f"running {label} ({slot['count']})", flush=True)
            code = run_recorded(cmd, directory, lane_env, stop_at_low_disk=True)
            assert inventory() == manifest["file_inventory"]
            statuses[label] = code
            print(f"{label} exit {code}", flush=True)
        write(
            PRIVATE / "suite-terminal.json",
            clock()
            | {
                "statuses": statuses,
                "expected_shards": len(manifest["slots"]),
                "disk_free_bytes_before": prior_disk,
                "disk_free_bytes_after": shutil.disk_usage(PRIVATE).free,
            },
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("prepare", "run"))
    args = parser.parse_args()
    if args.stage == "prepare":
        prepare()
    else:
        run()
