"""Launch the preregistered first batch serially through the existing v5 CLI."""

import fcntl
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from batch_gate import (  # noqa: E402
    check_preflight,
    check_space,
    inventory,
    lease,
    read,
    remaining,
    sha,
    write,
)

ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
QUALIFIED = CACHE / "g4-canonical-v5-owner-01"
PRIVATE = CACHE / "g4-canonical-offline-batch-01"
RUNTIME = QUALIFIED / "runtime"
PROTOCOL = QUALIFIED / "v5"
OUTER_LOCK = (
    ROOT
    / "cache/worktrees/harness-candidate-v10-phase2-20261121"
    / "experiments/results/g1-visibility-pose-repair-20261124/egl.lock"
)
MINIMAL_ENV = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"}


def verify_pins(review):
    for name, digest in review["input_sha256"].items():
        assert sha(ROOT / name) == digest, name
    baseline = read(QUALIFIED / "runtime.sha256.json")
    assert {name: info["sha256"] for name, info in inventory(RUNTIME).items()} == baseline


def logs(directory, name, argv, env):
    with (
        (directory / f"{name}.stdout").open("xb") as out,
        (directory / f"{name}.stderr").open("xb") as err,
    ):
        done = subprocess.run(argv, cwd=RUNTIME, env=env, stdout=out, stderr=err, check=False)
    (directory / f"{name}.exit").write_text(f"{done.returncode}\n")
    return done.returncode


def mapped_paths(pid):
    try:
        content = Path(f"/proc/{pid}/maps").read_text().splitlines()
    except (FileNotFoundError, ProcessLookupError):
        return set()
    paths = (line[line.index("/") :] for line in content if "/" in line)
    return {
        name
        for name in paths
        if any(part in name.lower() for part in ("libegl", "libgl", "libmujoco", "_dri.so"))
    }


def execute(trial, cli, authority, env, native):
    argv = [
        *cli,
        "--execute-once",
        "--expected-protocol-hash",
        authority,
        "--output",
        str(trial / "raw"),
    ]
    write(
        trial / "launch.json",
        {
            "argv": argv,
            "cwd": str(RUNTIME),
            "environment": env,
            "generation_sha256": sha(PROTOCOL / "generation.json"),
            "boot_id_sha256": sha(Path("/proc/sys/kernel/random/boot_id")),
        },
    )
    started = time.clock_gettime_ns(time.CLOCK_BOOTTIME)
    mapped = set()
    with (
        (trial / "native.stdout").open("xb") as stdout,
        (trial / "native.stderr").open("xb") as stderr,
        subprocess.Popen(argv, cwd=RUNTIME, env=env, stdout=stdout, stderr=stderr) as child,
    ):
        while child.poll() is None:
            mapped.update(mapped_paths(child.pid))
            time.sleep(0.2)
        status = child.wait()
    (trial / "native.exit").write_text(f"{status}\n")
    write(
        trial / "process.json",
        {
            "exit": status,
            "elapsed_boottime_ns": time.clock_gettime_ns(time.CLOCK_BOOTTIME) - started,
            "mapped_native_libraries": sorted(mapped),
            "free_bytes_after": shutil.disk_usage(PRIVATE).free,
        },
    )
    assert sum(name in native for name in mapped) >= 4
    assert all(sha(Path(name)) == native[name] for name in mapped if name in native)
    return status


def run(authority):
    assert Path(sys.prefix) == ROOT / ".venv"
    assert all(
        (PRIVATE / f"{gate}.exit").read_text().strip() == "0" for gate in ("green", "regression")
    )
    review = read(HERE / "plan.json")
    prepared = read(QUALIFIED / "canonical-review.json")
    assert authority == prepared["h5"]
    header = read(PROTOCOL / "generation.json")
    origin = Path(header["origin_directory"])
    ledger = Path(header["allocation_directory"])
    assert ledger == origin / "allocations"
    original_lock = origin.parent / "renderer.lock"
    native = header["native_environment"]
    env = MINIMAL_ENV | native["environment"]
    approved = review["first_batch"]
    assert [row["id"] for row in approved] == [f"recovery-{n:04d}" for n in range(4, 8)]
    initial = {
        Path(name).name: digest
        for name, digest in review["input_sha256"].items()
        if (ROOT / name).parent == ledger
    }
    assert set(initial) == {f"recovery-{index:04d}-attempt-1.json" for index in range(1, 4)}
    for name, digest in native["files"].items():
        assert sha(Path(name)) == digest
    assert sha(PROTOCOL / "generation.json") == prepared["generation_sha256"]
    assert not OUTER_LOCK.samefile(original_lock)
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
        pending = remaining(ledger, PRIVATE, initial, approved, authority)
        for index, row in enumerate(pending):
            check_space(shutil.disk_usage(PRIVATE).free, len(pending) - index)
            assert shutil.disk_usage(ledger).total == shutil.disk_usage(PRIVATE).total
            assert ledger.stat().st_dev == PRIVATE.stat().st_dev
            with original_lock.open("rb") as inner:
                fcntl.flock(inner, fcntl.LOCK_EX | fcntl.LOCK_NB)
            trial = PRIVATE / row["id"]
            trial.mkdir(mode=0o700)
            attempt_cli = [*cli, "--assignment", row["id"], "--attempt", "1"]
            assert logs(trial, "preflight", attempt_cli, env) == 0
            preflight = read(trial / "preflight.stdout")
            attempted = len(initial) + len(approved) - len(pending) + index
            check_preflight(preflight, row, authority, attempted)
            assert Path(preflight["input_directory"]) == origin
            assert Path(preflight["allocation_directory"]) == ledger
            print(f"{row['id']} eligible, starting canonical simulation", flush=True)
            status = execute(trial, attempt_cli, authority, env, native["files"])
            if not (trial / "raw/result.json").is_file():
                raise RuntimeError(
                    f"{row['id']} stopped before a retained terminal result ({status})"
                )
            arguments = [
                *py,
                str(HERE / "read_batch_trial.py"),
                str(RUNTIME),
                str(PROTOCOL),
                str(trial),
                authority,
                str(attempted),
            ]
            for name in ("cold-a", "cold-b"):
                assert logs(trial, name, [*arguments, name + ".json"], MINIMAL_ENV) == 0
            a, b = trial / "cold-a.json", trial / "cold-b.json"
            assert a.read_bytes() == b.read_bytes()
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
            if status != 0 or result["status"] != "PROVEN":
                raise RuntimeError(f"{row['id']} retained {result['status']}; new review required")
            after = remaining(ledger, PRIVATE, initial, approved, authority)
            assert after == pending[index + 1 :]
        verify_pins(review)


if __name__ == "__main__":
    run(sys.argv[1])
