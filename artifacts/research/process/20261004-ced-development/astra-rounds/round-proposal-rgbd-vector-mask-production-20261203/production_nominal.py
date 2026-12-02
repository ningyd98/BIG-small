"""Qualify the exact production export through the original G3 Sol probe."""

import argparse
import os
import shutil
import sys
from importlib import import_module
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
RUN = CACHE / "rgbd-vector-mask-production-01"
NEXT = RUN / "next"
BASE = RUN / "base"
NOMINAL = RUN / "nominal"
CLAIM = RUN / "nominal.claim"
OBS = "src/cloud_edge_robot_arm/vision/observations.py"
PREVIOUS = HERE.parent / "round-proposal-g3-native-commit-live-role-20261202"
OLD_REPORT = CACHE / "g3-live-nominal-01/probe/role-probe-report.json"
OLD_B0 = CACHE / "live-sol62-role-vector-depth-01/probe/role-probe-report.json"
MODES = (
    "serial",
    "concurrency",
    "window",
    "late_lower_boundary",
    "redirect",
    "bypass",
    "mismatched_model",
    "wrong_timeout",
    "duplicate_claim",
)


def deny_network(event, _args):
    if event in {"socket.connect", "socket.sendto", "socket.getaddrinfo"}:
        raise PermissionError("network prohibited in this production qualification phase")


def bind(source):
    assert sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
    sys.path[:0] = [str(source / "src"), str(source), str(PREVIOUS)]
    bound = list(sys.path)
    probe_rgbd_roles = import_module("scripts.probe_rgbd_roles")
    observations = import_module("cloud_edge_robot_arm.vision.observations")
    run_g3_nominal = import_module("run_g3_nominal")
    sys.path[:] = bound
    assert Path(observations.__file__).resolve() == source / OBS
    assert run_g3_nominal.probe is probe_rgbd_roles and run_g3_nominal.probe.ROOT == source
    assert Path(run_g3_nominal.freeze_evidence.__file__).resolve().is_relative_to(source)
    return run_g3_nominal


def source_manifest(legacy, source):
    digest, read = legacy.digest, legacy.read
    baseline = read(RUN / "base-manifest.json")
    candidate = read(RUN / "next-manifest.json")
    assert baseline.keys() == candidate.keys() and len(candidate) == 990
    assert [name for name in baseline if baseline[name] != candidate[name]] == [OBS]
    manifest = baseline if source == BASE else candidate
    actual = {
        item.relative_to(source).as_posix(): digest(item)
        for item in sorted(source.rglob("*"))
        if item.is_file()
    }
    assert actual == manifest
    for directory in (
        HERE,
        HERE.parent / "round-proposal-rgbd-vector-mask-production-lint-20261203",
    ):
        pins = read(directory / "plan.json")["inputs_sha256"]
        for name, sha in pins.items():
            if name == OBS:
                assert sha in {
                    baseline[OBS],
                    digest(CACHE / "b0-recording-critical-path-01/B" / OBS),
                }
            else:
                assert digest(ROOT / name) == sha, name
    return manifest


def role_sources(legacy, source, manifest):
    probe = legacy.probe
    config = probe.read_role_config(source / "configs/research/ced_roles.yaml")
    report = legacy.read(OLD_REPORT)
    old_cloud = report["bundle"]["cloud_snapshot"]["source_hashes"]
    old_edge = report["edge_snapshot"]["source_hashes"]
    old_device = report["device_source_hashes"]
    baseline = legacy.read(RUN / "base-manifest.json")
    assert all(
        baseline[key] == sha
        for group in (old_cloud, old_edge, old_device)
        for key, sha in group.items()
    )
    actual = (
        probe.source_fingerprints(),
        probe._hash_sources(config["edge"]["source_paths"]),
        probe._hash_sources(config["device"]["source_paths"]),
    )
    assert tuple(map(len, actual)) == (15, 5, 13)
    assert actual == (old_cloud | {OBS: manifest[OBS]}, old_edge, old_device | {OBS: manifest[OBS]})
    result = legacy.freeze_evidence.verify_role_probe_evidence(OLD_REPORT.parent)
    assert result["available"] == probe.can_accept_role_probe(report) == (source == BASE)
    assert result["available"] or result["errors"]
    cloud = legacy.RoleProviderSnapshot(
        **(report["bundle"]["cloud_snapshot"] | {"source_hashes": actual[0]})
    )
    edge = legacy.RoleProviderSnapshot(**report["edge_snapshot"])
    roles = [cloud.digest(), edge.digest(), legacy.configuration_hash(actual[2])]
    group = legacy.RoleModelBundle(cloud, edge.provider_id, roles[1], roles[2])
    assert (group.digest() == report["bundle_hash"]) == (source == BASE)
    older = legacy.read(OLD_B0)
    old_b0_diff = [
        [k for k in sorted(current) if original[k] != current[k]]
        for current, original in zip(
            actual,
            (
                older["bundle"]["cloud_snapshot"]["source_hashes"],
                older["edge_snapshot"]["source_hashes"],
                older["device_source_hashes"],
            ),
            strict=True,
        )
    ]
    return {
        "bundle_hash": group.digest(),
        "role_hashes": roles,
        "source_sizes": [15, 5, 13],
        "source_sha256": manifest[OBS],
        "manifest_sha256": legacy.digest(
            RUN / ("base-manifest.json" if source == BASE else "next-manifest.json")
        ),
        "baseline_report_accepted": result["available"],
        "baseline_verifier_errors": result["errors"],
        "historical_b0_different_sources": old_b0_diff,
        "cloud_sources": actual[0],
        "device_sources": actual[2],
        "edge_sources": actual[1],
    }


