"""Admission and retained-evidence checks for serial canonical G4 trials."""

import fcntl
import hashlib
import json
import os
import stat
from contextlib import contextmanager

BUDGET = {
    "wall_s": 1800.0,
    "rcap_s": 60.0,
    "retained_bytes": 2**31,
    "min_free_bytes": 10 * 2**30,
}
DERIVED_RESERVE = 64 * 2**20


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def plain(path):
    require(not any(p.is_symlink() for p in (path, *path.parents)), f"symlink forbidden: {path}")


def sha(path):
    plain(path)
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    plain(path)
    return json.loads(path.read_bytes())


def write(path, record):
    plain(path)
    with path.open("x") as stream:
        json.dump(record, stream, sort_keys=True, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())


def inventory(root):
    plain(root)
    require(root.is_dir(), "retained output is missing")
    files = {}
    for path in sorted(root.rglob("*")):
        plain(path)
        info = path.stat()
        if stat.S_ISREG(info.st_mode):
            files[path.relative_to(root).as_posix()] = {"sha256": sha(path), "bytes": info.st_size}
        else:
            require(stat.S_ISDIR(info.st_mode), f"invalid retained output member: {path}")
    return files


def check_preflight(plan, row, authority, attempted):
    expected_fields = {
        "schema_version": "ced.recovery-generation.v5",
        "status": "PREFLIGHT_ONLY",
        "protocol_hash": authority,
        "attempt": 1,
        "denominator": 200,
        "attempted": attempted,
        "unattempted": 200 - attempted,
        "actual_calls": 0,
        "budgets": BUDGET,
    }
    expected_fault = {
        "fault_type": "TARGET_MOTION",
        "parameters": {"direction_y": row["direction_y"], "duration_s": 1.0, "speed_m_s": 0.02},
    }
    require(
        all(plan.get(name) == value for name, value in expected_fields.items())
        and plan.get("eligible") is True
        and plan.get("row", {}).get("assignment_id") == row["id"]
        and plan["row"].get("stratum_id") == row["stratum"]
        and plan.get("fault") == expected_fault,
        "canonical preflight differs from reviewed trial",
    )


def check_space(free_bytes, trials_left):
    required = BUDGET["min_free_bytes"] + trials_left * BUDGET["retained_bytes"] + DERIVED_RESERVE
    require(free_bytes >= required, f"insufficient free space: need {required}, have {free_bytes}")


def remaining(ledger, output, initial, approved, authority):
    plain(ledger)
    plain(output)
    names = {path.name for path in ledger.glob("*.json")}
    require(
        set(initial) <= names
        and all(sha(ledger / name) == digest for name, digest in initial.items()),
        "historical allocation bytes changed",
    )
    slots = [f"{row['id']}-attempt-1.json" for row in approved]
    used = names - set(initial)
    require(
        used == set(slots[: len(used)]), "ledger does not follow the approved allocation prefix"
    )
    for name, row in zip(slots, approved, strict=True):
        trial = output / row["id"]
        if name not in used:
            require(not os.path.lexists(trial), f"output already exists: {trial}")
            continue
        raw = trial / "raw"
        a, b = trial / "cold-a.json", trial / "cold-b.json"
        for path in (raw, a, b):
            plain(path)
        require(a.is_file() and b.is_file(), f"missing independent proof for {row['id']}")
        allocation = ledger / name
        expected = {
            "assignment_id": row["id"],
            "attempt": 1,
            "state": "ALLOCATED",
            "protocol_hash": authority,
            "output": str(raw),
        }
        require(read(allocation) == expected, f"allocation differs from {row['id']} binding")
        receipt = read(a)
        require(
            a.read_bytes() == b.read_bytes()
            and receipt["status"] == "PROVEN"
            and receipt["assignment_id"] == row["id"]
            and receipt["protocol_hash"] == authority
            and receipt["allocation_sha256"] == sha(allocation)
            and receipt["raw_inventory"] == inventory(raw),
            f"independent evidence missing or changed for {row['id']}",
        )
    return list(approved[len(used) :])


@contextmanager
def lease(path):
    plain(path)
    descriptor = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
