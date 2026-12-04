"""Exercise PLAN request loss through the newly qualified production pilot."""

import argparse
import fcntl
import json
import math
import os
import sys
from contextlib import ExitStack
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_live_role import (
    HERE,
    ROOT,
    digest,
    load_stage,
    make_binding,
    prohibit_network,
    read,
    save,
    select_software_egl,
)


def geometry_key(group, fields):
    if not all(type(value) in {int, float} and math.isfinite(value) for value in fields.values()):
        raise ValueError("nonfinite history geometry")
    return group, tuple(sorted(fields.items()))


def require_history(inventory, seeds, groups, geometries, timing_hash):
    for entry in inventory.values():
        if entry["seed"] not in seeds or entry["group"] not in groups:
            raise ValueError("missing consumed development seed or group")
        if not all(geometry_key(entry["group"], pose) in geometries for pose in entry["poses"]):
            raise ValueError("missing consumed development geometry")
    if timing_hash != inventory[984576]["timing_sha256"]:
        raise ValueError("historical timing checksum changed")


def include_consumed_history(historical, registrar, references, groups, seeds):
    c = historical.source.PREVIOUS
    a = read(c / "registration.json")
    a_timing = read(c / "native-timing.json")["setup"]
    legacy = historical.NATIVE
    b = read(legacy / "registration.json")
    b_timing_path = legacy / "native-timing.json"
    b_timing = read(b_timing_path)["setup"]
    successor = HERE.parent / "round-proposal-plan-wait-live-sol62-worker-history-20261205"
    plan = read(successor / "plan.json")
    timing_hash = digest(b_timing_path)
    pinned_timing_hash = plan["inputs_sha256"][str(b_timing_path.relative_to(ROOT))]
    assert (
        digest(legacy / "registration.json")
        == plan["inputs_sha256"][str((legacy / "registration.json").relative_to(ROOT))]
    )
    a_scene, b_scene = (registrar.SceneSpec.model_validate(row["scene"]) for row in (a, b))
    assert a_scene.seed == 984572 and b_scene.seed == 984576
    assert b_scene.scene_hash == b["scene_hash"]
    b_xml, b_geometry = registrar.placements.compiled_geometry(b_scene)
    assert b_xml == b["scene_xml_sha256"] and b_geometry == b["geometry"]
    assert b["zero_step"]["physics_step"] == 0 and b_timing["physics_step"] == 120
    assert b["geometry"] == b["zero_step"]["geometry"] == b_timing["observed_geometry"]

    used = ROOT / "cache/research/proposal-all-tests-sol62-20261130/g3-plan-request-loss-984580"
    former = read(used / "preflight-a.json")
    case = former["assignment"]
    assert case["physics_seed"] == 984580
    inventory = {
        984572: {
            "seed": 984572,
            "group": a_scene.group_id,
            "poses": [a["geometry"], a_timing["observed_geometry"]],
        },
        984576: {
            "seed": 984576,
            "group": b_scene.group_id,
            "poses": [b["geometry"]],
            "physical_source_steps": [0, 120],
            "registration_sha256": digest(legacy / "registration.json"),
            "timing_sha256": pinned_timing_hash,
        },
        984580: {"seed": 984580, "group": case["group_id"], "poses": [former["geometry"]]},
    }
    geometries = {geometry_key(group, fields) for _, group, fields in references}
    for seed in (984576, 984580):
        entry = inventory[seed]
        group, fields = entry["group"], entry["poses"][0]
        seeds.add(seed)
        groups.add(group)
        key = geometry_key(group, fields)
        if key not in geometries:
            references.append((f"consumed-native-{seed}", group, fields))
            geometries.add(key)
    require_history(inventory, seeds, groups, geometries, timing_hash)
    b_group = b_scene.group_id
    controls = [
        (f"missing_seed_{seed}", seeds - {seed}, groups, geometries, timing_hash)
        for seed in inventory
    ] + [
        ("missing_group", seeds, groups - {b_group}, geometries, timing_hash),
        (
            "missing_geometry",
            seeds,
            groups,
            geometries - {geometry_key(b_group, b["geometry"])},
            timing_hash,
        ),
        ("changed_timing_digest", seeds, groups, geometries, "0" * 64),
    ]
    rejected = []
    for name, *modified in controls:
        try:
            require_history(inventory, *modified)
        except ValueError:
            rejected.append(name)
        else:
            raise AssertionError(f"history negative control passed unexpectedly: {name}")
    return {"consumed": inventory, "rejected_negative_controls": rejected}


