"""Requalify the exact published PLAN-WAIT candidate with the ordinary Sol role probe."""

import argparse
import json
import os
import sqlite3
import sys
from contextlib import ExitStack, closing
from pathlib import Path
from unittest.mock import patch

from live_generation import (
    CLOSEST, FROZEN, HISTORICAL_0522, ROOT, ROUNDS, ROLE_CONFIG, digest, read, save, validate_generation,
)

HERE = ROUNDS / "round-proposal-plan-wait-live-sol62-role-20261205"
PRIOR = HERE.parent / "round-proposal-b0-vector-depth-role-requalification-20261202"
HISTORICAL_ROLE = (
    ROOT
    / "cache/research/proposal-all-tests-sol62-20261130"
    / "g3-workbench-registered-skills-2026120507/role-evidence/nominal/probe"
)
MODES = {
    "serial": 4,
    "mismatched_model": 0,
    "duplicate_claim": 0,
    "concurrency": 1,
    "window": 0,
    "late_lower_boundary": 0,
    "redirect": 1,
    "bypass": 0,
}


def prohibit_network(event, args):
    if event == "socket.getaddrinfo" or (
        event in {"socket.connect", "socket.sendto"} and args[0].family in {2, 10}
    ):
        raise PermissionError("internet sockets prohibited outside the four-request role probe")


def load_stage(args):
    runtime = Path.cwd()
    _, manifest = validate_generation(runtime, lane="role")
    sys.path[:0] = [str(runtime / "src"), str(runtime), str(PRIOR)]
    from scripts import probe_rgbd_roles

    original_path = list(sys.path)
    import run_vector_nominal

    sys.path[:] = original_path
    assert probe_rgbd_roles.ROOT == runtime and run_vector_nominal.probe is probe_rgbd_roles
    for name, module in tuple(sys.modules.items()):
        if name.startswith("cloud_edge_robot_arm") and getattr(module, "__file__", None):
            assert Path(module.__file__).is_relative_to(runtime), name
    return runtime, manifest, run_vector_nominal


def make_binding(planner, cloud, edge, device, edge_policy, runtime):
    from cloud_edge_robot_arm.vision.role_models import RoleModelBundle, configuration_hash
    from cloud_edge_robot_arm.vision.runtime_binding import RoleRuntimeBinding

    bundle = RoleModelBundle(cloud, edge.provider_id, edge.digest(), configuration_hash(device))
    binding = RoleRuntimeBinding(bundle, edge, device, edge_policy, root=runtime)
    binding.validate(planner)
    return binding


def select_software_egl(previous):
    egl = previous.load_local(
        "role_egl", HERE.parent / "round-proposal-g4-sol62-grasp-prefix-20261202/egl_probe.py"
    )
    (software,) = [row for row in egl.devices()[0] if row["software"]]
    os.environ["MUJOCO_EGL_DEVICE_ID"] = str(software["ordinal"])
    egl.selected_software()


def sources(runtime, previous):
    from cloud_edge_robot_arm.research.pilot_worker import PILOT_WORKER_SOURCE_PATHS
    from cloud_edge_robot_arm.vision.worker_owner import pin_worker_source_inventory

    config_path = runtime / "configs/research/ced_roles.yaml"
    config = previous.probe.read_role_config(config_path)
    cloud = previous.probe.source_fingerprints()
    edge = previous.probe._hash_sources(config["edge"]["source_paths"])
    device = previous.probe._hash_sources(config["device"]["source_paths"])
    assert tuple(map(len, (cloud, edge, device))) == (15, 5, 13)
    worker = dict(
        pin_worker_source_inventory(
            runtime,
            cloud
            | edge
            | device
            | {name: digest(runtime / name) for name in PILOT_WORKER_SOURCE_PATHS},
            required_paths=PILOT_WORKER_SOURCE_PATHS,
        )
    )
    assert set(worker) == set(cloud) | set(edge) | set(device) | set(PILOT_WORKER_SOURCE_PATHS)
    assert "src/cloud_edge_robot_arm/repositories/event_autonomy/visual_capture_only.py" in worker
    assert all(
        worker[name] == expected
        for group in (cloud, edge, device)
        for name, expected in group.items()
    )
    return config_path, config, cloud, edge, device, worker


