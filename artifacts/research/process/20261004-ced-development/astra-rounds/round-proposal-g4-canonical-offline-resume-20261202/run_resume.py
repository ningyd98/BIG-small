"""Admit only the next two original G4 trials through the existing v5 CLI."""

import fcntl
import json
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "round-proposal-g4-canonical-offline-batch-20261202"
sys.path.insert(0, str(PREVIOUS))

from batch_gate import (  # noqa: E402
    check_preflight,
    check_space,
    inventory,
    lease,
    read,
    remaining,
    require,
    sha,
    write,
)
from run_batch import (  # noqa: E402
    CACHE,
    MINIMAL_ENV,
    OUTER_LOCK,
    PROTOCOL,
    QUALIFIED,
    ROOT,
    RUNTIME,
    execute,
    logs,
    verify_pins,
)

PRIVATE = CACHE / "g4-canonical-offline-resume-01"
PERMITTED = (
    ("recovery-0006", "SENSOR_RTT100", -1.0),
    ("recovery-0007", "SENSOR_RTT300", 1.0),
)
HISTORICAL = {
    "recovery-0001": "PROVEN",
    "recovery-0002": "FAILED",
    "recovery-0003": "PROVEN",
    "recovery-0004": "PROVEN",
    "recovery-0005": "FAILED",
}


def validate_registration(review, authority, ledger, pools, schedules):
    require(authority == review["h5"], "external authority differs from the reviewed H5")
    approved = review["first_batch"]
    require(
        [(row["id"], row["stratum"], row["direction_y"]) for row in approved] == list(PERMITTED)
        and all(type(row["attempt"]) is int and row["attempt"] == 1 for row in approved),
        "permit must cover 0006/1 then 0007/1",
    )
    order = [f"recovery-{index:04d}" for index in range(1, 201)]
    require(
        [row["assignment_id"] for row in pools] == order and set(schedules) == set(order),
        "canonical pool or schedule order differs",
    )
    for row, frozen in zip(approved, pools[5:7], strict=True):
        fault = {
            "fault_type": "TARGET_MOTION",
            "parameters": {"direction_y": row["direction_y"], "duration_s": 1.0, "speed_m_s": 0.02},
        }
        require(
            (row["id"], row["stratum"], row["scene_hash"])
            == (frozen["assignment_id"], frozen["stratum_id"], frozen["scene_hash"])
            and schedules[row["id"]] == {"eligible": True, "fault": fault},
            "reviewed assignment differs from the original pool or schedule",
        )

    initial = review["initial_allocation_sha256"]
    require(
        review["initial_status"] == HISTORICAL
        and set(initial) == {f"{name}-attempt-1.json" for name in HISTORICAL},
        "historical prefix or status review differs",
    )
    for name, status in HISTORICAL.items():
        allocation = ledger / f"{name}-attempt-1.json"
        require(
            allocation.is_file() and sha(allocation) == initial[allocation.name],
            "historical allocation bytes changed",
        )
        record = read(allocation)
        require(
            record["assignment_id"] == name
            and record["attempt"] == 1
            and read(Path(record["output"]) / "result.json")["status"] == status,
            f"historical result status changed for {name}",
        )
    return approved


def next_rows(ledger, output, review, approved):
    return remaining(ledger, output, review["initial_allocation_sha256"], approved, review["h5"])


def admit_preflight(preflight, row, frozen, authority, count, origin, ledger):
    check_preflight(preflight, row, authority, count)
    require(
        preflight["row"] == frozen
        and preflight["row"]["scene_hash"] == row["scene_hash"]
        and Path(preflight["input_directory"]) == origin
        and Path(preflight["allocation_directory"]) == ledger,
        "preflight scene or ledger differs from the original registration",
    )


def historical_inventory(ledger, review):
    retained = {}
    for name in review["initial_allocation_sha256"]:
        raw = Path(read(ledger / name)["output"])
        files = inventory(raw)
        result = read(raw / "result.json")
        require(
            result["payload_hashes"]
            == {name: info["sha256"] for name, info in files.items() if name != "result.json"},
            f"historical raw evidence changed for {name}",
        )
        retained[name] = files
    return retained


