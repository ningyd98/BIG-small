"""Collect one fresh, isolated, development-only Sol role probe."""

import argparse
import fcntl
import os
import shutil
import sys
import time
from contextlib import ExitStack
from datetime import UTC, datetime
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
OUTPUT = CACHE / "g3-live-nominal-01"
OFFLINE = CACHE / "g3-live-nominal-offline-01"
TREE = OFFLINE / "candidate"
CLAIM = CACHE / "g3-live-nominal.claim"
OLD = CACHE / "live-sol62-role-postfix-01/probe/role-probe-report.json"
CONFIG = TREE / "configs/research/ced_roles.yaml"
G3_RENDERER = CACHE / "g3-native-renderer.lock"
PAID_LOCK = CACHE / "g3-sol-paid-exclusive.lock"
LOCKS = (
    PAID_LOCK,
    G3_RENDERER,
    ROOT / "cache/worktrees/harness-candidate-v10-phase2-20261121"
    "/experiments/results/g1-visibility-pose-repair-20261124/egl.lock",
    HERE.parent.parent / "astra-repair-execution/R07/producer/renderer.lock",
)
sys.path[:0] = [str(TREE / "src"), str(TREE), str(HERE)]

from scripts import probe_rgbd_roles as probe  # noqa: E402

from cloud_edge_robot_arm.model_control.secret_store import create_secret_store  # noqa: E402
from cloud_edge_robot_arm.model_control.service import ModelControlService  # noqa: E402
from cloud_edge_robot_arm.model_control.sqlite_repository import (  # noqa: E402
    SQLiteModelProfileRepository,
)
from cloud_edge_robot_arm.research import freeze_evidence  # noqa: E402
from cloud_edge_robot_arm.vision.role_models import (  # noqa: E402
    RoleModelBundle,
    RoleProviderSnapshot,
    cloud_request_settings,
    configuration_hash,
    resolve_cloud_role,
)