def role_probe_root(output):
    return HISTORICAL_0522 / "nominal" if read(output / "vault.json")["reuse_0522"] else output / "nominal"


def check_profile(args, runtime, manifest, previous):
    config_path, config, cloud, edge, device, worker = sources(runtime, previous)
    old = read(HISTORICAL_ROLE / "role-probe-report.json")
    assert not previous.freeze_evidence.verify_role_probe_evidence(HISTORICAL_ROLE)["available"]
    assert config["probe"]["warm_runs"] + 1 == previous.MAX_REQUESTS == len(MODES) // 2
    assert (config["probe"]["scenario_id"], config["probe"]["seed"]) == ("S01_NORMAL_STATIC", 0)
    assert old["edge_snapshot"]["source_hashes"] == edge
    original = ROOT / "data/model_control.db"
    database = args.output / "profile.snapshot.sqlite"
    if not database.exists():
        with (
            closing(sqlite3.connect(original.as_uri() + "?mode=ro", uri=True)) as source,
            closing(sqlite3.connect(database)) as destination,
        ):
            source.backup(destination)
    repository = previous.SQLiteModelProfileRepository(database)
    service = previous.ModelControlService(
        repository=repository, secret_store=previous.create_secret_store(original)
    )
    profile_id = repository.get_active_profile_id()
    assert profile_id
    profile = service.get_profile(profile_id)
    assert (
        profile.enabled
        and profile.secret_present
        and profile.model_name == previous.transport.MODEL
    )
    cfg = config["cloud"]
    assert cfg["profile_id"] in (None, profile_id)
    planner, cloud_snapshot = previous.resolve_cloud_role(
        service,
        profile_id,
        source_hashes=cloud,
        allow_paid=True,
        image_size=tuple(cfg["image_size"]),
        coordinate_system=cfg["coordinate_system"],
        grasp_profile=cfg["grasp_profile"],
        available_model_ids=cfg["available_model_ids"],
        expected_model_family=cfg["model_family"],
    )
    assert (
        planner.base_url == previous.transport.BASE_URL
        and planner.chat_path == previous.transport.PATH
    )
    request_settings = previous.cloud_request_settings(planner)
    assert request_settings == old["request_settings"]
    assert request_settings["timeout_s"] == 30.0
    assert request_settings["generation_parameters"] == previous.GENERATION
    binding = make_binding(
        planner,
        cloud_snapshot,
        previous.RoleProviderSnapshot(**old["edge_snapshot"]),
        device,
        old["edge_policy"],
        runtime,
    )
    assert binding.bundle.digest() != old["bundle_hash"]
    old_0522 = HISTORICAL_0522 / "nominal/probe"
    previous_proof = previous.freeze_evidence.verify_role_probe_evidence(old_0522)
    old_config_path = HISTORICAL_0522.parent / "role-runtime" / ROLE_CONFIG
    if previous_proof["available"]:
        old_report = previous_proof["report"]
        reuse = (
            previous_proof["scope"] == "NOMINAL_PROBE_ONLY"
            and digest(config_path) == digest(old_config_path)
            and old_report["bundle_hash"] == binding.bundle.digest()
            and old_report["request_settings"] == request_settings
            and old_report["device_source_hashes"] == device
            and old_report["edge_snapshot"]["source_hashes"] == edge
            and old_report["bundle"]["cloud_snapshot"]["source_hashes"] == cloud
        )
    else:
        reuse = False
    ready = {
        "runtime_commit": manifest["commit"],
        "runtime_tree": manifest["tree"],
        "runtime_manifest_sha256": digest(FROZEN / "role-runtime.json"),
        "model": previous.transport.MODEL,
        "profile_config_version": profile.config_version,
        "bundle_hash": binding.bundle.digest(),
        "worker_sources": worker,
        "role_source_counts": [len(cloud), len(edge), len(device)],
        "registered_endpoint_sha256": request_settings["endpoint_hash"],
        "historical_role_rejection": True,
        "maximum_posts": 0 if reuse else previous.MAX_REQUESTS,
        "reuse_0522": reuse,
        "historical_0522_current_verifier_available": previous_proof["available"],
        "historical_0522_current_verifier_errors": previous_proof["errors"],
    }
    return config_path, service, profile_id, ready


