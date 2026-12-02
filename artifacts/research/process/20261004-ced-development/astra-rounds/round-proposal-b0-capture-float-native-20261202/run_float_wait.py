"""Register and measure one capture-copy candidate through the original B0 worker."""

import importlib
import json
import sys
from contextlib import chdir
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
ROUNDS = HERE.parent
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
PRIVATE = CACHE / "b0-capture-float-native-01"
TRIAL = PRIVATE / "native"
NOMINAL = CACHE / "live-sol62-role-postfix-01"
LAST = CACHE / "b0-bootstrap-exact-row-native-01"
H5 = CACHE / "g4-canonical-v5-owner-01/v5/generation.json"
BACKEND = "src/cloud_edge_robot_arm/simulation/mujoco/backend.py"
STAGES = {
    "parent": ROUNDS / "round-proposal-b0-sqlite-bootstrap-exact-row-replay-20261202",
    "profile": ROUNDS / "round-proposal-b0-native-wait-eight-step-profile-20261202",
    "worker": ROUNDS / "round-proposal-b0-postfix-native-throughput-admission-20261202",
    "placement": ROUNDS / "round-proposal-b0-single-native-admission-20261202",
}


def bind_imports(tree):
    sys.path[:0] = [str(tree / "src"), str(tree), *(str(stage) for stage in STAGES.values())]
    parent = importlib.import_module("reprofile_native_wait")
    backend = Path(parent.profile.MuJoCoPhysicsBackend.__module__.replace(".", "/"))
    assert (tree / "src" / backend).with_suffix(".py") == tree / BACKEND
    loaded = Path(sys.modules[parent.profile.MuJoCoPhysicsBackend.__module__].__file__)
    assert loaded == tree / BACKEND
    return parent


def validate_inputs(previous):
    for fix in (
        HERE / "plan.json",
        ROUNDS / "round-proposal-b0-float-catalog-seed-20261202/plan.json",
    ):
        manifest = previous.read(fix)["input_sha256"]
        assert all(previous.digest(ROOT / name) == sha for name, sha in manifest.items())
    historical = previous.read(STAGES["worker"] / "plan.json")
    for name, digest in historical["inputs_sha256"].items():
        assert previous.digest(ROOT / name) == digest, name
    return historical


def checked_roles(previous, tree, authority):
    planner, binding = previous.bind_offline_role(authority)
    assert binding.root == tree and planner._api_key == ""
    sources = (
        binding.bundle.cloud_snapshot.source_hashes,
        binding.edge_snapshot.source_hashes,
        binding.device_source_hashes,
    )
    assert tuple(len(source) for source in sources) == (15, 5, 13)
    expected = {}
    for source in sources:
        for name, digest in source.items():
            assert expected.setdefault(name, digest) == digest
    assert BACKEND not in expected
    for name in previous.pilot_worker.PILOT_WORKER_SOURCE_PATHS:
        digest = previous.digest(tree / name)
        assert expected.setdefault(name, digest) == digest
    verified = previous.pilot_worker.pin_worker_source_inventory(
        tree, expected, required_paths=previous.pilot_worker.PILOT_WORKER_SOURCE_PATHS
    )
    assert len(verified) == 53 and dict(verified) == expected
    assert expected[BACKEND] == previous.digest(tree / BACKEND)
    return {
        "root": str(tree),
        "backend_sha256": expected[BACKEND],
        "role_sources": [15, 5, 13],
        "inventory": expected,
        "nominal_probe_only": True,
    }, (planner, binding)


def reset_geometry(previous, registered, row):
    scene = previous.SceneSpec.model_validate(registered["row"]["scene"])
    identity = previous.SceneSpec.from_parameters(
        scene.scene_parameters, scene.asset_family_hash, scene.seed
    )
    assert (
        scene.group_id == identity.group_id and scene.scene_hash == registered["row"]["scene_hash"]
    )
    assert scene.scene_hash == identity.scene_hash
    assert row["physics_step"] == 0 and row["sim_time_s"] == 0.0 and row["episode_id"]
    geometry = previous.placements.fields(
        row["object_geom_position_m"],
        row["region_center_m"],
        row["region_half_extent_m"],
        row["object_half_extent_m"],
    )
    return scene, geometry


