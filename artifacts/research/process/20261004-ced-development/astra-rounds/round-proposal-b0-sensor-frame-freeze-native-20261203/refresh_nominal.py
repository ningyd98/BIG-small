"""Refresh a development-only nominal Sol receipt on the exact frame-freeze tree."""

import argparse
import json
import os
import shutil
import sys
from contextlib import contextmanager
from datetime import datetime
from importlib.metadata import version
from pathlib import Path
from subprocess import check_output
from unittest.mock import patch
from uuid import uuid4

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
PLAN = json.loads((HERE / "plan.json").read_bytes())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
TREE = Path(PLAN["candidate"])
PRIOR_TREE = Path(PLAN["prior_tree"])
PRIVATE = CACHE / "b0-sensor-frame-freeze-native-01"
SUPPORT = CACHE / "b0-sensor-frame-freeze-native-check-01"
NOMINAL = PRIVATE / "nominal"
CLAIM = PRIVATE / "nominal.claim"
CONFIG = TREE / "configs/research/ced_roles.yaml"
PREVIOUS = CACHE / "b0-vector-depth-worker-admission-01"
PREVIOUS_NOMINAL = CACHE / "live-sol62-role-vector-depth-01"
BUNDLE = "0b21eb96e48c8cfdcccc8f22722dc3ddb46e743da2a9c90a7289d656463f8941"
BACKEND = PLAN["backend"]["path"]
MODES = (
    "serial",
    "mismatched_model",
    "duplicate_claim",
    "concurrency",
    "window",
    "late_lower_boundary",
    "redirect",
    "bypass",
)
PREVIOUS_TOOLS = HERE.parent / "round-proposal-b0-vector-depth-role-requalification-20261202"

# Bind package imports before reusing the frozen launcher's historical path defaults.
assert sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
sys.path[:0] = [str(TREE / "src"), str(TREE), str(HERE), str(PREVIOUS_TOOLS)]
import cloud_edge_robot_arm  # noqa: E402,F401
from scripts import probe_rgbd_roles  # noqa: E402,F401

import run_vector_nominal as old  # noqa: E402
from cloud_edge_robot_arm.simulation.mujoco import backend  # noqa: E402
from cloud_edge_robot_arm.vision.worker_owner import pin_worker_source_inventory  # noqa: E402

digest, read, write = old.digest, old.read, old.write
verify_nominal = old.freeze_evidence.verify_role_probe_evidence


def verify_inputs():
    assert check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip() == PLAN["head"]
    for name, sha in PLAN["input_sha256"].items():
        assert digest(ROOT / name) == sha, name
    assert Path.cwd() == TREE and Path(backend.__file__).resolve() == TREE / BACKEND
    assert old.probe is probe_rgbd_roles and old.probe.ROOT == TREE
    assert Path(old.freeze_evidence.__file__).resolve().is_relative_to(TREE)
    assert tuple(map(Path, PLAN["locks"])) == old.LOCKS
    base_manifest = inventory_tree(PRIOR_TREE)
    tree_manifest = inventory_tree(TREE)
    assert tree_manifest == base_manifest | {BACKEND: PLAN["backend"]["new"]}
    loaded = {name: version(name) for name in ("mujoco", "numpy", "pillow", "pydantic")}
    return {"manifest": tree_manifest, "packages": loaded, "python": sys.version.split()[0]}


def inventory_tree(tree):
    return {
        item.relative_to(tree).as_posix(): digest(item)
        for item in sorted(tree.rglob("*"))
        if item.is_file()
    }


def pinned_sources():
    historical = read(PREVIOUS / "actual-worker-sources.json")
    assert len(historical) == 53 and historical[BACKEND] == PLAN["backend"]["old"]
    current = historical | {BACKEND: PLAN["backend"]["new"]}
    for tree, sources in ((PRIOR_TREE, historical), (TREE, current)):
        assert dict(pin_worker_source_inventory(tree, sources)) == sources
    return historical, current


def expect_source_refusal(tree, sources):
    try:
        pin_worker_source_inventory(tree, sources)
    except ValueError as error:
        assert str(error) == "current source bytes differ from registered source"
        return type(error).__name__
    raise AssertionError("the obsolete worker source inventory was accepted")


