"""Supervise the one authorized memory UTC probe after the separate SQLite case."""

import argparse
import json
import os
import signal
import subprocess
import sys
from pathlib import Path
from time import monotonic

from closure_local_monitor import PLAN, verify_compatibility

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "round-proposal-runtime-closure-native-watchdog-20261202"))
sys.path.insert(0, str(HERE.parent / "round-proposal-runtime-closure-remaining-20261202"))
import observe  # noqa: E402
from run_next import PRIVATE, thread_cpu  # noqa: E402

OUTPUT = observe.DATA / "closure-memory-supervision-observation-01"


def verify_window():
    sqlite_case = json.loads((PRIVATE / "closure-08" / "verification.json").read_bytes())
    confirmation = json.loads((PRIVATE / "closure-10" / "verification.json").read_bytes())
    assert (
        sqlite_case["remaining_group_members"] == sqlite_case["survivors_after_leader_exit"] == []
    )
    assert sqlite_case["elapsed_s"] <= 905 and sqlite_case["status"]
    assert confirmation["status"] == "PASSED" and not confirmation["remaining_group_members"]
    assert observe.F20_EXIT.read_text().strip() == "0"
    b0 = observe.DATA / "b0-g1-original-source-recovery-01/single-native-01.exit"
    assert b0.read_text().strip() == "0"


def paths_in_progress(directory):
    temporary = directory / "basetemp"
    files = {}
    for path in temporary.glob("*/memory*/*"):
        if path.is_file() and path.name in {"runtime.db", "runtime.db-wal"}:
            try:
                files[str(path.relative_to(directory))] = path.stat().st_size
            except FileNotFoundError:
                continue
    return files


def run(plan):
    verify_window()
    OUTPUT.mkdir(mode=0o700)
    started = monotonic()
    observe.write(
        OUTPUT / "launch-lock.json", {"utc": observe.utc_now(), "supervisor_pid": os.getpid()}
    )
    verify_compatibility(OUTPUT / "compatibility.tsv")
    junit = OUTPUT / "junit.xml"
    environment = observe.scoped_environment(plan, OUTPUT)
    environment["PYTHONPATH"] = str(HERE) + os.pathsep + environment["PYTHONPATH"]
    environment["BIGSMALL_CLOSURE_LOCAL_OBSERVATIONS"] = str(OUTPUT / "code-observations.tsv")
    argv = [
        sys.executable,
        "-X",
        "faulthandler",
        "-m",
        "pytest",
        "-vv",
        "-p",
        "no:cacheprovider",
        "-p",
        "closure_local_monitor",
        "-o",
        "faulthandler_timeout=0",
        "--basetemp",
        str(OUTPUT / "basetemp"),
        "--junitxml",
        str(junit),
        plan["nodeid"],
    ]
    observe.write(
        OUTPUT / "launch-intent.json",
        {
            "argv": argv,
            "environment_overrides": environment,
            "plan_sha256": observe.digest(PLAN),
            "plugin_sha256": observe.digest(HERE / "closure_local_monitor.py"),
            "sqlite_closure_08_sha256": observe.digest(
                PRIVATE / "closure-08" / "verification.json"
            ),
            "utc": observe.utc_now(),
        },
    )
    with (
        (OUTPUT / "pytest.txt").open("xb") as log,
        (OUTPUT / "supervisor-samples.jsonl").open("x") as samples,
        (OUTPUT / "thread-samples.jsonl").open("x") as thread_log,
    ):
        child = subprocess.Popen(
            argv,
            stdout=log,
            stderr=subprocess.STDOUT,
            env=os.environ | environment,
            start_new_session=True,
        )
        observe.write(OUTPUT / "process.json", {"pid": child.pid, "pgid": child.pid})
        timed_out = False
        try:
            while child.poll() is None:
                remaining = 900 - (monotonic() - started)
                if remaining <= 0:
                    timed_out = True
                    observe.stop_group(child, 5)
                    break
                observe.sample(child, started, samples)
                try:
                    threads = thread_cpu(child.pid)
                except FileNotFoundError:
                    threads = []
                thread_log.write(
                    json.dumps(
                        {
                            "utc": observe.utc_now(),
                            "elapsed_s": monotonic() - started,
                            "threads": threads,
                            "database_sizes": paths_in_progress(OUTPUT),
                        },
                        sort_keys=True,
                    )
                    + "\n"
                )
                thread_log.flush()
                try:
                    child.wait(timeout=min(30, remaining))
                except subprocess.TimeoutExpired:
                    continue
        finally:
            if child.poll() is None:
                observe.stop_group(child, 5)
    survivors = observe.remaining_group_members(child.pid)
    if survivors:
        observe.stop_group(child, 5)
    remaining = observe.remaining_group_members(child.pid)
    source = OUTPUT / "code-observations.tsv"
    status = observe.result_status(junit, plan["nodeid"], child.returncode, timed_out)
    observe.write(
        OUTPUT / "verification.json",
        {
            "status": status,
            "external_timeout": timed_out,
            "exit_code": child.returncode,
            "elapsed_s": round(monotonic() - started, 3),
            "signal": signal.Signals(-child.returncode).name if child.returncode < 0 else None,
            "nodeid": plan["nodeid"],
            "remaining_group_members": remaining,
            "survivors_after_leader_exit": survivors,
            "junit_sha256": observe.digest(junit) if junit.is_file() else None,
            "observations_sha256": observe.digest(source) if source.is_file() else None,
            "pytest_log_sha256": observe.digest(OUTPUT / "pytest.txt"),
            "clock_and_profile_untouched": True,
        },
    )
    return 0 if status == "PASSED" and not remaining else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", type=Path)
    args = parser.parse_args()
    plan = json.loads(PLAN.read_bytes())
    observe.verify_inputs(plan)
    if args.preflight:
        verify_compatibility(args.preflight)
        print(f"Verified {len(plan['inputs'])} pins and CPython local monitoring compatibility")
    else:
        raise SystemExit(run(plan))