def g4_reset(previous, allocations):
    generation = previous.read(H5)
    assert len(allocations) == 11
    for path in allocations:
        allocation = previous.read(path)
        raw = Path(allocation["output"])
        registered = previous.read(raw / "execution-plan.json")
        assert allocation["assignment_id"] == registered["row"]["assignment_id"]
        assert registered["seed"] == generation["seed"] == 2026100507
        trace = raw / "raw-observations.jsonl"
        original_result = previous.read(raw / "result.json")
        digest = previous.digest(trace)
        assert digest == original_result["payload_hashes"][trace.name]
        with trace.open("rb") as stream:
            reset = [row for line in stream if (row := json.loads(line))["physics_step"] == 0]
        [initial] = reset
        scene, geometry = reset_geometry(previous, registered, initial)
        ordinal = int(allocation["assignment_id"][-4:])
        if ordinal >= 3:
            names = (
                ("cold-readback-a.json", "cold-readback-b.json")
                if ordinal == 3
                else ("cold-a.json", "cold-b.json")
            )
            cold_a, cold_b = (raw.parent / name for name in names)
            assert cold_a.read_bytes() == cold_b.read_bytes()
        if ordinal == 11:
            assert (scene.seed, scene.group_id) == (
                2026103278,
                "g-579ba1c7e10f84458b786c439c98949a",
            )
            assert scene.seed != registered["seed"]
        yield {
            "assignment": allocation["assignment_id"],
            "scene_group": scene.group_id,
            "scene_hash": scene.scene_hash,
            "scene_seed": scene.seed,
            "protocol_generation_seed": registered["seed"],
            "reset_sha256": digest,
            "geometry": geometry,
        }


def catalog(parent):
    previous = parent.previous
    with chdir(ROOT):
        settings, pools, references, existing = parent.candidate_sources()
    later = previous.read(LAST / "registration.json")
    setup = previous.read(LAST / "native-timing.json")["setup"]
    assert (
        setup["physics_step"] == 120 and setup["commands"] == 0 and later["scene"]["seed"] == 984568
    )
    known = {(group, tuple(sorted(fields.items()))) for _, group, fields in references}
    source_count = len(references)
    used = {984562, 984566, 984567, 984568}
    duplicate_geometries = []

    def add(source, group, geometry):
        key = group, tuple(sorted(geometry.items()))
        existing.add(group)
        if key in known:
            duplicate_geometries.append((source, group))
        else:
            known.add(key)
            references.append((source, group, geometry))

    add("prior_budget_profile", later["scene"]["group_id"], setup["observed_geometry"])
    allocations = sorted(Path(previous.read(H5)["allocation_directory"]).glob("*.json"))
    resets = list(g4_reset(previous, allocations))
    assert len({row["scene_seed"] for row in resets}) == 11
    for reset in resets:
        used.add(reset["scene_seed"])
        add(reset["assignment"], reset["scene_group"], reset["geometry"])
    paid = CACHE / "g4-sol62-grasp-prefix-01/paid-egl-02/raw"
    paid_report = previous.read(
        ROUNDS / "round-proposal-g4-sol62-grasp-prefix-20261202/independent.public.json"
    )
    paid_reset = previous.read(paid / "physics.json")[0]
    paid_source = previous.digest(paid / "physics.json")
    assert (
        paid_source == paid_report["raw_sha256"]["physics.json"] and paid_reset["physics_step"] == 0
    )
    add(
        "sol_after_grasp_development",
        paid_reset["episode_id"],
        previous.placements.fields(
            paid_reset["object_position_m"],
            paid_reset["region_center_xy_m"],
            paid_reset["region_half_extent_xy_m"],
        ),
    )
    summary = {
        "prior_references": source_count,
        "current_references": len(references),
        "deduplicated_additions": duplicate_geometries,
        "g4_reset_rows": resets,
        "paid_grasp_prefix_reset_sha256": paid_source,
        "g4_allocations": {path.name: previous.digest(path) for path in allocations},
    }
    return settings, pools, references, existing, used, summary


