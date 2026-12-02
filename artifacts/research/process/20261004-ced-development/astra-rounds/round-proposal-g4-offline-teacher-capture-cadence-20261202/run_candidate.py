"""Launch the measured capture-cadence candidate as one independent v3 case."""

import fcntl
import json
import os
import shutil
import subprocess
import sys
import time
from contextlib import ExitStack
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "round-proposal-g4-independent-native-wall-trial-20261202"))

from run_trial import (  # noqa: E402
    R07,
    ROOT,
    read,
    read_mapped_libraries,
    save,
    sha,
    verify_runtime,
)

CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
CANDIDATE = CACHE / "g4-native-cadence-candidate-20261202-01"
PREVIOUS = CACHE / "g4-native-independent-development-20261202-01"
NESTED = ROOT / "cache/worktrees/harness-candidate-v10-phase2-20261121"
ENV = {
    "PATH": os.defpath,
    "LANG": "C.UTF-8",
    "MUJOCO_GL": "egl",
    "PYOPENGL_PLATFORM": "egl",
    "LIBGL_ALWAYS_SOFTWARE": "1",
    "__EGL_VENDOR_LIBRARY_FILENAMES": "/usr/share/glvnd/egl_vendor.d/50_mesa.json",
}


def pool_identities(pools, physical_key):
    rows = [row for pool, items in pools.items() if not pool.startswith("_") for row in items]
    assert len(rows) == 3260
    groups = {row["scene"]["group_id"] for row in rows}
    scenes = {row["scene_hash"] for row in rows}
    physical = {physical_key(row["scene"]["scene_parameters"]) for row in rows}
    assert len(groups) == len(scenes) == len(physical) == 3260 and None not in physical
    return groups, scenes, physical


def select(runtime):
    sys.path.insert(0, str(runtime / "src"))
    from cloud_edge_robot_arm.research import protocol_generation as generation

    assert Path(generation.__file__).resolve().is_relative_to(runtime)
    origin = CANDIDATE / "v1"
    prior = read(PREVIOUS / "v1/pools.json")
    original = read(ROOT / R07 / "producer/protocol-final/pools.json")
    pools = read(origin / "pools.json")
    history = read(origin / "history.json")
    assert (
        history["complete"] and not history["unresolved_groups"] and len(history["entries"]) == 34
    )
    assert all(sha(Path(item["path"])) == item["sha256"] for item in history["entries"])
    ids = pool_identities(pools, generation._physical_key)
    historic_sets = (
        set(history["group_ids"]),
        set(history["scene_hashes"]),
        set(history["physical_keys"]),
    )
    assert all(not current & historic for current, historic in zip(ids, historic_sets, strict=True))
    for old in (prior, original):
        known = pool_identities(old, generation._physical_key)
        assert all(
            old_ids <= historic for old_ids, historic in zip(known, historic_sets, strict=True)
        )

    schedules = read(origin / "schedules.json")
    eligible = [row for row in pools["recovery"] if schedules[row["assignment_id"]]["eligible"]]
    row = eligible[0]
    params = row["scene"]["scene_parameters"]
    assert params["depth_noise_m"] == 0.0
    pair = read(PREVIOUS / "cloud-pair-geometry-exclusion.json")["geometry"]
    assert params["target"]["position"] != pair["object_position_m"]
    selection = {
        "assignment_id": row["assignment_id"],
        "group_id": row["scene"]["group_id"],
        "scene_hash": row["scene_hash"],
        "fixed_eligible_rank": 1,
        "eligible_rows": len(eligible),
        "independent_scenes": 3260,
        "locked_historical_sources": len(history["entries"]),
        "intersection_counts": {"group": 0, "scene": 0, "physical": 0},
        "pools_sha256": sha(origin / "pools.json"),
        "history_sha256": sha(origin / "history.json"),
    }
    save(CANDIDATE, "selection.json", selection)
    return selection


