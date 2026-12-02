"""Run the reviewed canonical offline trial through the qualified producer."""

import fcntl
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "round-proposal-g4-independent-native-wall-trial-20261202"))
from run_trial import ROOT, read, read_mapped_libraries, save, sha, verify_runtime  # noqa: E402

CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
PRIVATE = CACHE / "g4-canonical-v5-owner-01"
RUNTIME = PRIVATE / "runtime"
PROTOCOL = PRIVATE / "v5"
OUTPUT = PRIVATE / "raw-attempt-1"
ORIGIN = (
    ROOT
    / "artifacts/research/process/20261004-ced-development/astra-repair-execution"
    / "R07/producer/protocol-final"
)
OUTER_LOCK = (
    ROOT
    / "cache/worktrees/harness-candidate-v10-phase2-20261121"
    / "experiments/results/g1-visibility-pose-repair-20261124/egl.lock"
)
ASSIGNMENT = "recovery-0003"


def frozen_inputs(header):
    assert len(header["predecessor_evidence_hashes"]) == 33
    for name, digest in header["predecessor_evidence_hashes"].items():
        assert sha(Path(name)) == digest, name
    for name, digest in header["payload_hashes"].items():
        assert sha(ORIGIN / name) == digest, name


def run(authority):
    assert Path(sys.prefix) == ROOT / ".venv"
    assert all(
        (PRIVATE / f"{name}.exit").read_text().strip() == "0"
        for name in ("owner-green", "regression", "prepare-v5", "preflight-v5")
    )
    manifest = read(PRIVATE / "runtime.sha256.json")
    assert len(manifest) == 902
    verify_runtime(RUNTIME, manifest)
    sys.path.insert(0, str(RUNTIME / "src"))
    from cloud_edge_robot_arm.research import protocol_generation as gen
    from cloud_edge_robot_arm.simulation.mujoco import training_slot_meter as meter

    imports = {}
    for module in (gen, meter):
        source = Path(module.__file__)
        name = source.relative_to(RUNTIME).as_posix()
        assert sha(source) == manifest[name]
        imports[name] = manifest[name]

    header = read(PROTOCOL / "generation.json")
    assert gen.content_digest(header) == authority
    assert header["execution_enabled"] and header["schema_version"] == "ced.recovery-generation.v5"
    native = header["native_environment"]
    for name, digest in native["files"].items():
        assert sha(Path(name)) == digest, name
    env = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", **native["environment"]}
    prior = read(PRIVATE / "preflight-v5.stdout")
    assert prior["row"] == read(ORIGIN / "pools.json")["recovery"][2]
    schedule = read(ORIGIN / "schedules.json")[ASSIGNMENT]
    assert prior["fault"] == schedule["fault"] and schedule["eligible"] and prior["eligible"]
    assert prior["row"]["assignment_id"] == ASSIGNMENT and prior["attempt"] == 1
    assert prior["wall_contract"] == gen._V3_WALL_CONTRACT
    assert prior["budgets"] == {
        "wall_s": 1800.0,
        "rcap_s": 60.0,
        "retained_bytes": 2**31,
        "min_free_bytes": 10 * 2**30,
    }
    assert (prior["attempted"], prior["unattempted"], prior["actual_calls"]) == (2, 198, 0)
    assert prior["protocol_hash"] == authority and prior["status"] == "PREFLIGHT_ONLY"
    assert Path(prior["input_directory"]) == ORIGIN
    assert Path(prior["allocation_directory"]) == ORIGIN / "allocations"
    assert shutil.disk_usage(PRIVATE).free >= 12 * 2**30
    assert (PRIVATE / "native-launch.json").exists() is False

    cli = [
        sys.executable,
        "-I",
        "-B",
        str(RUNTIME / "scripts/generate_rgbd_protocol_evidence.py"),
        "--protocol",
        str(PROTOCOL),
        "--assignment",
        ASSIGNMENT,
        "--attempt",
        "1",
    ]
    original_lock = ORIGIN.parent / "renderer.lock"
    with OUTER_LOCK.open("rb") as outer, original_lock.open("rb") as original:
        assert not OUTER_LOCK.samefile(original_lock)
        fcntl.flock(outer, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fcntl.flock(original, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fcntl.flock(original, fcntl.LOCK_UN)
        assert not os.path.lexists(OUTPUT)
        assert {path.name for path in (ORIGIN / "allocations").glob("*.json")} == {
            "recovery-0001-attempt-1.json",
            "recovery-0002-attempt-1.json",
        }
        frozen_inputs(header)
        preflight = subprocess.run(cli, cwd=RUNTIME, env=env, capture_output=True)
        with (PRIVATE / "preflight-live.stdout").open("xb") as stdout:
            stdout.write(preflight.stdout)
        with (PRIVATE / "preflight-live.stderr").open("xb") as stderr:
            stderr.write(preflight.stderr)
        preflight.check_returncode()
        assert json.loads(preflight.stdout) == prior

        argv = [
            *cli,
            "--execute-once",
            "--expected-protocol-hash",
            authority,
            "--output",
            str(OUTPUT),
        ]
        save(
            PRIVATE,
            "native-launch.json",
            {
                "argv": argv,
                "cwd": str(RUNTIME),
                "boot_id_sha256": sha(Path("/proc/sys/kernel/random/boot_id")),
                "environment": env,
                "import_hashes": imports,
                "lock_outer": str(OUTER_LOCK),
                "lock_internal": str(original_lock),
                "runtime_manifest_sha256": sha(PRIVATE / "runtime.sha256.json"),
            },
        )
        started = time.clock_gettime_ns(time.CLOCK_BOOTTIME)
        mapped = set()
        with (
            (PRIVATE / "native.stdout").open("xb") as stdout,
            (PRIVATE / "native.stderr").open("xb") as stderr,
            subprocess.Popen(argv, cwd=RUNTIME, env=env, stdout=stdout, stderr=stderr) as child,
        ):
            while child.poll() is None:
                mapped.update(read_mapped_libraries(child.pid))
                time.sleep(0.2)
            status = child.wait()
        with (PRIVATE / "native.exit").open("x") as stream:
            stream.write(f"{status}\n")
        save(
            PRIVATE,
            "process-observed.json",
            {
                "exit": status,
                "process_elapsed_boottime_ns": time.clock_gettime_ns(time.CLOCK_BOOTTIME) - started,
                "mapped_egl_and_mujoco_libraries": sorted(mapped),
            },
        )
    verify_runtime(RUNTIME, manifest)
    frozen_inputs(header)
    return status


if __name__ == "__main__":
    raise SystemExit(run(sys.argv[1]))