def preflight(args, runtime, manifest, previous):
    from cloud_edge_robot_arm.research.network import NetworkSchedule
    from cloud_edge_robot_arm.vision.model_resolver import (
        ModelConfigSnapshot,
        resolve_visual_planner,
    )

    role_dir = args.output / "nominal/probe"
    left, right = (args.output / f"cold-{label}.json" for label in "ab")
    assert left.read_bytes() == right.read_bytes()
    cold = read(left)
    assert cold["role_report_sha256"] == digest(role_dir / "role-probe-report.json")
    qualified = previous.freeze_evidence.verify_role_probe_evidence(role_dir)
    assert qualified["available"] and qualified["scope"] == "NOMINAL_PROBE_ONLY"
    report = qualified["report"]
    frozen_cloud = previous.RoleProviderSnapshot(**report["bundle"]["cloud_snapshot"])
    settings = report["request_settings"]
    model = ModelConfigSnapshot(
        provider=settings["provider"],
        model=settings["model"],
        endpoint=previous.transport.BASE_URL,
        weight_digest=settings["weight_digest"],
        quantization=settings["quantization"],
        image_size=tuple(settings["image_size"]),
        generation_parameters=settings["generation_parameters"],
        timeout_s=settings["timeout_s"],
        coordinate_system=settings["coordinate_system"],
        grasp_profile=settings["grasp_profile"],
    )
    planner = resolve_visual_planner(model, chat_path=settings["chat_path"], allow_paid=True)
    planner.role_config_version = settings["config_version"]
    planner.role_snapshot = frozen_cloud
    assert previous.cloud_request_settings(planner) == settings and planner._api_key == ""
    binding = make_binding(
        planner,
        frozen_cloud,
        previous.RoleProviderSnapshot(**report["edge_snapshot"]),
        report["device_source_hashes"],
        report["edge_policy"],
        runtime,
    )
    assert binding.bundle.digest() == cold["bundle_hash"]

    prior_path = HERE.parent / "round-proposal-b0-sensor-frame-freeze-native-20261203"
    sys.path.insert(0, str(prior_path))
    import run_native as historical

    diagnostics = historical.vector.old.bind_imports(runtime)
    registrar = diagnostics.previous
    config, pools, references, groups, seeds, receipt = historical.refreshed_catalog(diagnostics)
    history = include_consumed_history(historical, registrar, references, groups, seeds)
    pool_config = registrar.placements.pool_config(config, groups)
    limit = 2 * read(registrar.placements.POLICY)["radius_per_side_m"]
    rejected = []
    for seed in range(984581, 994573):
        scene = registrar.sample_scene(pool_config, seed)
        if seed in seeds or scene.group_id in groups:
            rejected.append({"seed": seed, "reason": "EXISTING_SCENE"})
            continue
        xml, geometry = registrar.placements.compiled_geometry(scene)
        nearest = min(
            (registrar.placements.separation(geometry, row) for row in references),
            key=lambda row: row["axis_gap_m"],
        )
        if nearest["axis_gap_m"] > limit:
            break
        rejected.append({"seed": seed, "nearest": nearest})
    else:
        raise ValueError("no independent development pose")

    assignment = registrar.assignment(
        scene,
        {
            "bundle_hash": binding.bundle.digest(),
            "pool_digest": registrar.content_digest(pools),
        },
    )
    name = f"dev-g3-plan-request-loss-fixed-{scene.seed}"
    assignment["assignment_id"] = name + "::B0@5"
    assignment["base_assignment"]["assignment_id"] = name
    assignment["network_schedule"] = NetworkSchedule(
        schedule_id=name, rtt_ms=0, jitter_fraction=0, loss_rate=1.0, seed=seed
    ).model_dump(mode="json")
    for module_name, module in tuple(sys.modules.items()):
        if module_name.startswith("cloud_edge_robot_arm") and getattr(module, "__file__", None):
            assert Path(module.__file__).is_relative_to(runtime), module_name
    return (
        planner,
        binding,
        {
            "commit": manifest["commit"],
            "tree": manifest["tree"],
            "assignment": assignment,
            "compiled_scene_sha256": xml,
            "geometry": geometry,
            "nearest_reference": nearest,
            "references_compared": len(references),
            "rejected_candidates": rejected,
            "historical_catalog": receipt,
            "consumed_history": history,
            "independence_threshold_m": limit,
            "role_report_sha256": cold["role_report_sha256"],
            "worker_sources": read(args.output / "vault.json")["worker_sources"],
            "provider_requests_allowed": 0,
        },
    )


def main(args):
    runtime, manifest, previous = load_stage(args)
    planner, binding, registration = preflight(args, runtime, manifest, previous)
    if args.stage == "preflight":
        save(args.output / f"worker-preflight-{args.mode}.json", registration)
        return
    from scripts.run_rgbd_pilot import _RoleBoundPilotExecutor

    left, right = (args.output / f"worker-preflight-{label}.json" for label in "ab")
    assert left.read_bytes() == right.read_bytes()
    canonical = json.dumps(registration, indent=2, sort_keys=True, allow_nan=False) + "\n"
    assert left.read_bytes() == canonical.encode("utf-8")
    assert not (args.output / "worker").exists()
    with ExitStack() as locks:
        for path in previous.LOCKS:
            fcntl.flock(locks.enter_context(path.open("rb")), fcntl.LOCK_EX | fcntl.LOCK_NB)
        select_software_egl(previous)
        save(
            args.output / "worker.claim.json",
            {
                "registration_sha256": digest(left),
                "network_namespace_isolated": True,
                "candidate_commit": manifest["commit"],
            },
        )
        out = args.output / "worker"
        case = out / "case"
        case.mkdir(parents=True)
        execute = _RoleBoundPilotExecutor(
            {"role_probe": args.output / "nominal/probe", "timeout_s": 120},
            planner,
            binding,
            out,
        )
        row = execute(registration["assignment"], case)
        save(out / "outcome.json", row)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("preflight", "run"))
    parser.add_argument("output", type=Path)
    parser.add_argument("host_network_namespace")
    parser.add_argument("--mode", choices=("a", "b"))
    args = parser.parse_args()
    os.umask(0o077)
    assert str(Path("/proc/self/ns/net").readlink()) != args.host_network_namespace
    sys.addaudithook(prohibit_network)
    main(args)