def registration(parent):
    previous = parent.previous
    settings, pools, references, groups, seeds, summary = catalog(parent)
    config = previous.placements.pool_config(settings, groups)
    limit = 2 * previous.read(previous.placements.POLICY)["radius_per_side_m"]
    rejected = []
    for seed in range(984569, 994569):
        scene = previous.sample_scene(config, seed)
        if seed in seeds or scene.group_id in groups:
            rejected.append({"seed": seed, "reason": "EXISTING_SCENE"})
            continue
        xml, geometry = previous.placements.compiled_geometry(scene)
        nearest = min(
            (previous.placements.separation(geometry, row) for row in references),
            key=lambda row: row["axis_gap_m"],
        )
        if nearest["axis_gap_m"] > limit:
            break
        rejected.append({"seed": seed, "nearest": nearest})
    else:
        raise RuntimeError("no source-separated B0 scene in the approved sequence")
    old = previous.read(LAST / "registration.json")
    result = old | {
        "scope": "NO_MODEL_NATIVE_WAIT_CAPTURE_FLOAT",
        "scene": scene.model_dump(mode="json"),
        "scene_hash": scene.scene_hash,
        "scene_xml_sha256": xml,
        "geometry": geometry,
        "nearest_reference": nearest,
        "references_compared": len(references),
        "rejected_candidates": rejected,
        "pool_digest": previous.content_digest(pools),
        "geometry_radius_limit_m": limit,
        "capture_backend_sha256": previous.digest(Path.cwd() / BACKEND),
    }
    return result, (settings, pools, references, groups), summary


def software_renderer():
    import mujoco
    from OpenGL import GL

    context = mujoco.GLContext(32, 32)
    try:
        context.make_current()
        renderer = GL.glGetString(GL.GL_RENDERER).decode()
        vendor = GL.glGetString(GL.GL_VENDOR).decode()
    finally:
        context.free()
    assert "llvmpipe" in renderer.lower() and "mesa" in vendor.lower()
    return {"renderer": renderer, "vendor": vendor, "mujoco": mujoco.__version__}


def main(stage):
    assert sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
    tree = Path.cwd()
    assert tree.parent == PRIVATE and tree.name in {"baseline", "candidate"}
    parent = bind_imports(tree)
    previous, profile = parent.previous, parent.profile
    authority = validate_inputs(previous)
    previous.NOMINAL = NOMINAL
    if stage == "verify-role":
        role, _ = checked_roles(previous, tree, authority)
        print(json.dumps(role, sort_keys=True, indent=2))
        return
    assert tree.name == "candidate" and stage in {"register", "run"}
    role = previous.read(PRIVATE / "candidate.role.json")
    assert len(role["inventory"]) == 53 and role["root"] == str(tree)
    assert all(previous.digest(tree / name) == value for name, value in role["inventory"].items())
    registered, sources, summary = registration(parent)
    if stage == "register":
        TRIAL.mkdir(mode=0o700)
        previous.write(TRIAL / "registration.json", registered)
        previous.write(TRIAL / "reference-ledger.json", summary)
        print(registered["scene"]["seed"], registered["references_compared"])
        return
    assert registered == previous.read(TRIAL / "registration.json")
    assert summary == previous.read(TRIAL / "reference-ledger.json")
    assert profile.verify_descriptors() == 16
    previous.write(TRIAL / "egl.json", software_renderer())

    def diagnose(planner, robot, capture, policy, registration, refs):
        runtime = policy.worker_runtime
        assert dict(runtime.source.source_hashes) == role["inventory"]
        assert runtime.source.source_root == tree
        previous.write(TRIAL / "actual-worker-sources.json", role["inventory"])
        return profile.diagnose_episode(planner, robot, capture, policy, registration, refs)

    with (
        patch.object(profile, "ROOT", TRIAL),
        patch.object(previous, "ROOT", TRIAL),
        patch.object(previous, "check_pins", lambda: validate_inputs(previous)),
        patch.object(previous, "registered_sources", lambda: sources),
        patch.object(previous, "diagnose_episode", diagnose),
    ):
        previous.run()
    assert catalog(parent)[-1] == summary
    imports = {}
    for name, module in tuple(sys.modules.items()):
        path = getattr(module, "__file__", None)
        if path and (name == "cloud_edge_robot_arm" or name.startswith("cloud_edge_robot_arm.")):
            source = Path(path).resolve(strict=True)
            imports[source.relative_to(tree).as_posix()] = previous.digest(source)
    manifests = previous.read(PRIVATE / "source-manifests.json")
    assert all(manifests[1][name] == sha for name, sha in imports.items())
    previous.write(TRIAL / "imported-project.json", imports)


if __name__ == "__main__":
    main(sys.argv[1])