def configure_egress(previous, runtime, output):
    egress = previous.load_local(
        "current_role_egress",
        ROUNDS / "round-proposal-rgbd-vector-mask-sol-egress-preview-20261203/sol_egress.py",
    )
    egress.EGRESS = output
    egress.CONFIG = runtime / ROLE_CONFIG
    egress.product.NEXT = runtime
    egress.product.OLD_REPORT = CLOSEST / "role-probe-report.json"
    system, schema = egress.frozen_policy(previous)
    return egress, system, schema


def scan_previous_roles(runtime, previous):
    from scripts import probe_rgbd_roles

    config = probe_rgbd_roles.read_role_config(runtime / ROLE_CONFIG)
    current = (
        probe_rgbd_roles.source_fingerprints(),
        probe_rgbd_roles._hash_sources(config["edge"]["source_paths"]),
        probe_rgbd_roles._hash_sources(config["device"]["source_paths"]),
    )
    archive = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
    reports = 0
    inspected = []
    for candidate in sorted(archive.rglob("role-probe-report.json")):
        report = read(candidate)
        if report.get("status") != "PASS":
            continue
        cloud = report.get("bundle", {}).get("cloud_snapshot", {})
        if cloud.get("model_id") != "gpt-6.2-sol":
            continue
        reports += 1
        old = (cloud["source_hashes"], report["edge_snapshot"]["source_hashes"],
               report["device_source_hashes"])
        if old == current or candidate.parent == CLOSEST:
            proof = previous.freeze_evidence.verify_role_probe_evidence(candidate.parent)
            inspected.append(dict(
                report_sha256=digest(candidate),
                wire_verified=proof["available"],
                current_source_compatible=old == current,
                changed=[sorted(k for k in before.keys() | after.keys()
                                if before.get(k) != after.get(k))
                         for before, after in zip(old, current, strict=True)],
            ))
    closest = read(CLOSEST / "role-probe-report.json")
    assert len(inspected) >= 1 and all(not row["current_source_compatible"] for row in inspected)
    assert closest["bundle"]["cloud_snapshot"]["model_id"] == "gpt-6.2-sol"
    return {"historical_pass_reports": reports, "inspected": inspected, "same_source_roles": 0}


