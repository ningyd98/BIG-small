"""Supervise one closure test with an external deadline and no timed Python dump."""

import argparse
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from time import monotonic, sleep
from xml.etree import ElementTree

PLAN = Path(__file__).with_name("plan.json")
DATA = Path("cache/research/proposal-all-tests-sol62-20261130")
F20_EXIT = DATA / "f20-runtime-mode-development-01/green-phase12-full/exit"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write("\n")


def utc_now():
    return datetime.now(UTC).isoformat()


def verify_inputs(plan):
    for item in plan["inputs"]:
        path = Path(item["path"])
        if path.stat().st_size != item["bytes"] or digest(path) != item["sha256"]:
            raise ValueError(f"frozen input changed: {path}")


def scoped_environment(plan, directory):
    runtime = directory / "runtime"
    runtime.mkdir(mode=0o700)
    mapping = {
        "TMPDIR": ".",
        "XDG_RUNTIME_DIR": "xdg-runtime",
        "XDG_STATE_HOME": "xdg-state",
        "XDG_DATA_HOME": "xdg-data",
        "XDG_CACHE_HOME": "xdg-cache",
        "BIGSMALL_R158_T2_RESOURCE_DIR": "closure",
        "BIGSMALL_R175_RESOURCE_DIR": "r175",
    }
    isolated = {"TMPDIR": str(runtime)}
    for name, suffix in mapping.items():
        if name == "TMPDIR":
            continue
        path = runtime / suffix
        path.mkdir(mode=0o700)
        isolated[name] = str(path)
    (gold,) = [
        Path(item["path"]).resolve()
        for item in plan["inputs"]
        if item["path"].endswith("/legacy-goldens.json")
    ]
    return isolated | {
        "PYTHONPATH": "src:.",
        "PYTHONUNBUFFERED": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "MUJOCO_GL": "egl",
        "LIBGL_ALWAYS_SOFTWARE": "1",
        "LP_NUM_THREADS": "4",
        "BIGSMALL_VLM_ALLOW_PAID_CALL": "false",
        "REAL_MOTION_DISPATCH_ENABLED": "false",
        "BIGSMALL_R158_COMMAND": "final_new23",
        "BIGSMALL_R158_LEGACY_GOLDENS": str(gold),
    }


def sample(proc, started, stream):
    directory = Path(f"/proc/{proc.pid}")
    try:
        stat = (directory / "stat").read_text().rsplit(")", 1)[1].split()
        status = (directory / "status").read_text()
    except FileNotFoundError:
        return
    ticks = os.sysconf("SC_CLK_TCK")
    rows = {
        "pid": proc.pid,
        "ppid": int(stat[1]),
        "pgid": int(stat[2]),
        "process_state": stat[0],
        "elapsed_s": round(monotonic() - started, 3),
        "cpu_s": (int(stat[11]) + int(stat[12])) / ticks,
        "threads": int(stat[17]),
        "utc": utc_now(),
    }
    rss = re.search(r"^VmRSS:\s+(\d+)\s+kB", status, re.MULTILINE)
    if rss:
        rows["rss_kib"] = int(rss[1])
    stream.write(json.dumps(rows, sort_keys=True) + "\n")
    stream.flush()


def stop_group(proc, grace_s):
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        return proc.wait()
    deadline = monotonic() + grace_s
    while monotonic() < deadline:
        proc.poll()
        if not remaining_group_members(proc.pid):
            return proc.wait()
        sleep(0.05)
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    return proc.wait()


def remaining_group_members(process_group):
    members = []
    for directory in Path("/proc").iterdir():
        if not directory.name.isdecimal():
            continue
        try:
            stat = (directory / "stat").read_text().rsplit(")", 1)[1].split()
        except (FileNotFoundError, PermissionError, ProcessLookupError):
            continue
        if int(stat[2]) == process_group and stat[0] != "Z":
            members.append(int(directory.name))
    return sorted(members)


