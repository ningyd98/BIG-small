"""Collect file and lock metadata from the existing SQLite UTC run without opening its databases."""

import hashlib
import json
import os
import stat
import time
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASE = Path(
    "cache/research/proposal-all-tests-sol62-20261130/closure-remaining-retests-01/closure-08"
)
DATABASES = tuple(
    name + suffix for name in ("runtime.db", "events.db") for suffix in ("", "-wal", "-shm")
)
PROC = Path("/proc")


def read(path):
    return json.loads(path.read_bytes())


def verify(plan):
    for item in plan["inputs"]:
        path = Path(item["path"])
        value = path.read_bytes()
        assert len(value) == item["bytes"] and hashlib.sha256(value).hexdigest() == item["sha256"]
    prefix = plan["append_only_prefix"]
    with Path(prefix["path"]).open("rb") as stream:
        original = stream.read(prefix["bytes"])
    assert hashlib.sha256(original).hexdigest() == prefix["sha256"]


def locate_target(argv, pid):
    expected = tuple(os.fsencode(value) for value in argv)
    matches = []
    for path in PROC.iterdir():
        if not path.name.isdecimal():
            continue
        try:
            actual = tuple((path / "cmdline").read_bytes().rstrip(b"\0").split(b"\0"))
            if actual != expected:
                continue
            status = (path / "status").read_text().splitlines()
            namespace_pids = next(line.split()[1:] for line in status if line.startswith("NSpid:"))
            process = (path / "stat").read_text().rsplit(")", 1)[1].split()
            if int(namespace_pids[-1]) == pid:
                matches.append((int(path.name), int(process[19]), (path / "ns/pid").stat().st_ino))
        except (OSError, StopIteration, IndexError, ValueError):
            continue
    return matches[0] if len(matches) == 1 else None


def files_at_sample():
    base = CASE / "basetemp" / "test_local_new_schema_ignores_0"
    inventory = {}
    keys = {}
    for stage in ("sqlite-1", "sqlite1", "sqlite-bound"):
        folder = base / stage
        if not folder.is_dir() or folder.resolve() != folder.absolute():
            continue
        for name in DATABASES:
            path = folder / name
            relative = str(path.relative_to(CASE))
            try:
                info = path.lstat()
            except FileNotFoundError:
                inventory[relative] = None
                continue
            if not stat.S_ISREG(info.st_mode):
                inventory[relative] = {"status": "NOT_REGULAR"}
                continue
            key = (os.major(info.st_dev), os.minor(info.st_dev), info.st_ino)
            keys[key] = relative
            inventory[relative] = {
                "major": key[0],
                "minor": key[1],
                "inode": key[2],
                "size_bytes": info.st_size,
            }
    return inventory, keys


def select_locks(keys, host_pid):
    matches = []
    try:
        with (PROC / "locks").open() as stream:
            for line in stream:
                row = line.split()[1:]
                waiting = row[0] == "->"
                if waiting:
                    row = row[1:]
                if len(row) != 7:
                    continue
                major, minor, inode = row[4].split(":")
                file = keys.get((int(major, 16), int(minor, 16), int(inode)))
                if file is not None:
                    pid = int(row[3])
                    matches.append(
                        {
                            "file": file,
                            "kind": row[0],
                            "mode": row[2],
                            "owner_pid": pid,
                            "owner_is_test": pid == host_pid if host_pid else None,
                            "range": row[5:7],
                            "waiting": waiting,
                        }
                    )
    except PermissionError:
        return "UNREADABLE", []
    return "READABLE", matches


def still_alive(binding):
    if binding is None:
        return True
    pid, start_ticks, _ = binding
    try:
        row = (PROC / str(pid) / "stat").read_text().rsplit(")", 1)[1].split()
    except FileNotFoundError:
        return False
    return row[0] != "Z" and int(row[19]) == start_ticks


def main():
    plan = read(HERE / "plan.json")
    verify(plan)
    intent = read(CASE / "launch-intent.json")
    identity = read(CASE / "process.json")
    started = datetime.fromisoformat(intent["start_utc"])
    anchor = time.monotonic()
    end = anchor + max(0, 900 - (datetime.now(UTC) - started).total_seconds())
    binding = locate_target(intent["argv"], identity["pid"])
    output = CASE.parent / "closure-08.sqlite-metadata-supplement-01.jsonl"
    with output.open("x") as stream:
        while not (CASE / "verification.json").exists() and time.monotonic() < end:
            if not still_alive(binding):
                break
            instant = datetime.now(UTC)
            inventory, keys = files_at_sample()
            state, locks = select_locks(keys, binding[0] if binding else None)
            _, check = files_at_sample()
            stream.write(
                json.dumps(
                    {
                        "utc": instant.isoformat(),
                        "elapsed_s": (instant - started).total_seconds(),
                        "offset_monotonic_s": time.monotonic() - anchor,
                        "pid_namespace_verified": binding is not None,
                        "locks_visibility": state,
                        "files": inventory,
                        "locks": locks,
                        "concurrent_inode_change": keys != check,
                    },
                    sort_keys=True,
                )
                + "\n"
            )
            stream.flush()
            time.sleep(min(30, max(0, end - time.monotonic())))


if __name__ == "__main__":
    main()