def run(authority):
    require(
        Path(sys.prefix) == ROOT / ".venv" and sys.flags.isolated and not sys.flags.optimize,
        "the approved Python and normal assertions are required",
    )
    require(
        all(
            (PRIVATE / f"{name}.exit").read_text().strip() == "0"
            for name in ("green", "regression")
        ),
        "resume test gates are incomplete",
    )
    review = read(HERE / "plan.json")
    prepared = read(QUALIFIED / "canonical-review.json")
    header_path = PROTOCOL / "generation.json"
    header = read(header_path)
    require(
        authority == review["h5"] == prepared["h5"]
        and sha(header_path) == prepared["generation_sha256"],
        "existing generation or external authority changed",
    )
    origin, ledger = Path(header["origin_directory"]), Path(header["allocation_directory"])
    original_lock = origin.parent / "renderer.lock"
    require(
        ledger == origin / "allocations"
        and ledger.stat().st_dev == PRIVATE.stat().st_dev
        and not OUTER_LOCK.samefile(original_lock),
        "ledger, private storage or renderer locking changed",
    )
    native = header["native_environment"]
    for name, digest in native["files"].items():
        require(sha(Path(name)) == digest, f"native runtime evidence changed: {name}")
    env = MINIMAL_ENV | native["environment"]
    require(time.clock_gettime_ns(time.CLOCK_BOOTTIME) > 0, "BOOTTIME unavailable")
    py = [sys.executable, "-I", "-B"]
    cli = [
        *py,
        str(RUNTIME / "scripts/generate_rgbd_protocol_evidence.py"),
        "--protocol",
        str(PROTOCOL),
    ]
    with lease(PRIVATE / "batch.lock"), OUTER_LOCK.open("rb") as outer:
        fcntl.flock(outer, fcntl.LOCK_EX | fcntl.LOCK_NB)
        verify_pins(review)
        pools = read(origin / "pools.json")["recovery"]
        schedules = read(origin / "schedules.json")
        approved = validate_registration(review, authority, ledger, pools, schedules)
        pending = next_rows(ledger, PRIVATE, review, approved)
        require(pending == approved, "this run requires an unconsumed 0006/0007 permit")
        prior = historical_inventory(ledger, review)
        write(
            PRIVATE / "admission-before.json",
            {
                "authority": authority,
                "review_sha256": sha(HERE / "plan.json"),
                "before_allocation_sha256": review["initial_allocation_sha256"],
                "historical_raw": prior,
                "free_bytes": shutil.disk_usage(PRIVATE).free,
            },
        )
        for index, row in enumerate(approved):
            check_space(shutil.disk_usage(PRIVATE).free, len(approved) - index)
            with original_lock.open("rb") as inner:
                fcntl.flock(inner, fcntl.LOCK_EX | fcntl.LOCK_NB)
            trial = PRIVATE / row["id"]
            trial.mkdir(mode=0o700)
            attempt_cli = [*cli, "--assignment", row["id"], "--attempt", "1"]
            require(logs(trial, "preflight", attempt_cli, env) == 0, "canonical preflight failed")
            preflight = read(trial / "preflight.stdout")
            count = len(HISTORICAL) + index
            admit_preflight(preflight, row, pools[count], authority, count, origin, ledger)
            print(f"{row['id']} eligible, starting canonical simulation", flush=True)
            status = execute(trial, attempt_cli, authority, env, native["files"])
            require((trial / "raw/result.json").is_file(), f"{row['id']} has no retained result")
            args = [
                *py,
                str(PREVIOUS / "read_batch_trial.py"),
                str(RUNTIME),
                str(PROTOCOL),
                str(trial),
                authority,
                str(count),
            ]
            for name in ("cold-a", "cold-b"):
                require(
                    logs(trial, name, [*args, name + ".json"], MINIMAL_ENV) == 0, f"{name} failed"
                )
            a, b = trial / "cold-a.json", trial / "cold-b.json"
            require(a.read_bytes() == b.read_bytes(), "independent cold receipts differ")
            result = read(a)
            print(
                json.dumps(
                    {
                        "assignment": row["id"],
                        "status": result["status"],
                        "wall_upper_ns": result["wall"]["fault_to_terminal_upper_ns"],
                        "readback_sha256": sha(a),
                    }
                ),
                flush=True,
            )
            require(
                status == 0 and result["status"] == "PROVEN",
                f"{row['id']} retained {result['status']}",
            )
            require(
                next_rows(ledger, PRIVATE, review, approved) == approved[index + 1 :],
                "appended allocation does not match the reviewed order",
            )
        verify_pins(review)
        require(historical_inventory(ledger, review) == prior, "historical raw inventory changed")


if __name__ == "__main__":
    run(sys.argv[1])