def result_status(junit, node, exit_code, timed_out):
    if timed_out:
        return "UNKNOWN_EXTERNAL_TIMEOUT"
    if exit_code < 0:
        return "UNKNOWN_SIGNAL"
    if not junit.is_file():
        return "UNKNOWN_NO_JUNIT"
    try:
        cases = ElementTree.parse(junit).getroot().findall(".//testcase")
    except ElementTree.ParseError:
        return "UNKNOWN_JUNIT_PARSE"
    expected_module, expected_name = node.split("::")
    expected_module = expected_module.removesuffix(".py").replace("/", ".")
    if len(cases) != 1:
        return "UNKNOWN_COLLECTION"
    (case,) = cases
    if case.get("name") != expected_name or case.get("classname") != expected_module:
        return "UNKNOWN_COLLECTION"
    if exit_code == 0 and len(case) == 0:
        return "PASSED"
    if exit_code == 1 and case.find("failure") is not None and case.find("error") is None:
        return "FAILED"
    return "UNKNOWN_TEST_TERMINAL"


def run(plan, directory, f20_exit):
    junit = directory / "junit.xml"
    scoped_env = scoped_environment(plan, directory)
    argv = [
        sys.executable,
        "-X",
        "faulthandler",
        "-m",
        "pytest",
        "-vv",
        "-p",
        "no:cacheprovider",
        "-o",
        "faulthandler_timeout=0",
        "--basetemp",
        str(directory / "basetemp"),
        "--junitxml",
        str(junit),
        plan["nodeid"],
    ]
    write(
        directory / "launch-intent.json",
        {
            "argv": argv,
            "environment_overrides": scoped_env,
            "f20_exit": f20_exit,
            "plan_sha256": digest(PLAN),
            "start_utc": utc_now(),
            "head": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
            "python_version": sys.version,
        },
    )
    with (
        (directory / "pytest.txt").open("xb") as log,
        (directory / "supervisor-samples.jsonl").open("x") as observations,
    ):
        start = monotonic()
        deadline = start + plan["timeout_seconds"]
        proc = subprocess.Popen(
            argv,
            stdout=log,
            stderr=subprocess.STDOUT,
            env=os.environ | scoped_env,
            start_new_session=True,
        )
        write(directory / "process.json", {"pid": proc.pid, "pgid": proc.pid})
        timed_out = False
        try:
            while proc.poll() is None:
                remaining = deadline - monotonic()
                if remaining <= 0:
                    timed_out = True
                    stop_group(proc, plan["term_grace_seconds"])
                    break
                sample(proc, start, observations)
                try:
                    proc.wait(timeout=min(30, remaining))
                except subprocess.TimeoutExpired:
                    pass
        finally:
            if proc.poll() is None:
                stop_group(proc, plan["term_grace_seconds"])
    survivors_at_caller_exit = remaining_group_members(proc.pid)
    if survivors_at_caller_exit:
        stop_group(proc, plan["term_grace_seconds"])
    surviving = remaining_group_members(proc.pid)
    observed = result_status(junit, plan["nodeid"], proc.returncode, timed_out)
    write(
        directory / "verification.json",
        {
            "pid": proc.pid,
            "status": observed,
            "exit_code": proc.returncode,
            "signal": signal.Signals(-proc.returncode).name if proc.returncode < 0 else None,
            "external_timeout": timed_out,
            "elapsed_s": round(monotonic() - start, 3),
            "plan_input_pins_matched": len(plan["inputs"]),
            "pytest_log_sha256": digest(directory / "pytest.txt"),
            "junit_sha256": digest(junit) if junit.is_file() else None,
            "remaining_group_members": surviving,
            "survivors_after_leader_exit": survivors_at_caller_exit,
            "end_utc": utc_now(),
        },
    )
    return 0 if observed == "PASSED" and not surviving else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    plan = json.loads(PLAN.read_bytes())
    verify_inputs(plan)
    if args.verify_only:
        print(f"Verified {len(plan['inputs'])} frozen inputs")
        return 0
    if not F20_EXIT.is_file():
        raise RuntimeError("F20 exit record is unavailable")
    exit_code = int(F20_EXIT.read_text())
    directory = (DATA / "closure-native-watchdog-01").resolve()
    directory.mkdir(mode=0o700)
    return run(plan, directory, exit_code)


if __name__ == "__main__":
    raise SystemExit(main())
