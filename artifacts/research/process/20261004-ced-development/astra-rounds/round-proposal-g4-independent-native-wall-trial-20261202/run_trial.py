"""Run the sole independent development allocation through the normal producer."""

import fcntl
import hashlib
import importlib.metadata
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from contextlib import ExitStack
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
R07 = Path("artifacts/research/process/20261004-ced-development/astra-repair-execution/R07")
ENV = {"PATH": os.defpath, "LANG": "C.UTF-8", "MUJOCO_GL": "egl", "PYOPENGL_PLATFORM": "egl"}
PACKAGES = {"mujoco": "3.3.7", "numpy": "2.5.3", "pillow": "12.3.0", "pydantic": "2.13.5"}


def read(path):
    return json.loads(path.read_bytes())


def save(directory, name, data):
    with (directory / name).open("x") as stream:
        json.dump(data, stream, indent=2, sort_keys=True)
        stream.write("\n")


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_runtime(runtime, manifest):
    actual = set()
    for path in runtime.rglob("*"):
        assert not path.is_symlink(), path
        if path.is_file():
            relative = path.relative_to(runtime).as_posix()
            assert sha(path) == manifest[relative], path
            actual.add(relative)
        else:
            assert path.is_dir(), path
    assert actual == manifest.keys()


def read_mapped_libraries(process_id):
    try:
        maps = Path(f"/proc/{process_id}/maps").read_text()
    except (FileNotFoundError, ProcessLookupError, PermissionError):
        return set()
    paths = set()
    for line in maps.splitlines():
        index = line.find("/")
        if index >= 0:
            path = line[index:]
            if any(name in path.lower() for name in ("libegl", "libmujoco", "libgl", "_dri.so")):
                paths.add(path)
    return paths


def run():
    registration = read(HERE / "plan.json")
    private = ROOT / registration["private_namespace"]
    runtime = private / "runtime"
    previous = ROOT / registration["source"]
    manifest = read(private / "runtime-expanded.sha256.json")
    assert len(manifest) == 899 and platform.python_version() == "3.12.3"
    assert Path(sys.prefix) == ROOT / ".venv"
    packages = {name: importlib.metadata.version(name) for name in PACKAGES}
    assert packages == PACKAGES
    verify_runtime(runtime, manifest)
    selected = read(private / "selection-audit.json")
    assert selected["assignment_id"] == "recovery-0001"
    authority = (private / "protocol-digests.txt").read_text().splitlines()[2]
    origin = private / "v1"
    protocol = private / "v3-archive-inputs-01"
    attempt = private / "raw-attempt-1"
    cli = runtime / "scripts/generate_rgbd_protocol_evidence.py"
    arguments = [
        str(cli),
        "--protocol",
        str(protocol),
        "--assignment",
        "recovery-0001",
        "--attempt",
        "1",
    ]
    exec_args = [
        *arguments,
        "--expected-protocol-hash",
        authority,
        "--execute-once",
        "--output",
        str(attempt),
    ]
    command = [sys.executable, "-I", "-B"]
    outer = previous / "experiments/results/g1-visibility-pose-repair-20261124/egl.lock"
    original = ROOT / R07 / "producer/renderer.lock"
    own = private / "renderer.lock"
    assert not os.path.lexists(own)
    with ExitStack() as stack:
        locks = [stack.enter_context(path.open("rb")) for path in (outer, original)]
        identities = [
            (os.fstat(lock.fileno()).st_dev, os.fstat(lock.fileno()).st_ino) for lock in locks
        ]
        assert len(set(identities)) == 2
        for lock in locks:
            fcntl.flock(lock, fcntl.LOCK_EX)
        assert not os.path.lexists(own) and not os.path.lexists(attempt)
        assert not (origin / "allocations").exists()
        pre = subprocess.run(command + arguments, cwd=runtime, env=ENV, capture_output=True)
        with (private / "preflight-live.stdout").open("xb") as stream:
            stream.write(pre.stdout)
        with (private / "preflight-live.stderr").open("xb") as stream:
            stream.write(pre.stderr)
        (private / "preflight-live.exit").write_text(f"{pre.returncode}\n")
        pre.check_returncode()
        plan = json.loads(pre.stdout)
        assert plan["status"] == "PREFLIGHT_ONLY" and plan["eligible"] is True
        assert plan["row"]["scene_hash"] == selected["scene_hash"]
        assert (
            plan["protocol_hash"] == authority
            and plan["wall_contract"]["clock"] == "CLOCK_BOOTTIME"
        )
        assert plan["attempt"] == 1 and plan["attempted"] == plan["actual_calls"] == 0
        assert plan["unattempted"] == plan["denominator"] == 200
        assert plan["allocation_directory"] == str(origin / "allocations")
        budgets = plan["budgets"]
        assert budgets == {
            "min_free_bytes": 10 * 2**30,
            "rcap_s": 60.0,
            "retained_bytes": 2**31,
            "wall_s": 1800.0,
        }
        assert (
            shutil.disk_usage(private).free >= budgets["min_free_bytes"] + budgets["retained_bytes"]
        )
        clock_start = time.clock_gettime_ns(time.CLOCK_BOOTTIME)
        assert clock_start > 0
        actual_command = [*command, "-v", *exec_args]
        save(
            private,
            "native-launch.json",
            {
                "argv": actual_command,
                "cwd": str(runtime),
                "env": ENV,
                "packages": packages,
                "boot_id_sha256": sha(Path("/proc/sys/kernel/random/boot_id")),
                "locks": [
                    {"path": str(path), "device_inode": identity}
                    for path, identity in zip((outer, original), identities, strict=True)
                ],
                "own_producer_lock": str(own),
            },
        )
        libraries = set()
        with (
            (private / "native.stdout").open("xb") as out,
            (private / "native.stderr").open("xb") as err,
            subprocess.Popen(actual_command, cwd=runtime, env=ENV, stdout=out, stderr=err) as child,
        ):
            (private / "native.pid").write_text(f"{child.pid}\n")
            while child.poll() is None:
                libraries.update(read_mapped_libraries(child.pid))
                time.sleep(0.5)
            code = child.wait()
        clock_elapsed = time.clock_gettime_ns(time.CLOCK_BOOTTIME) - clock_start
        (private / "native.exit").write_text(f"{code}\n")
        save(
            private,
            "process-observed.json",
            {
                "exit": code,
                "process_elapsed_boottime_ns": clock_elapsed,
                "mapped_egl_and_mujoco_libraries": sorted(libraries),
            },
        )
    verify_runtime(runtime, manifest)
    return code


if __name__ == "__main__":
    raise SystemExit(run())
