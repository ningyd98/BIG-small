"""Interrupt only the registered fixture-less children while the original parent continues."""

import hashlib
import json
import os
import shutil
import signal
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
WAVE = CACHE / "current-5191-full-regression-offline-successor-01"
DEST = CACHE / "current-5191-full-regression-r158-bounded-cutover-01"
LOCKS = (
    ROOT / "cache/worktrees/harness-candidate-v10-phase2-20261121"
    "/experiments/results/g1-visibility-pose-repair-20261124/egl.lock",
    HERE.parent.parent / "astra-repair-execution/R07/producer/renderer.lock",
)
TARGETS = ("standard-08", "utc-sqlite", "utc-memory")
R158_KEYS = (
    b"BIGSMALL_R158_COMMAND",
    b"BIGSMALL_R158_LEGACY_GOLDENS",
    b"BIGSMALL_R158_T2_RESOURCE_DIR",
    b"BIGSMALL_R175_RESOURCE_DIR",
)


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write("\n")


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def proc_fields(path):
    try:
        stat = (path / "stat").read_text().rsplit(") ", 1)[1].split()
        status = dict(
            field.split(":", 1)
            for field in (path / "status").read_text().splitlines()
            if ":" in field
        )
    except (FileNotFoundError, ProcessLookupError, PermissionError):
        return None
    return stat, status


def identify(record, suffix):
    if "identity" in record:
        expected = record["identity"]["start_tick"]
    else:
        expected = record["process"]["start_tick"]
    matches = []
    for path in Path("/proc").iterdir():
        if not path.name.isdecimal():
            continue
        live = proc_fields(path)
        if not live:
            continue
        stat, status = live
        chain = status.get("NSpid", "").split()
        if (
            len(chain) < 2
            or int(chain[-1]) != record["pid"]
            or int(stat[19]) != expected
            or os.fsencode(suffix) + b"\0" not in (path / "cmdline").read_bytes()
        ):
            continue
        matches.append((path, stat, status, os.readlink(path / "ns/pid")))
    if not matches:
        return None
    [match] = matches
    return match


def holds_expected_locks(parent):
    expected = {(lock.stat().st_dev, lock.stat().st_ino) for lock in LOCKS}
    found = set()
    for fd in (parent / "fd").iterdir():
        try:
            if os.readlink(fd) not in tuple(map(str, LOCKS)):
                continue
            current = fd.stat()
            found.add((current.st_dev, current.st_ino))
            contents = (parent / "fdinfo" / fd.name).read_text()
            assert any("FLOCK" in line and "WRITE" in line for line in contents.splitlines())
        except FileNotFoundError:
            continue
    return found == expected


def await_terminal(label, timeout):
    directory = WAVE / label
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        try:
            return read(directory / "terminal.json")
        except (FileNotFoundError, json.JSONDecodeError):
            time.sleep(0.25)
    return None


def intercept(label, start, supervisor):
    directory = WAVE / label
    terminal = await_terminal(label, 0.3)
    if terminal is not None:
        write(DEST / f"{label}-natural.json", terminal)
        return
    parent = identify(supervisor, "/run_offline_successor.py")
    child = identify(start, f"/{label}/selectors.txt")
    if child is None and (directory / "terminal.json").is_file():
        write(DEST / f"{label}-natural.json", read(directory / "terminal.json"))
        return
    assert parent and child
    parent_path, _, _, namespace = parent
    child_path, stat, status, child_namespace = child
    parent_pid, child_pid = int(parent_path.name), int(child_path.name)
    assert namespace == child_namespace
    assert int(status["PPid"]) == parent_pid
    assert os.getpgid(child_pid) == os.getsid(child_pid) == child_pid
    assert holds_expected_locks(parent_path)
    assert sha(directory / "selectors.txt") == start["selector_sha256"]
    keys = {row.split(b"=", 1)[0] for row in (child_path / "environ").read_bytes().split(b"\0")}
    configured = {key.decode(): key in keys for key in R158_KEYS}
    assert not all(configured[key.decode()] for key in R158_KEYS[:3])
    snapshot = DEST / label
    snapshot.mkdir(mode=0o700)
    for name in ("start.json", "phases.jsonl", "stdout", "stderr", "poll.jsonl"):
        evidence = directory / name
        if evidence.exists():
            shutil.copyfile(evidence, snapshot / name)
    write(
        snapshot / "identity.json",
        {
            "parent_host_pid": parent_pid,
            "child_host_pid": child_pid,
            "child_start_tick": int(stat[19]),
            "child_namespace_path": namespace,
            "configured_fixture_keys": configured,
            "snapshot_sha256": {file.name: sha(file) for file in snapshot.iterdir()},
        },
    )
    pending = []
    for sig, duration in ((signal.SIGINT, 30), (signal.SIGTERM, 10), (signal.SIGKILL, 10)):
        live = proc_fields(child_path)
        if live is None or live[0][0] == "Z":
            break
        assert live[0][19] == stat[19] and os.getpgid(child_pid) == child_pid
        assert int(live[1]["PPid"]) == parent_pid and holds_expected_locks(parent_path)
        os.killpg(child_pid, sig)
        pending.append(sig.name)
        terminal = await_terminal(label, duration)
        if terminal:
            break
    terminal = await_terminal(label, 4)
    assert terminal is not None and terminal["pid"] == start["pid"]
    write(snapshot / "cutover.json", {"signals": pending, "original_terminal": terminal})


def wait_start(label, deadline):
    directory = WAVE / label
    while time.monotonic() < deadline:
        try:
            return read(directory / "start.json")
        except (FileNotFoundError, json.JSONDecodeError):
            if (WAVE / "suite-terminal.json").exists():
                return None
            time.sleep(0.25)
    return None


def run():
    plan = read(HERE / "plan.json")
    for name, digest in plan["input_sha256"].items():
        assert sha(ROOT / name) == digest, name
    manifest = read(CACHE / "current-5191-full-regression-01/manifest.json")
    pins = {slot["label"]: slot["sha256"] for slot in manifest["slots"]}
    supervisor = read(WAVE / "supervisor.json")
    assert plan["utc_order"] == list(TARGETS[1:])
    DEST.mkdir(mode=0o700, exist_ok=True)
    deadline = time.monotonic() + 4 * 3600
    for label in TARGETS:
        if (DEST / label / "cutover.json").exists() or (DEST / f"{label}-natural.json").exists():
            continue
        start = wait_start(label, deadline)
        if start is None:
            break
        intercept(label, start | {"selector_sha256": pins[label]}, supervisor)


if __name__ == "__main__":
    run()
