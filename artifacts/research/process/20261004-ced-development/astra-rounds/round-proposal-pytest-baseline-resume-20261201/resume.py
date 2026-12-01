"""Run the frozen pending pytest nodes in independent sequential processes."""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

RESULT = re.compile(r"^(tests/.*?)\s+(PASSED|FAILED|XFAIL|XPASS|SKIPPED|ERROR)\b", re.M)
ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / ".git").exists())


def parse_results(path):
    return RESULT.findall(path.read_text(errors="replace"))


def check_plan(plan):
    paths = {}
    for pin in plan["input_pins"]:
        path = ROOT / pin["path"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != pin["sha256"]:
            raise ValueError(f"fixed input changed: {path}")
        paths[path.name] = path
    frozen = [
        line
        for line in paths["pytest-collection.txt"].read_text().splitlines()
        if line.startswith("tests/") and "::" in line
    ]
    baseline = parse_results(paths["pytest.txt"])
    shards = [node for shard in plan["priority_shards"] for node in shard["nodes"]]
    closure = plan["pending_suspect_module_nodes"]
    interrupted = plan["interrupted_node"]
    if isinstance(interrupted, dict):
        interrupted = interrupted["node"]
    if not (
        len(set(frozen)) == len(frozen) == 5119
        and [node for node, _status in baseline] == frozen[:1440]
        and frozen[1440] == interrupted
        and shards == [node for node in frozen[1441:] if node not in closure]
        and closure == [node for node in frozen[1441:] if node in closure]
        and len(shards) == 3665
        and all(0 < len(shard["nodes"]) <= 64 for shard in plan["priority_shards"])
    ):
        raise ValueError("the planned shards differ from the frozen node denominator")
    return frozen, baseline, interrupted


def emit(path, row):
    with path.open("a") as stream:
        stream.write(json.dumps(row, sort_keys=True) + "\n")


def timestamp():
    return datetime.now(UTC).isoformat()


def run_shard(output, shard, env, *, budget, closure=False):
    directory = output / shard["id"]
    directory.mkdir(mode=0o700)
    runtime = Path(tempfile.mkdtemp(prefix=f"bigsmall-{shard['id']}-", dir="/tmp"))
    proc_env = env | {"TMPDIR": str(runtime)}
    for name, child in [
        ("XDG_RUNTIME_DIR", "xdg-runtime"),
        ("XDG_STATE_HOME", "xdg-state"),
        ("XDG_DATA_HOME", "xdg-data"),
        ("XDG_CACHE_HOME", "xdg-cache"),
    ]:
        path = runtime / child
        path.mkdir(mode=0o700)
        proc_env[name] = str(path)
    if closure:
        resources = runtime / "closure"
        resources.mkdir(mode=0o700)
        proc_env["BIGSMALL_R158_T2_RESOURCE_DIR"] = str(resources)
        sink = runtime / "r175"
        sink.mkdir(mode=0o700)
        proc_env["BIGSMALL_R175_RESOURCE_DIR"] = str(sink)
    argv = [
        sys.executable,
        "-m",
        "pytest",
        "-vv",
        "-p",
        "no:cacheprovider",
        "-o",
        "faulthandler_timeout=120",
        f"--basetemp={runtime / 'pytest'}",
        f"--junitxml={directory / 'junit.xml'}",
        *shard["nodes"],
    ]
    events = output / "attempts.jsonl"
    log = directory / "pytest.txt"
    start = time.monotonic()
    timed_out = False
    with log.open("xb") as stream:
        with subprocess.Popen(
            argv,
            cwd=ROOT,
            env=proc_env,
            stdout=stream,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        ) as child:
            emit(
                events,
                {
                    "shard": shard["id"],
                    "event": "started",
                    "pid": child.pid,
                    "pgid": os.getpgid(child.pid),
                    "start_utc": timestamp(),
                    "resource_directory": str(runtime),
                    "argv": argv,
                },
            )
            while child.poll() is None:
                try:
                    child.wait(timeout=min(45, max(0.01, budget - (time.monotonic() - start))))
                except subprocess.TimeoutExpired:
                    if time.monotonic() - start >= budget:
                        timed_out = True
                        os.killpg(child.pid, signal.SIGTERM)
                        try:
                            child.wait(timeout=15)
                        except subprocess.TimeoutExpired:
                            os.killpg(child.pid, signal.SIGKILL)
                            child.wait()
                        break
                    emit(
                        events,
                        {
                            "shard": shard["id"],
                            "event": "progress",
                            "utc": timestamp(),
                            "log_bytes": log.stat().st_size,
                        },
                    )
    completed = parse_results(log)
    node_set = set(shard["nodes"])
    if len({node for node, _ in completed}) != len(completed) or any(
        node not in node_set for node, _ in completed
    ):
        raise ValueError(f"unexpected terminal pytest identity in {shard['id']}")
    seen = {node for node, _ in completed}
    pending = [node for node in shard["nodes"] if node not in seen]
    possible_interrupted = (
        pending[0] if pending and pending[0] in log.read_text(errors="replace") else None
    )
    emit(
        events,
        {
            "shard": shard["id"],
            "event": "finished",
            "utc": timestamp(),
            "seconds": round(time.monotonic() - start, 3),
            "exit_code": child.returncode,
            "watchdog_timeout": timed_out,
            "terminals": completed,
            "pending": pending,
            "last_started_without_terminal": possible_interrupted,
            "junit_written": (directory / "junit.xml").is_file(),
            "resource_cleanup": "retained_for_review",
        },
    )
    print(
        shard["id"],
        child.returncode,
        dict(collections.Counter(status for _, status in completed)),
        flush=True,
    )
    return pending, possible_interrupted


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    plan = json.loads(args.plan.read_bytes())
    _frozen, baseline, interrupted = check_plan(plan)
    output = args.output.resolve()
    output.mkdir(mode=0o700)
    (output / "baseline-terminal.json").write_text(json.dumps(baseline) + "\n")
    env = dict(os.environ) | {
        "PYTHONPATH": "src:.",
        "PYTHONUNBUFFERED": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "MUJOCO_GL": "egl",
        "LIBGL_ALWAYS_SOFTWARE": "1",
        "LP_NUM_THREADS": "4",
        "BIGSMALL_VLM_ALLOW_PAID_CALL": "false",
        "REAL_MOTION_DISPATCH_ENABLED": "false",
    }
    queue = collections.deque(plan["priority_shards"])
    isolated = []
    while queue:
        shard = queue.popleft()
        pending, unclosed = run_shard(output, shard, env, budget=1800)
        if pending and len(shard["nodes"]) > 1:
            tail = [node for node in pending if node != unclosed]
            if tail and len(tail) < len(shard["nodes"]):
                queue.appendleft({"id": f"{shard['id']}-tail", "nodes": tail})
            elif tail:
                isolated.extend(
                    {"id": f"{shard['id']}-single-{index:02}", "nodes": [node]}
                    for index, node in enumerate(tail, 1)
                )
            if unclosed:
                isolated.append({"id": f"{shard['id']}-interrupted", "nodes": [unclosed]})
    for shard in isolated:
        run_shard(output, shard, env, budget=900)
    gold = next(
        ROOT / p["path"] for p in plan["input_pins"] if p["path"].endswith("/legacy-goldens.json")
    )
    env.update(BIGSMALL_R158_COMMAND="final_new23", BIGSMALL_R158_LEGACY_GOLDENS=str(gold))
    closure_module = plan["pending_suspect_module_nodes"] + [
        node
        for node, result in baseline
        if result == "FAILED" and node.startswith("tests/test_operational_runtime_closure.py::")
    ]
    for index, node in enumerate([*closure_module, interrupted], 1):
        run_shard(
            output, {"id": f"closure-{index:02}", "nodes": [node]}, env, budget=900, closure=True
        )
    doc_failures = [
        node
        for node, result in baseline
        if result == "FAILED" and node.startswith("tests/test_chinese_comment_checker.py::")
    ]
    for index, node in enumerate(doc_failures, 1):
        run_shard(output, {"id": f"docs-{index:02}", "nodes": [node]}, env, budget=900)
    check_plan(plan)
    (output / "run-finished.txt").write_text(timestamp() + "\n")


if __name__ == "__main__":
    main()
