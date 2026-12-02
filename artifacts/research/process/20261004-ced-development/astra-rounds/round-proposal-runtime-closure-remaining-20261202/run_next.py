"""Run one frozen closure node after the browser and F20 verification windows."""

import argparse
import json
import os
import sys
from pathlib import Path
from time import monotonic

ROUND = Path(__file__).resolve().parent
PREVIOUS = ROUND.parent / "round-proposal-runtime-closure-native-watchdog-20261202"
sys.path.insert(0, str(PREVIOUS))
import observe  # noqa: E402

PLAN = ROUND / "plan.json"
PRIVATE = observe.DATA / "closure-remaining-retests-01"
DASHBOARD = observe.DATA / "public-docs-root-delivery-01"


def thread_cpu(pid):
    rows = []
    for task in sorted(Path(f"/proc/{pid}/task").iterdir()):
        try:
            stat = (task / "stat").read_text().rsplit(")", 1)[1].split()
            try:
                wait_channel = (task / "wchan").read_text().strip()
            except PermissionError:
                wait_channel = None
        except (FileNotFoundError, ProcessLookupError):
            continue
        rows.append(
            {
                "tid": int(task.name),
                "state": stat[0],
                "user_ticks": int(stat[11]),
                "kernel_ticks": int(stat[12]),
                "wait_channel": wait_channel,
            }
        )
    return rows


def local_database_locks(directory):
    indexed = {}
    sizes = {}
    for path in directory.rglob("*.sqlite*"):
        if path.is_symlink() or not path.is_file():
            continue
        try:
            info = path.stat()
        except FileNotFoundError:
            continue
        file_id = (os.major(info.st_dev), os.minor(info.st_dev), info.st_ino)
        relative = str(path.relative_to(directory))
        indexed[file_id] = relative
        if path.name.endswith("-wal"):
            sizes[relative] = info.st_size
    try:
        text = Path("/proc/locks").read_text()
    except PermissionError:
        return {"wal_bytes": sizes, "locks": None}
    matches = []
    for row in text.splitlines():
        parts = row.split()[1:]
        if not parts:
            continue
        waiting = parts[0] == "->"
        if waiting:
            parts = parts[1:]
        if len(parts) < 5:
            continue
        device = parts[4].split(":")
        if len(device) != 3:
            continue
        file_id = int(device[0], 16), int(device[1], 16), int(device[2])
        if file_id in indexed:
            matches.append(
                {
                    "database": indexed[file_id],
                    "kind": parts[0],
                    "mode": parts[2],
                    "pid": int(parts[3]),
                    "waiting": waiting,
                }
            )
    return {"wal_bytes": sizes, "locks": matches}


def extended_monitor(output):
    # Prove that per-thread sampling works before the conditional SQLite case starts.
    initial = thread_cpu(os.getpid())
    if not initial:
        raise RuntimeError("Per-thread CPU and state sampling unavailable")
    observe.write(output / "thread-sampling-preflight.json", initial)
    original = observe.sample

    def sample(proc, started, stream):
        original(proc, started, stream)
        try:
            threads = thread_cpu(proc.pid)
        except FileNotFoundError:
            return
        with (output / "thread-samples.jsonl").open("a") as extra:
            extra.write(
                json.dumps(
                    {
                        "elapsed_s": round(monotonic() - started, 3),
                        "utc": observe.utc_now(),
                        "threads": threads,
                        **local_database_locks(output / "runtime"),
                    },
                    sort_keys=True,
                )
                + "\n"
            )

    observe.sample = sample


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("shard", choices=("closure-04", "closure-07", "closure-10", "closure-08"))
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    plan = json.loads(PLAN.read_bytes())
    observe.verify_inputs(plan)
    (target,) = [target for target in plan["targets"] if target["shard"] == args.shard]
    if args.verify_only:
        print(f"Verified {len(plan['inputs'])} input files for {args.shard}")
        return 0
    assert observe.F20_EXIT.read_text().strip() == "0"
    assert (DASHBOARD / "e2e.exit").is_file()
    for prior in plan["targets"]:
        if prior == target:
            break
        assert (PRIVATE / prior["shard"] / "verification.json").is_file()
    output = (PRIVATE / target["shard"]).resolve()
    output.mkdir(parents=True, mode=0o700)
    if target["conditional"]:
        extended_monitor(output)
    observe.PLAN = PLAN
    return observe.run(plan | {"nodeid": target["nodeid"]}, output, 0)


if __name__ == "__main__":
    raise SystemExit(main())