def production_profile(legacy, envelope):
    assert shutil.disk_usage(RUN).free >= 2 * 1024**3
    database = (ROOT / "data/model_control.db").resolve(strict=True)
    repository = legacy.SQLiteModelProfileRepository(database)
    service = legacy.ModelControlService(
        repository=repository, secret_store=legacy.create_secret_store(database)
    )
    profile_id = repository.get_active_profile_id()
    assert profile_id
    profile = service.get_profile(profile_id)
    assert (
        profile.enabled and profile.secret_present and profile.model_name == legacy.transport.MODEL
    )
    config = legacy.probe.read_role_config(NEXT / "configs/research/ced_roles.yaml")
    assert (
        config["probe"]["scenario_id"],
        config["probe"]["seed"],
        config["probe"]["warm_runs"],
    ) == (
        "S01_NORMAL_STATIC",
        0,
        3,
    )
    cloud = config["cloud"]
    planner, snapshot = legacy.resolve_cloud_role(
        service,
        profile_id,
        source_hashes=envelope["cloud_sources"],
        allow_paid=True,
        image_size=tuple(cloud["image_size"]),
        coordinate_system=cloud["coordinate_system"],
        grasp_profile=cloud["grasp_profile"],
        available_model_ids=cloud["available_model_ids"],
        expected_model_family=cloud["model_family"],
    )
    assert legacy.cloud_request_settings(planner) == legacy.read(OLD_REPORT)["request_settings"]
    assert snapshot.digest() == envelope["role_hashes"][0]
    return (
        service,
        profile_id,
        {
            "model": legacy.transport.MODEL,
            "profile_config_version": profile.config_version,
            "bundle_hash": envelope["bundle_hash"],
            "role_hashes": envelope["role_hashes"],
            "vector_observation_source_sha256": envelope["source_sha256"],
            "product_manifest_sha256": envelope["manifest_sha256"],
            "production_launcher_sha256": legacy.digest(Path(__file__)),
            "preflight_cloud_requests": 0,
        },
    )


def qualified(legacy):
    envelope = legacy.read(RUN / "candidate-envelope.json")
    assert envelope == role_sources(legacy, NEXT, source_manifest(legacy, NEXT))
    budget = legacy.read(RUN / "verification.json")
    assert budget["all_passed"] and budget["actual_cloud_requests"] == 0
    assert budget["transport_sha256"] == legacy.digest(Path(legacy.__file__))
    return envelope


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "stage", choices=("baseline", "envelope", "budget", "vault", "asset", "paid", "cold")
    )
    parser.add_argument("--mode", choices=MODES)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.stage != "paid":
        sys.addaudithook(deny_network)
    source = BASE if args.stage == "baseline" else NEXT
    legacy = bind(source)
    if args.stage == "budget":
        from check_g3_nominal_budget import main as check_budget

        check_budget(args.mode, args.out)
        return 0
    if args.stage in ("baseline", "envelope"):
        result = role_sources(legacy, source, source_manifest(legacy, source))
        legacy.write(args.out, result)
        return 0
    envelope = qualified(legacy)
    if args.stage == "vault":
        legacy.write(args.out, production_profile(legacy, envelope)[2])
        return 0
    if args.stage == "asset":
        helper = legacy.load_local("rgbd_production_zero_network", PREVIOUS / "zero_network.py")
        helper.rejected_events()
        with patch.multiple(legacy, TREE=NEXT, CONFIG=NEXT / "configs/research/ced_roles.yaml"):
            helper.capture_reset(Path(legacy.__file__))
        return 0
    if args.stage == "paid":
        assert Path.cwd() == NEXT and not CLAIM.exists()
        assert all((RUN / f"{name}.exit").read_text().strip() == "0" for name in ("vault", "asset"))
        with patch.multiple(
            legacy,
            TREE=NEXT,
            CONFIG=NEXT / "configs/research/ced_roles.yaml",
            OUTPUT=NOMINAL,
            OFFLINE=RUN,
            CLAIM=CLAIM,
            preflight=lambda: production_profile(legacy, envelope),
        ):
            return legacy.run()
    import read_g3_nominal as previous_reader

    assert CLAIM.read_text().strip() == legacy.digest(Path(legacy.__file__))
    start = legacy.read(NOMINAL / "supervisor/started.json")
    assert start["production_launcher_sha256"] == legacy.digest(Path(__file__))
    assert start["vector_observation_source_sha256"] == envelope["source_sha256"]
    assert start["product_manifest_sha256"] == envelope["manifest_sha256"]
    for idx in range(legacy.MAX_REQUESTS):
        current = legacy.read(NOMINAL / "probe" / f"attempt-{idx:02d}/response.raw")
        before = legacy.read(OLD_REPORT.parent / f"attempt-{idx:02d}/response.raw")
        assert current["id"] != before["id"]
    with patch.object(previous_reader, "OFFLINE", RUN):
        result = previous_reader.reconcile(NOMINAL)
    legacy.write(
        args.out,
        result
        | {
            "vector_observation_source_sha256": envelope["source_sha256"],
            "product_manifest_sha256": envelope["manifest_sha256"],
        },
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
