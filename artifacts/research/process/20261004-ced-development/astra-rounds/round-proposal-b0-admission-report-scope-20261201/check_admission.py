"""Reproduce B0 dry assignments and bind the existing Sol profile with HTTP disabled."""

import argparse
import hashlib
import itertools
import json
import shutil
import sys
from collections import defaultdict
from pathlib import Path

import yaml
from scripts.probe_rgbd_roles import read_role_config
from scripts.run_rgbd_pilot import _ced_pools, _frozen_development_exclusions, run_ced_pilot

from cloud_edge_robot_arm.research.freeze_evidence import verify_role_probe_evidence
from cloud_edge_robot_arm.research.pilot import build_pilot_assignments
from cloud_edge_robot_arm.research.protocol import read_excluded_groups

CACHE = Path("cache/research/proposal-all-tests-sol62-20261130")
PROBE = CACHE / "live-sol62-role-01"
HISTORICAL = CACHE / "selection-dry"
CONFIG = Path("configs/research/ced_selection.yaml")
PLAN = (
    Path(__file__).parent.parent
    / "round-proposal-b0-sol62-selection-admission-20261201"
    / "plan.json"
)
BUNDLE_HASH = "86c2f45c8973df15fec628be9690d1bcdafe3e056c497ed011dd9292d5013874"
POOL_DIGEST = "180653d504596bde8062345452e946e3b655534cc6c0a81aca5f49165da88b8a"


def read_json(path):
    return json.loads(path.read_bytes())


