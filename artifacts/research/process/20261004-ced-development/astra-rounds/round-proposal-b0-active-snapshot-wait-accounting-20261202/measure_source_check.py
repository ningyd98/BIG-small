"""Compare source-check cost with independently reconstructed B0-shaped software attempts."""

import argparse
import hashlib
import json
import statistics
import sys
import tempfile
from pathlib import Path

from cloud_edge_robot_arm.research.pilot_worker import PILOT_WORKER_SOURCE_PATHS
from cloud_edge_robot_arm.vision.role_models import (
    RoleModelBundle,
    RoleProviderSnapshot,
    configuration_hash,
)

HERE = Path(__file__).resolve().parent
sys.path.insert(
    0, str(HERE.parent / "round-proposal-b0-wait-delivery-source-cost-offline-20261202")
)
import source_cost  # noqa: E402

EXPECTED_CHANGE_PATHS = {
    "src/cloud_edge_robot_arm/research/clock.py",
    "src/cloud_edge_robot_arm/vision/execution.py",
    "src/cloud_edge_robot_arm/vision/worker_runtime.py",
}


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as stream:
        json.dump(data, stream, sort_keys=True, indent=2)
        stream.write("\n")


def verify_inputs(candidate):
    pins = read(HERE / "plan.json")["inputs_sha256"]
    changed = {}
    for name, expected in pins.items():
        actual = sha(Path(name))
        if expected != actual:
            assert candidate and name in EXPECTED_CHANGE_PATHS, name
            changed[name] = actual
    assert bool(changed) == candidate
    scope = source_cost.CACHE / "closure-memory-supervision-observation-01/verification.json"
    assert read(scope)["remaining_group_members"] == []
    return changed, len(pins)


def prepare(root, candidate):
    original = source_cost.ARCHIVE
    report = read(original / "role-probe/role-probe-report.json")
    bundle = report["bundle"]
    role_maps = [
        bundle["cloud_snapshot"]["source_hashes"],
        report["edge_snapshot"]["source_hashes"],
        report["device_source_hashes"],
    ]
    paths = set().union(*(set(sources) for sources in role_maps), PILOT_WORKER_SOURCE_PATHS)
    shape = {}
    for name in sorted(paths):
        prior = original / "source" / name
        current = Path(name)
        current_sha = sha(current)
        if current_sha != sha(prior):
            assert candidate and name in EXPECTED_CHANGE_PATHS, name
        for role_map in role_maps:
            if name in role_map:
                role_map[name] = current_sha
        staged = root / "source" / name
        staged.parent.mkdir(parents=True, exist_ok=True)
        staged.write_bytes(current.read_bytes())
        shape[name] = current_sha
    edge = RoleProviderSnapshot(**report["edge_snapshot"])
    cloud = RoleProviderSnapshot(**bundle["cloud_snapshot"])
    bundle["edge_provider_hash"] = edge.digest()
    bundle["device_pipeline_hash"] = configuration_hash(report["device_source_hashes"])
    merged = RoleModelBundle(
        cloud,
        bundle["edge_provider_id"],
        bundle["edge_provider_hash"],
        bundle["device_pipeline_hash"],
    )
    report["bundle_hash"] = merged.digest()
    write(root / "role-probe/role-probe-report.json", report)
    (previous_case,) = (original / "cases").iterdir()
    write(root / "cases/software-measurement/policy.json", read(previous_case / "policy.json"))
    return shape


def main(output, candidate):
    changed, count = verify_inputs(candidate)
    sys.addaudithook(block_network)
    with tempfile.TemporaryDirectory(prefix="bigsmall-b0-repair-measure-") as temporary:
        root = Path(temporary)
        shape = prepare(root, candidate)
        source_cost.ARCHIVE = root
        fixtures = [source_cost.run_positive(root / f"measure-{number}") for number in range(2)]
        for fixture in fixtures:
            bootstrap_calls = len(fixture["exclusive_subcalls_wall_ns"]["bootstrap"])
            assert bootstrap_calls == (24 if candidate else 36)
        control = [source_cost.timed(lambda: None) for _ in range(24)]
        negatives = source_cost.run_negative(root)
    medians_ns = [
        statistics.median(row["wall_ns"] for row in fixture["original"]) for fixture in fixtures
    ]
    write(
        output,
        {
            "scope": "FRESH_SOFTWARE_SQLITE_SOURCE_CHECK",
            "candidate": candidate,
            "pinned_inputs": count,
            "approved_delta_hashes": changed,
            "source_inventory_sha256": shape,
            "fixtures": fixtures,
            "medians_ns": medians_ns,
            "empty_calls": control,
            "negative_controls": negatives,
            "cloud_calls": 0,
            "physics_steps": 0,
        },
    )


def block_network(event, _args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
        raise PermissionError("the B0 repair comparison is offline")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    main(args.output, args.candidate)
