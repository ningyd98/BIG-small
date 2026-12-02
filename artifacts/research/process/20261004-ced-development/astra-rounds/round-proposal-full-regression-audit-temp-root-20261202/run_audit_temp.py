"""Replay the audit test with an explicit operating-system temporary root."""

import argparse
import fcntl
import runpy
import shutil
import stat
import subprocess
import tempfile
import time
from contextlib import ExitStack
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.parent / "round-proposal-current-5191-full-regression-20261202"
RUNNER = runpy.run_path(str(ORIGINAL / "run_current_suite.py"))
ROOT, PRIVATE, PYTHON, LOCKS = (RUNNER[name] for name in ("ROOT", "PRIVATE", "PYTHON", "LOCKS"))
read, write, sha, git, inventory, env_for, run_recorded = (
    RUNNER[name] for name in ("read", "write", "sha", "git", "inventory", "env_for", "run_recorded")
)
SUCCESSOR = PRIVATE.with_name("current-5191-full-regression-audit-temp-01")
CONTROL = (
    "tests/test_chinese_comment_checker.py::test_default_paths_fall_back_with_an_empty_git_marker"
)
PROBE = """
import json, os, runpy, tempfile
from pathlib import Path
module = runpy.run_path('scripts/check_chinese_comments.py')
root = Path(tempfile.gettempdir())
assert root == Path(os.environ['TMPDIR']) and root.is_dir() and root == root.resolve()
with tempfile.TemporaryDirectory() as directory:
    trial = Path(directory)
    (trial / '.git').mkdir()
    ancestor = module['_git_worktree_root'](trial)
print(json.dumps({'temp_root': str(root), 'git_ancestor': str(ancestor) if ancestor else None}))
"""


def verify_inputs():
    plan = read(HERE / "plan.json")
    assert git("rev-parse", "HEAD").decode().strip() == plan["head"]
    for path, digest in plan["input_sha256"].items():
        assert sha(ROOT / path) == digest, path
    assert inventory() == read(PRIVATE / "manifest.json")["file_inventory"]


def replay(label, nodes, *, outside):
    directory = SUCCESSOR / label
    directory.mkdir(mode=0o700)
    selectors = directory / "selectors.txt"
    selectors.write_bytes(nodes)
    env = env_for(directory, selector=selectors)
    if outside:
        assert shutil.disk_usage("/tmp").free >= 10 * 1024**3
        temp_root = Path(tempfile.mkdtemp(prefix="bigsmall-audit-", dir="/tmp"))
        assert stat.S_IMODE(temp_root.stat().st_mode) == 0o700
        env["TMPDIR"] = str(temp_root)
    env["MUJOCO_EGL_DEVICE_ID"] = str(read(PRIVATE / "egl-preflight/verified.json")["chosen"])
    probe_output = subprocess.check_output([str(PYTHON), "-c", PROBE], env=env, cwd=ROOT)
    (directory / "temp-root-probe.json").write_bytes(probe_output)
    probe = read(directory / "temp-root-probe.json")
    assert probe["git_ancestor"] == (None if outside else str(ROOT))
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
        "@" + str(selectors),
    ]
    return run_recorded(cmd, directory, env, stop_at_low_disk=True)


def controls():
    SUCCESSOR.mkdir(mode=0o700)
    one = (CONTROL + "\n").encode()
    codes = {
        "inside_control": replay("control-inside", one, outside=False),
        "outside_control": replay("control-outside", one, outside=True),
    }
    write(SUCCESSOR / "control-terminal.json", codes)
    assert codes == {"inside_control": 1, "outside_control": 0}, codes
    assert CONTROL.split("::")[-1] in (SUCCESSOR / "control-inside/stdout").read_text()


def successor():
    assert read(SUCCESSOR / "control-terminal.json") == {
        "inside_control": 1,
        "outside_control": 0,
    }
    with ExitStack() as stack:
        for path in LOCKS:
            handle = stack.enter_context(path.open("rb"))
            while True:
                try:
                    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    time.sleep(30)
        verify_inputs()
        nodes = (PRIVATE / "standard-01/selectors.txt").read_bytes()
        code = replay("standard-01", nodes, outside=True)
        verify_inputs()
    assert code == 0, code


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("controls", "successor"))
    args = parser.parse_args()
    verify_inputs()
    if args.stage == "controls":
        controls()
    else:
        successor()