def write_json(path, value):
    with path.open("x") as output:
        json.dump(value, output, sort_keys=True, indent=2)
        output.write("\n")


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def deny_network(event, _args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
        raise RuntimeError("network disabled by B0 preflight")


def check_probe():
    verified = verify_role_probe_evidence(PROBE)
    assert verified["schema_version"] == "ced.role-probe-reader.v1"
    assert verified["available"] is True and verified["errors"] == []
    assert verified["scope"] == "NOMINAL_PROBE_ONLY"
    assert verified["physical_acceptance"] is False and verified["edge_acceptance"] is False
    report = verified["report"]
    assert (
        report["bundle_hash"] == BUNDLE_HASH
        and report["acceptance_scope"] == "nominal cloud RGB-D planning probe only"
    )
    assert report["dispatch"] is False
    assert report["edge_acceptance"] is False and report["physical_acceptance"] is False
    assert len(report["attempts"]) == 4
    return report


def check_bound_profile(report, settings):
    from cloud_edge_robot_arm.model_control.secret_store import create_secret_store
    from cloud_edge_robot_arm.model_control.service import ModelControlService
    from cloud_edge_robot_arm.model_control.sqlite_repository import SQLiteModelProfileRepository
    from cloud_edge_robot_arm.vision.role_models import (
        RoleModelBundle,
        RoleProviderSnapshot,
        resolve_cloud_role,
    )
    from cloud_edge_robot_arm.vision.runtime_binding import RoleRuntimeBinding

    database = Path("data/model_control.db").resolve(strict=True)
    service = ModelControlService(
        repository=SQLiteModelProfileRepository(database),
        secret_store=create_secret_store(database),
    )
    profile_id = service.repository.get_active_profile_id()
    assert profile_id
    profile = service.get_profile(profile_id)
    assert profile.model_name == "gpt-6.2-sol" and profile.enabled and profile.secret_present
    cloud_config = read_role_config(Path(settings["role_config"]))["cloud"]
    snapshot = report["bundle"]["cloud_snapshot"]
    planner, cloud = resolve_cloud_role(
        service,
        profile_id,
        source_hashes=snapshot["source_hashes"],
        allow_paid=True,
        image_size=tuple(cloud_config["image_size"]),
        coordinate_system=cloud_config["coordinate_system"],
        grasp_profile=cloud_config["grasp_profile"],
        available_model_ids=cloud_config["available_model_ids"],
        expected_model_family=cloud_config["model_family"],
    )
    assert cloud.evidence() == snapshot
    frozen = report["bundle"]
    bundle = RoleModelBundle(
        cloud,
        frozen["edge_provider_id"],
        frozen["edge_provider_hash"],
        frozen["device_pipeline_hash"],
    )
    binding = RoleRuntimeBinding(
        bundle,
        RoleProviderSnapshot(**report["edge_snapshot"]),
        report["device_source_hashes"],
        report["edge_policy"],
    )
    binding.validate(planner)
    assert bundle.digest() == BUNDLE_HASH
    request = report["request_settings"]
    return {
        "model": profile.model_name,
        "enabled": profile.enabled,
        "secret_present": profile.secret_present,
        "config_version": request["config_version"],
        "image_size": request["image_size"],
        "generation_parameters": request["generation_parameters"],
        "bundle_hash": bundle.digest(),
        "edge_policy_hash": report["edge_snapshot"]["request_config_hash"],
        "device_pipeline_hash": frozen["device_pipeline_hash"],
        "cloud_requests": 0,
    }


def exclusion_sources(settings):
    inventory = {"registered_development_groups": _frozen_development_exclusions()}
    for directory in settings["exclude_datasets"]:
        inventory[directory] = read_excluded_groups([Path(directory)])
    for directory in settings["exclude_pilots"]:
        rows = read_json(Path(directory) / "assignments.json")
        groups = set()
        for row in rows["assignments"] if isinstance(rows, dict) else rows:
            base = row.get("base_assignment", row)
            scene = base.get("scene")
            groups.add(scene["group_id"] if isinstance(scene, dict) else base["group_id"])
        inventory[directory] = groups
    return inventory


def check_assignments(output, settings):
    old_pools = HISTORICAL / "pools.json"
    config = settings | {"role_probe": str(PROBE), "pools_path": str(old_pools)}
    config_path = output / "config.yaml"
    with config_path.open("x") as stream:
        yaml.safe_dump(config, stream, sort_keys=False)
    pools = _ced_pools(config)
    assert pools == _ced_pools(settings) == read_json(old_pools)
    group_sets = {name: {row["scene"]["group_id"] for row in rows} for name, rows in pools.items()}
    assert {name: len(groups) for name, groups in group_sets.items()} == {
        "selection": 120,
        "foundation": 120,
        "power": 120,
        "formal": 2400,
        "ood": 300,
        "recovery": 200,
    }
    assert all(not left & right for left, right in itertools.combinations(group_sets.values(), 2))
    exclusions = exclusion_sources(settings)
    assert not set.union(*group_sets.values()) & set.union(*exclusions.values())
    write_json(
        output / "historical-source-groups.json", {k: sorted(v) for k, v in exclusions.items()}
    )
    old_assignments = read_json(HISTORICAL / "assignments.json")
    dry = output / "selection-dry"
    summary = run_ced_pilot(config_path, dry, "selection", execute=False)
    assert read_json(dry / "assignments.json") == old_assignments
    results = read_json(dry / "results.json")
    assert len(results) == 480 and all(
        row["status"] == "NOT_EXECUTED" and row["cloud_requests"] == 0 for row in results
    )
    assert summary["selected_period_s"] is None
    assignments = build_pilot_assignments(pools, "selection", role_bundle_hash=BUNDLE_HASH)
    assert old_assignments == [row | {"role_bundle_hash": None} for row in assignments]
    assert {row["pools_hash"] for row in assignments} == {POOL_DIGEST}
    pairs = defaultdict(list)
    for row in assignments:
        pairs[row["group_id"]].append(row)
    for group in pairs.values():
        assert {row["period_s"] for row in group} == {0.5, 1.0, 2.0, 5.0}
        for key in ("scene_hash", "physics_seed", "network_schedule", "base_assignment"):
            assert all(row[key] == group[0][key] for row in group)
    assert len(pairs) == 120 and len({row["stratum_id"] for row in assignments}) == 12
    write_json(output / "derived-role-bound-assignments.json", assignments)
    return {
        "pool_digest": POOL_DIGEST,
        "original_pool_group_counts": {name: len(groups) for name, groups in group_sets.items()},
        "registered_exclusion_source_group_counts": {
            name: len(groups) for name, groups in exclusions.items()
        },
        "registered_exclusion_source_intersections": [
            [first, second, len(exclusions[first] & exclusions[second])]
            for first, second in itertools.combinations(exclusions, 2)
        ],
        "groups": len(pairs),
        "dry_rows": len(results),
        "strata": 12,
        "selected_period_s": summary["selected_period_s"],
        "recent_development_physical_disjointness_proven": False,
        "formal_sources_accepted": False,
        "formal_execution": False,
        "developer_execution_admitted": False,
        "formal_budget_verified": False,
        "workspace_free_bytes": shutil.disk_usage(Path.cwd()).free,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--active-profile-only", action="store_true")
    args = parser.parse_args()
    sys.addaudithook(deny_network)
    pins = read_json(PLAN)["inputs_sha256"]
    assert all(file_hash(path) == sha for path, sha in pins.items())
    args.output.mkdir(mode=0o700)
    report = check_probe()
    settings = yaml.safe_load(CONFIG.read_bytes())
    result = {
        "input_pins_matched": len(pins),
        "nominal_probe_attempts_verified": len(report["attempts"]),
    }
    if args.active_profile_only:
        try:
            result["profile"] = check_bound_profile(report, settings)
        except Exception as error:
            result["profile_binding_error_type"] = type(error).__name__
            write_json(args.output / "verification.json", result)
            return 1
    else:
        result["assignments"] = check_assignments(args.output, settings)
    write_json(args.output / "verification.json", result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
