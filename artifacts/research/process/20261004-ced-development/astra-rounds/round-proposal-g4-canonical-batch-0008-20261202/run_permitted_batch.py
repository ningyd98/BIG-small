"""Run serial original G4 trials under an independently pinned batch release."""

import fcntl
import json
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "round-proposal-g4-canonical-offline-batch-20261202"
RESUME = HERE.parent / "round-proposal-g4-canonical-offline-resume-20261202"
sys.path[:0] = [str(HERE), str(PREVIOUS), str(RESUME)]
from batch_gate import (  # noqa: E402
    check_preflight,
    check_space,
    lease,
    read,
    remaining,
    require,
    sha,
    write,
)
from batch_permit import (  # noqa: E402
    admissible_output,
    admitted_row,
    historical_receipts,
    load_permit,
    validate_batch,
)
from run_batch import (  # noqa: E402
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
from run_resume import historical_inventory  # noqa: E402

for module, directory in (
    ("batch_gate", PREVIOUS),
    ("run_batch", PREVIOUS),
    ("batch_permit", HERE),
    ("run_resume", RESUME),
):
    assert Path(sys.modules[module].__file__) == directory / (module + ".py"), module


def run(permit, permit_sha, authority):
    require(
        Path(sys.prefix) == ROOT / ".venv" and sys.flags.isolated and not sys.flags.optimize,
        "the approved Python and normal assertions are required",
    )
    review = load_permit(permit, permit_sha, authority)
    private = admissible_output(permit)
    require(
        all(
            (private / f"{gate}.exit").read_text().strip() == "0"
            for gate in ("green", "regression")
        ),
        "batch test gates are incomplete",
    )
    prepared = read(QUALIFIED / "canonical-review.json")
    generation = PROTOCOL / "generation.json"
    header = read(generation)
    require(
        authority == prepared["h5"] and sha(generation) == prepared["generation_sha256"],
        "qualified H5 changed",
    )
    origin, ledger = Path(header["origin_directory"]), Path(header["allocation_directory"])
    internal_lock = origin.parent / "renderer.lock"
    native = header["native_environment"]
    env = MINIMAL_ENV | native["environment"]
    require(
        ledger == origin / "allocations"
        and private.stat().st_dev == ledger.stat().st_dev
        and not OUTER_LOCK.samefile(internal_lock)
        and time.clock_gettime_ns(time.CLOCK_BOOTTIME) > 0,
        "canonical ledger, renderer leases or BOOTTIME changed",
    )
    require(
        all(sha(Path(name)) == digest for name, digest in native["files"].items()),
        "qualified native library changed",
    )
    py = [sys.executable, "-I", "-B"]
    cli = [
        *py,
        str(RUNTIME / "scripts/generate_rgbd_protocol_evidence.py"),
        "--protocol",
        str(PROTOCOL),
    ]
    with lease(private / "batch.lock"), OUTER_LOCK.open("rb") as outer:
        fcntl.flock(outer, fcntl.LOCK_EX | fcntl.LOCK_NB)
        verified_at = time.monotonic_ns()
        verify_pins(review)
        pools = read(origin / "pools.json")["recovery"]
        schedules = read(origin / "schedules.json")
        approved = validate_batch(review, ledger, pools, schedules)
        initial = review["initial_allocation_sha256"]
        historical_receipts(review, ledger)
        previous = historical_inventory(ledger, review)
        pending = remaining(ledger, private, initial, approved, authority)
        require(pending == approved, "a consumed permit cannot start a new batch")
        free = shutil.disk_usage(private).free
        check_space(free, len(pending))
        write(
            private / "admission-before.json",
            {
                "permit": str(permit),
                "permit_sha256": permit_sha,
                "authority": authority,
                "before_allocation_sha256": initial,
                "historical_raw": previous,
                "free_bytes": free,
                "verification_ns": time.monotonic_ns() - verified_at,
            },
        )
        for index, row in enumerate(pending):
            require(
                load_permit(permit, permit_sha, authority) == review,
                "review changed between trials",
            )
            require(
                remaining(ledger, private, initial, approved, authority) == pending[index:],
                "ledger prefix changed before the next trial",
            )
            check_space(shutil.disk_usage(private).free, len(pending) - index)
            with internal_lock.open("rb") as inner:
                fcntl.flock(inner, fcntl.LOCK_EX | fcntl.LOCK_NB)
            attempted = len(initial) + index
            trial = private / row["id"]
            require(
                admitted_row(review, private, trial, attempted) == row, "row outside approved order"
            )
            trial.mkdir(mode=0o700)
            command = [*cli, "--assignment", row["id"], "--attempt", "1"]
            require(logs(trial, "preflight", command, env) == 0, "canonical preflight failed")
            preflight = read(trial / "preflight.stdout")
            check_preflight(preflight, row, authority, attempted)
            require(
                preflight["row"] == pools[attempted]
                and preflight["fault"] == row["fault"]
                and Path(preflight["input_directory"]) == origin
                and Path(preflight["allocation_directory"]) == ledger,
                "preflight scene, fault or ledger changed",
            )
            print(f"{row['id']} eligible, starting canonical simulation", flush=True)
            native_status = execute(trial, command, authority, env, native["files"])
            require((trial / "raw/result.json").is_file(), f"{row['id']} has no retained result")
            args = [
                *py,
                str(HERE / "read_permitted_trial.py"),
                str(RUNTIME),
                str(PROTOCOL),
                str(trial),
                authority,
                str(attempted),
            ]
            for name in ("cold-a", "cold-b"):
                require(
                    logs(trial, name, [*args, name + ".json", str(permit), permit_sha], MINIMAL_ENV)
                    == 0,
                    f"{name} failed",
                )
            a, b = trial / "cold-a.json", trial / "cold-b.json"
            require(a.read_bytes() == b.read_bytes(), "independent cold receipts differ")
            result = read(a)
            require(result["permit_sha256"] == permit_sha, "readback was not bound to this permit")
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
                native_status == 0 and result["status"] == "PROVEN",
                f"{row['id']} retained {result['status']}",
            )
            require(
                remaining(ledger, private, initial, approved, authority) == pending[index + 1 :],
                "canonical ledger append mismatch",
            )
        verify_pins(review)
        require(
            historical_inventory(ledger, review) == previous, "historical raw inventory changed"
        )


if __name__ == "__main__":
    path, expected_sha256, external_h5 = sys.argv[1:]
    run(Path(path), expected_sha256, external_h5)