def main(args):
    runtime, manifest, previous = load_stage(args)
    if args.stage == "audit":
        save(args.output / "historical.json", scan_previous_roles(runtime, previous))
        return 0
    if args.stage == "preview":
        egress, system, schema = configure_egress(previous, runtime, args.output)
        select_software_egl(previous)
        egress.preview(previous, system, schema, args.output / f"preview-{args.mode}")
        return 0
    if args.stage == "egress-read":
        egress, system, schema = configure_egress(previous, runtime, args.output)
        proof = egress.verify_previews(previous, system, schema)
        save(args.output / "review.json", proof)
        return 0
    if args.stage == "budget":
        import check_vector_nominal_budget

        check_vector_nominal_budget.main(args.mode, args.output / f"budget-{args.mode}.json")
        return 0
    if args.stage == "asset":
        from cloud_edge_robot_arm.simulation.config import SimulatorConfig
        from cloud_edge_robot_arm.vision.capture import MuJoCoCaptureSession

        select_software_egl(previous)
        with ExitStack() as stack:
            import fcntl

            for path in previous.LOCKS:
                fcntl.flock(stack.enter_context(path.open("rb")), fcntl.LOCK_EX | fcntl.LOCK_NB)
            config = SimulatorConfig(render_rgb=True, render_depth=True, domain_randomization=False)
            capture = stack.enter_context(MuJoCoCaptureSession(config))
            frame = capture.capture_with_instances()
            assert (
                capture._backend.total_physics_steps == 0 and not capture._backend.command_records
            )
            assert frame.observation.scene_id == "S01_NORMAL_STATIC"
        save(
            args.output / "asset.json",
            {
                "runtime_manifest_sha256": digest(FROZEN / "role-runtime.json"),
                "frame_sha256": frame.observation.checksum_sha256,
                "steps": 0,
                "commands": 0,
            },
        )
        return 0
    if args.stage == "cold":
        package = role_probe_root(args.output)
        proof = previous.freeze_evidence.verify_role_probe_evidence(package / "probe")
        assert proof["available"] and proof["scope"] == "NOMINAL_PROBE_ONLY"
        report = proof["report"]
        assert report["bundle_hash"] == read(args.output / "vault.json")["bundle_hash"]
        assert report["bundle"]["cloud_snapshot"]["model_id"] == "gpt-6.2-sol"
        assert len(report["attempts"]) == 4
        for attempt in report["attempts"]:
            assert all(attempt[k] for k in ("parsed", "grounded", "target_hit", "destination_hit"))
        rows = [
            json.loads(line)
            for line in (package / "supervisor/capture.jsonl").read_text().splitlines()
        ]
        assert len(rows) == 4 and all(row["physics_steps"] == row["commands"] == 0 for row in rows)
        save(
            args.output / f"cold-{args.mode}.json",
            {
                "status": report["status"],
                "model": "gpt-6.2-sol",
                "bundle_hash": report["bundle_hash"],
                "role_report_sha256": digest(package / "probe/role-probe-report.json"),
                "verified_attempts": len(rows),
                "runtime_manifest_sha256": digest(FROZEN / "role-runtime.json"),
                "reused_0522": package == HISTORICAL_0522 / "nominal",
                "physics_steps": 0,
                "commands": 0,
            },
        )
        return 0

    config, service, profile_id, ready = check_profile(args, runtime, manifest, previous)
    if args.stage == "vault":
        save(args.output / "vault.json", ready)
        return 0

    assert ready == read(args.output / "vault.json")
    assert not ready["reuse_0522"], "Current source accepts the frozen 0522 role; use the two cold readers"
    assert (
        read(args.output / "asset.json")["runtime_manifest_sha256"]
        == ready["runtime_manifest_sha256"]
    )
    guard_sha = digest(Path(previous.__file__))
    for mode, count in MODES.items():
        proof = read(args.output / f"budget-{mode}.json")
        assert proof["mode"] == mode and proof["synthetic_posts"] == count
        assert proof["transport_sha256"] == guard_sha and proof["actual_cloud_requests"] == 0
    save(
        args.output / "verification.json",
        {
            "all_passed": True,
            "actual_cloud_requests": 0,
            "transport_sha256": guard_sha,
        },
    )
    egress, system, schema = configure_egress(previous, runtime, args.output)
    checked_preview = egress.verify_previews(previous, system, schema)
    assert checked_preview == read(args.output / "review.json")
    guard_class = egress.guarded_budget(previous, checked_preview["requests"], system)
    select_software_egl(previous)
    with patch.multiple(
        previous,
        TREE=runtime,
        CONFIG=config,
        OUTPUT=args.output / "nominal",
        CLAIM=args.output / "nominal.claim",
        OFFLINE=args.output,
        preflight=lambda: (
            service, profile_id, ready | {
                "egress_review_sha256": digest(args.output / "review.json"),
            }
        ),
        NominalBudget=guard_class,
    ):
        return previous.run()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("audit", "budget", "asset", "vault", "preview", "egress-read", "paid", "cold"))
    parser.add_argument("output", type=Path)
    parser.add_argument("host_network_namespace")
    parser.add_argument("--mode")
    args = parser.parse_args()
    os.umask(0o077)
    if args.stage != "paid":
        assert str(Path("/proc/self/ns/net").readlink()) != args.host_network_namespace
        sys.addaudithook(prohibit_network)
    raise SystemExit(main(args))