def source_controls(report_dir, control):
    historical, current = pinned_sources()
    assert verify_nominal(report_dir)["available"]
    assert old.probe.can_accept_role_probe(read(report_dir / "role-probe-report.json"))
    shutil.copytree(report_dir, control / "probe")
    copied = control / "probe"
    original = read(copied / "role-probe-report.json")
    bad_bundle = original | {"bundle_hash": "0" * 64}
    report_path = copied / "role-probe-report.json"
    hash_path = copied / "role-probe-report.sha256"
    report_path.write_text(json.dumps(bad_bundle))
    hash_path.write_text(digest(report_path) + "\n")
    assert not old.probe.can_accept_role_probe(bad_bundle)
    assert not verify_nominal(copied)["available"]
    shutil.copyfile(report_dir / report_path.name, report_path)
    shutil.copyfile(report_dir / hash_path.name, hash_path)
    assert verify_nominal(copied)["available"]
    (copied / "attempt-00/response.raw").unlink()
    assert not verify_nominal(copied)["available"]
    return {
        "historical_role_accepted": True,
        "bad_bundle_refused": True,
        "missing_wire_refused": True,
        "old_worker_refused": expect_source_refusal(TREE, historical),
        "worker_files": len(current),
    }


def preflight(launch_id=None):
    assert shutil.disk_usage(CACHE).free >= 2 * 1024**3
    historical = read(PREVIOUS_NOMINAL / "probe/role-probe-report.json")
    config = old.probe.read_role_config(CONFIG)
    assert (
        config["probe"]["warm_runs"] + 1,
        config["probe"]["scenario_id"],
        config["probe"]["seed"],
    ) == (4, "S01_NORMAL_STATIC", 0)
    cloud_sources = old.probe.source_fingerprints()
    edge_sources = old.probe._hash_sources(config["edge"]["source_paths"])
    device_sources = old.probe._hash_sources(config["device"]["source_paths"])
    assert tuple(map(len, (cloud_sources, edge_sources, device_sources))) == (15, 5, 13)
    assert cloud_sources == historical["bundle"]["cloud_snapshot"]["source_hashes"]
    assert edge_sources == historical["edge_snapshot"]["source_hashes"]
    assert device_sources == historical["device_source_hashes"]
    assert all(BACKEND not in group for group in (cloud_sources, edge_sources, device_sources))
    assert old.probe.can_accept_role_probe(historical)
    assert verify_nominal(PREVIOUS_NOMINAL / "probe")["available"]

    database = (ROOT / "data/model_control.db").resolve(strict=True)
    repository = old.SQLiteModelProfileRepository(database)
    service = old.ModelControlService(
        repository=repository, secret_store=old.create_secret_store(database)
    )
    profile_id = repository.get_active_profile_id()
    profile = service.get_profile(profile_id)
    assert profile.enabled and profile.secret_present and profile.model_name == old.transport.MODEL
    cloud = config["cloud"]
    planner, snapshot = old.resolve_cloud_role(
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
    settings = old.cloud_request_settings(planner)
    assert settings == historical["request_settings"]
    assert settings["timeout_s"] == 30.0 and settings["generation_parameters"] == old.GENERATION
    edge = old.RoleProviderSnapshot(**historical["edge_snapshot"])
    roles = (snapshot.digest(), edge.digest(), old.configuration_hash(device_sources))
    assert old.RoleModelBundle(snapshot, edge.provider_id, *roles[1:]).digest() == BUNDLE
    _, current = pinned_sources()
    return (
        service,
        profile_id,
        {
            "launch_id": launch_id,
            "process_id": os.getpid(),
            "model": old.transport.MODEL,
            "profile_config_version": profile.config_version,
            "bundle_hash": BUNDLE,
            "role_hashes": roles,
            "worker_sources": current,
            "backend_sha256": current[BACKEND],
            "launcher": digest(Path(__file__)),
            "plan_sha256": digest(HERE / "plan.json"),
            "source_manifest_sha256": digest(SUPPORT / "tree.json"),
            "preflight_cloud_requests": 0,
        },
    )


@contextmanager
def candidate_launch():
    launch_id = uuid4().hex
    with patch.multiple(
        old,
        TREE=TREE,
        CONFIG=CONFIG,
        OUTPUT=NOMINAL,
        CLAIM=CLAIM,
        OFFLINE=SUPPORT,
        preflight=lambda: preflight(launch_id),
    ):
        yield


def reconcile(directory):
    from read_vector_nominal import reconcile as read_transport

    claim = directory.with_name("nominal.claim")
    assert claim.read_text().strip() == digest(Path(old.__file__))
    started_path = directory / "supervisor/started.json"
    started = read(started_path)
    assert started["launcher"] == digest(Path(__file__))
    assert started["plan_sha256"] == digest(HERE / "plan.json")
    assert started["source_manifest_sha256"] == digest(SUPPORT / "tree.json")
    assert started["launch_id"] == read(NOMINAL / "supervisor/started.json")["launch_id"]
    assert started["worker_sources"] == pinned_sources()[1]
    assert started["backend_sha256"] == started["worker_sources"][BACKEND]
    rollup = read_transport(directory)
    assert rollup["role_probe_sha256"] != digest(PREVIOUS_NOMINAL / "probe/role-probe-report.json")
    startup_ns = int(datetime.fromisoformat(started["utc"]).timestamp() * 1e9)
    assert claim.stat().st_mtime_ns <= startup_ns + 1_000
    wire = []
    for attempt in sorted((directory / "probe").glob("attempt-*")):
        response = attempt / "response.raw"
        request = attempt / "request.raw"
        previous = PREVIOUS_NOMINAL / "probe" / attempt.name / response.name
        assert read(response)["id"] != read(previous)["id"]
        assert request.stat().st_mtime_ns >= claim.stat().st_mtime_ns
        assert response.stat().st_mtime_ns >= claim.stat().st_mtime_ns
        wire.append({"request_sha256": digest(request), "response_sha256": digest(response)})
    assert len(wire) == old.MAX_REQUESTS
    return rollup | {
        "launch_id": started["launch_id"],
        "claim_sha256": digest(claim),
        "started_sha256": digest(started_path),
        "backend_sha256": started["backend_sha256"],
        "worker_source_count": len(started["worker_sources"]),
        "wire": wire,
    }


def main(stage):
    os.umask(0o077)
    tree = verify_inputs()
    if stage == "offline":
        from check_vector_nominal_budget import main as budget_control

        SUPPORT.mkdir(mode=0o700)
        write(SUPPORT / "tree.json", tree)
        sys.addaudithook(zero_network().deny)
        controls = source_controls(PREVIOUS_NOMINAL / "probe", SUPPORT)
        for mode in MODES:
            budget_control(mode, SUPPORT / f"{mode}.json")
        write(
            SUPPORT / "verification.json",
            controls
            | {
                "all_passed": True,
                "actual_cloud_requests": 0,
                "transport_sha256": digest(Path(old.__file__)),
            },
        )
    else:
        assert tree == read(SUPPORT / "tree.json")
        if stage in ("vault", "asset"):
            offline = zero_network()
            sys.addaudithook(offline.deny)
            offline.rejected_events()
            if stage == "vault":
                print(json.dumps(preflight()[2] | {"worker_sources": 53}, sort_keys=True))
            else:
                with candidate_launch():
                    offline.capture_reset(Path(old.__file__))
        elif stage == "paid":
            PRIVATE.mkdir(mode=0o700, exist_ok=True)
            with candidate_launch():
                return old.run()
        else:
            receipt = reconcile(NOMINAL)
            write(SUPPORT / f"{stage}.json", receipt)
    return 0


def zero_network():
    return old.load_local(
        "frame_freeze_zero_network",
        HERE.parent / "round-proposal-b0-vector-depth-secret-preflight-20261202/zero_network.py",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("offline", "vault", "asset", "paid", "cold-a", "cold-b"))
    raise SystemExit(main(parser.parse_args().stage))