def run():
    runtime = CANDIDATE / "runtime"
    manifest = read(CANDIDATE / "runtime.sha256.json")
    verify_runtime(runtime, manifest)
    previous = read(PREVIOUS / "runtime-expanded.sha256.json")
    assert manifest.keys() == previous.keys()
    assert [name for name in manifest if manifest[name] != previous[name]] == [
        "src/cloud_edge_robot_arm/research/protocol_generation.py"
    ]
    assert (CANDIDATE / "gate-green.exit").read_text().strip() == "0"
    assert (CANDIDATE / "regression-flat.exit").read_text().strip() == "0"

    selected = select(runtime)
    protocol = CANDIDATE / "v3"
    authority = (CANDIDATE / "protocol-digests.txt").read_text().splitlines()[2]
    attempt = CANDIDATE / "raw-attempt-1"
    allocations = CANDIDATE / "v1/allocations"
    cli = runtime / "scripts/generate_rgbd_protocol_evidence.py"
    arguments = [
        str(cli),
        "--protocol",
        str(protocol),
        "--assignment",
        selected["assignment_id"],
        "--attempt",
        "1",
    ]
    command = [sys.executable, "-I", "-B"]
    own = CANDIDATE / "renderer.lock"
    outer = (
        NESTED / "experiments/results/g1-visibility-pose-repair-20261124/egl.lock",
        ROOT / R07 / "producer/renderer.lock",
    )
    with ExitStack() as stack:
        handles = [stack.enter_context(path.open("rb")) for path in outer]
        identities = {
            (os.fstat(handle.fileno()).st_dev, os.fstat(handle.fileno()).st_ino)
            for handle in handles
        }
        assert len(identities) == 2
        for handle in handles:
            fcntl.flock(handle, fcntl.LOCK_EX)
        assert not any(os.path.lexists(path) for path in (own, allocations, attempt))
        preflight = subprocess.run(command + arguments, cwd=runtime, env=ENV, capture_output=True)
        with (CANDIDATE / "preflight-live.stdout").open("xb") as out:
            out.write(preflight.stdout)
        with (CANDIDATE / "preflight-live.stderr").open("xb") as out:
            out.write(preflight.stderr)
        (CANDIDATE / "preflight-live.exit").write_text(f"{preflight.returncode}\n")
        preflight.check_returncode()
        plan = json.loads(preflight.stdout)
        assert plan["protocol_hash"] == authority and plan["status"] == "PREFLIGHT_ONLY"
        assert plan["eligible"] is True and plan["attempt"] == 1
        assert plan["row"]["scene_hash"] == selected["scene_hash"]
        assert plan["allocation_directory"] == str(allocations)
        assert plan["attempted"] == plan["actual_calls"] == 0 and plan["unattempted"] == 200
        assert plan["wall_contract"]["clock"] == "CLOCK_BOOTTIME"
        assert plan["budgets"] == {
            "wall_s": 1800.0,
            "rcap_s": 60.0,
            "retained_bytes": 2**31,
            "min_free_bytes": 10 * 2**30,
        }
        budget = plan["budgets"]
        assert (
            shutil.disk_usage(CANDIDATE).free >= budget["min_free_bytes"] + budget["retained_bytes"]
        )
        started = time.clock_gettime_ns(time.CLOCK_BOOTTIME)
        assert started > 0
        argv = [
            *command,
            "-v",
            *arguments,
            "--expected-protocol-hash",
            authority,
            "--execute-once",
            "--output",
            str(attempt),
        ]
        save(
            CANDIDATE,
            "native-launch.json",
            {
                "argv": argv,
                "cwd": str(runtime),
                "environment": ENV,
                "boot_id_sha256": sha(Path("/proc/sys/kernel/random/boot_id")),
                "renderer_locks": [str(path) for path in (*outer, own)],
            },
        )
        libraries = set()
        with (
            (CANDIDATE / "native.stdout").open("xb") as out,
            (CANDIDATE / "native.stderr").open("xb") as err,
            subprocess.Popen(argv, cwd=runtime, env=ENV, stdout=out, stderr=err) as child,
        ):
            (CANDIDATE / "native.pid").write_text(f"{child.pid}\n")
            while child.poll() is None:
                libraries.update(read_mapped_libraries(child.pid))
                time.sleep(0.2)
            status = child.wait()
        (CANDIDATE / "native.exit").write_text(f"{status}\n")
        save(
            CANDIDATE,
            "process-observed.json",
            {
                "exit": status,
                "process_elapsed_boottime_ns": time.clock_gettime_ns(time.CLOCK_BOOTTIME) - started,
                "mapped_egl_and_mujoco_libraries": sorted(libraries),
            },
        )
    verify_runtime(runtime, manifest)
    return status


if __name__ == "__main__":
    raise SystemExit(run())