def load_local(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


BASE = load_local(
    "frozen_nominal_role",
    HERE.parent
    / "round-proposal-b0-postfix-native-throughput-admission-20261202/run_nominal_role.py",
)
MAX_REQUESTS, WINDOW_S, GENERATION = BASE.MAX_REQUESTS, BASE.WINDOW_S, BASE.GENERATION
GUARD, transport = BASE.GUARD, BASE.transport
digest, read, write, json = BASE.digest, BASE.read, BASE.write, BASE.json


class NominalBudget(BASE.NominalBudget):
    """Preserve the four-POST transport with its registered per-request timeout."""

    def _checked_opener(self, original, opener, request, data=None, timeout=None):
        if timeout != 30.0:
            self._reject("NOMINAL_TRANSPORT_TIMEOUT_MISMATCH")
        return super()._checked_opener(original, opener, request, data, timeout)


def preflight():
    expected = read(OFFLINE / "candidate-envelope.json")
    plan = read(HERE / "plan.json")
    assert digest(HERE / "plan.json") == expected["plan_sha256"]
    assert digest(OLD) == expected["original_role_report_sha256"]
    for name, sha in plan["inputs_sha256"].items():
        if not name.endswith("/pilot_worker.py"):
            assert digest(ROOT / name) == sha, name
    inventory = expected["files"]
    actual_names = {path.relative_to(TREE).as_posix() for path in TREE.rglob("*") if path.is_file()}
    assert actual_names == set(inventory)
    for name, sha in inventory.items():
        assert digest(TREE / name) == sha, name
    assert probe.ROOT == TREE
    import cloud_edge_robot_arm.research.pilot_worker as pilot
    import cloud_edge_robot_arm.vision.execution as execution
    import cloud_edge_robot_arm.vision.native_commit_evidence as recorder

    for module in (pilot, execution, recorder):
        source = Path(module.__file__).resolve()
        assert source.is_relative_to(TREE)
        assert inventory[source.relative_to(TREE).as_posix()] == digest(source)
    assert Path(freeze_evidence.__file__).resolve().is_relative_to(TREE)
    assert Path(sys.modules[resolve_cloud_role.__module__].__file__).resolve().is_relative_to(TREE)
    assert shutil.disk_usage(CACHE).free >= 2 * 1024**3
    old, config = read(OLD), probe.read_role_config(CONFIG)
    assert config["probe"]["warm_runs"] + 1 == MAX_REQUESTS
    assert (config["probe"]["scenario_id"], config["probe"]["seed"]) == ("S01_NORMAL_STATIC", 0)
    assert old["request_settings"]["timeout_s"] == 30.0
    assert old["request_settings"]["generation_parameters"] == GENERATION
    cloud_sources = probe.source_fingerprints()
    edge_sources = probe._hash_sources(config["edge"]["source_paths"])
    device_sources = probe._hash_sources(config["device"]["source_paths"])
    assert tuple(map(len, (cloud_sources, edge_sources, device_sources))) == (15, 5, 13)
    old_cloud = old["bundle"]["cloud_snapshot"]["source_hashes"]
    old_device = old["device_source_hashes"]
    source = expected["device_changed_source"]
    assert old_device[source] == expected["old_execution_sha256"]
    assert cloud_sources == old_cloud
    assert device_sources == old_device | {source: expected["new_execution_sha256"]}
    assert edge_sources == old["edge_snapshot"]["source_hashes"]
    assert not probe.can_accept_role_probe(old)
    assert not freeze_evidence.verify_role_probe_evidence(OLD.parent)["available"]

    database = (ROOT / "data/model_control.db").resolve(strict=True)
    repository = SQLiteModelProfileRepository(database)
    service = ModelControlService(repository=repository, secret_store=create_secret_store(database))
    profile_id = repository.get_active_profile_id()
    assert profile_id
    profile = service.get_profile(profile_id)
    assert profile.enabled and profile.secret_present and profile.model_name == transport.MODEL
    cloud = config["cloud"]
    planner, snapshot = resolve_cloud_role(
        service,
        profile_id,
        source_hashes=cloud_sources,
        allow_paid=True,
        image_size=tuple(cloud["image_size"]),
        coordinate_system=cloud["coordinate_system"],
        grasp_profile=cloud["grasp_profile"],
        available_model_ids=cloud["available_model_ids"],
        expected_model_family=cloud["model_family"],
    )
    assert cloud_request_settings(planner) == old["request_settings"]
    edge = RoleProviderSnapshot(**old["edge_snapshot"])
    roles = (snapshot.digest(), edge.digest(), configuration_hash(device_sources))
    assert list(roles) == expected["role_hashes"]
    assert (
        RoleModelBundle(snapshot, edge.provider_id, *roles[1:]).digest() == expected["bundle_hash"]
    )
    return (
        service,
        profile_id,
        {
            "model": transport.MODEL,
            "profile_config_version": profile.config_version,
            "bundle_hash": expected["bundle_hash"],
            "role_hashes": roles,
            "isolated_manifest_paths": len(inventory),
            "old_role_rejected_by_candidate": True,
            "preflight_cloud_requests": 0,
        },
    )


def claim_once(claim, output):
    if output.exists():
        raise FileExistsError(output)
    with claim.open("x") as stream:
        stream.write(digest(Path(__file__)) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    parent = os.open(claim.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(parent)
    finally:
        os.close(parent)
    output.mkdir(mode=0o700)


def stamp():
    return {"utc": datetime.now(UTC).isoformat(), "monotonic_ns": time.monotonic_ns()}


def run_with_renderer():
    service, profile_id, ready = preflight()
    assert os.environ.get("BIGSMALL_VLM_ALLOW_PAID_CALL") == "true"
    assert os.environ.get("MUJOCO_GL") == "egl"
    assert os.environ.get("LIBGL_ALWAYS_SOFTWARE") == "1"
    budget_check = read(OFFLINE / "verification.json")
    assert budget_check["all_passed"] and budget_check["actual_cloud_requests"] == 0
    assert budget_check["transport_sha256"] == digest(Path(__file__))
    from cloud_edge_robot_arm.vision import capture

    egl = load_local(
        "vector_nominal_egl",
        HERE.parent / "round-proposal-g4-sol62-grasp-prefix-20261202/egl_probe.py",
    )
    egl.selected_software()
    os.umask(0o077)
    claim_once(CLAIM, OUTPUT)
    sidecar = OUTPUT / "supervisor"
    sidecar.mkdir(mode=0o700)
    write(sidecar / "started.json", ready | stamp() | {"launcher_sha256": digest(Path(__file__))})
    episodes, frames = set(), []
    base = capture.MuJoCoCaptureSession
    base_attempt = probe._attempt

    def append(name, row):
        with (sidecar / name).open("a") as stream:
            stream.write(json.dumps(row, sort_keys=True) + "\n")
            stream.flush()
            os.fsync(stream.fileno())

    class ObservedCapture(base):
        def capture_with_instances(self):
            frame = super().capture_with_instances()
            sampled = stamp()
            if not frames:
                write(sidecar / "egl.json", egl.current_fingerprint())
            backend = self._backend
            assert backend.total_physics_steps == 0 and not backend.command_records
            observation = frame.observation
            assert observation.scene_id == "S01_NORMAL_STATIC"
            episodes.add(observation.episode_id)
            assert len(episodes) == 1 and None not in episodes
            row = sampled | {
                "capture": len(frames),
                "camera_captured_at": observation.captured_at.isoformat(),
                "frame_sha256": observation.checksum_sha256,
                "physics_state_sha256": frame.physics_state_hash,
                "physics_steps": 0,
                "commands": 0,
            }
            append("capture.jsonl", row)
            frames.append(row)
            return frame

    def attempt_with_end(*args, **kwargs):
        result = base_attempt(*args, **kwargs)
        append("attempt-end.jsonl", stamp() | {"index": args[4], "status": result["status"]})
        if result["status"] == "COMPLETE" and not all(
            result[key] is True for key in ("parsed", "grounded", "target_hit", "destination_hit")
        ):
            raise ValueError("nominal parse or geometry check failed")
        return result

    guard = NominalBudget(
        time.monotonic() + WINDOW_S,
        record_event=lambda row: append("transport.jsonl", row | stamp()),
    )
    try:
        with (
            guard.installed(),
            patch.object(capture, "MuJoCoCaptureSession", ObservedCapture),
            patch.object(probe, "_attempt", attempt_with_end),
        ):
            report = probe.run_probe(
                CONFIG,
                OUTPUT / "probe",
                service=service,
                profile_id=profile_id,
                execute=True,
                allow_paid=True,
            )
    finally:
        write(sidecar / "transport-terminal.json", guard.report())
    if report["status"] == "PASS":
        assert report["bundle_hash"] == ready["bundle_hash"]
    print(json.dumps({"status": report["status"], "observed_frames": len(frames)}))
    return 0 if report["status"] == "PASS" else 2


def run():
    if CLAIM.exists() or OUTPUT.exists():
        raise FileExistsError("the G3 nominal launch has already been claimed")
    with ExitStack() as stack:
        for lock in LOCKS:
            file = stack.enter_context(lock.open("rb"))
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return run_with_renderer()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", action="store_true")
    args = parser.parse_args()
    if args.preflight:
        print(json.dumps(preflight()[2], sort_keys=True))
    else:
        raise SystemExit(run())
