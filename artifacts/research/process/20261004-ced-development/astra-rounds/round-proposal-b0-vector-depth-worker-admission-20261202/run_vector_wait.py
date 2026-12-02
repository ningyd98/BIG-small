"""Admit and run one isolated vector-depth B0 WAIT without network or motion commands."""

import argparse
import fcntl
import json
import os
import sys
from contextlib import ExitStack, chdir
from importlib import import_module
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
PRIVATE = CACHE / "b0-vector-depth-worker-admission-01"
OFFLINE = CACHE / "live-sol62-role-vector-depth-offline-01"
CANDIDATE = OFFLINE / "candidate"
CONTROL = CACHE / "b0-recording-critical-path-01/A"
NOMINAL = CACHE / "live-sol62-role-vector-depth-01"
PRIOR = CACHE / "b0-capture-float-native-01/native"
PREVIOUS_NOMINAL = CACHE / "live-sol62-role-postfix-01"
OLD_ROUND = HERE.parent / "round-proposal-b0-capture-float-native-20261202"
OBS = "src/cloud_edge_robot_arm/vision/observations.py"
NEW_BUNDLE = "0b21eb96e48c8cfdcccc8f22722dc3ddb46e743da2a9c90a7289d656463f8941"
LOCKS = (
    ROOT / "cache/worktrees/harness-candidate-v10-phase2-20261121"
    "/experiments/results/g1-visibility-pose-repair-20261124/egl.lock",
    HERE.parent.parent / "astra-repair-execution/R07/producer/renderer.lock",
)
sys.path.insert(0, str(OLD_ROUND))

import run_float_wait as old  # noqa: E402


def verify_inputs(previous):
    manifest = previous.read(HERE / "plan.json")["input_sha256"]
    assert all(previous.digest(ROOT / name) == sha for name, sha in manifest.items())
    with chdir(ROOT):
        return old.validate_inputs(previous)


def role_check(parent, tree, positive_control=False):
    previous = parent.previous
    historical = previous.read(PRIOR / "actual-worker-sources.json")
    original = verify_inputs(previous)
    if positive_control:
        with patch.object(previous, "NOMINAL", PREVIOUS_NOMINAL):
            identity, _ = old.checked_roles(previous, tree, original)
        assert identity["inventory"] == historical
        return identity, original

    supervisor = NOMINAL / "supervisor"
    receipt, twin = (supervisor / f"vector-cold-{suffix}.json" for suffix in "ab")
    assert receipt.read_bytes() == twin.read_bytes()
    roles = previous.read(receipt)
    assert roles["available"] and roles["scope"] == "NOMINAL_PROBE_ONLY"
    assert roles["http_requests"] == 4 and roles["physics_steps"] == roles["commands"] == 0
    assert (
        roles["bundle_hash"] == NEW_BUNDLE
        and previous.digest(NOMINAL / "probe/role-probe-report.json") == roles["role_probe_sha256"]
    )
    successor = original | {"derived_bundle_hash": NEW_BUNDLE}
    failures = []
    for nominal, authority in ((PREVIOUS_NOMINAL, original), (NOMINAL, original)):
        with patch.object(previous, "NOMINAL", nominal):
            try:
                old.checked_roles(previous, tree, authority)
            except AssertionError as error:
                failures.append(type(error).__name__)
            else:
                raise AssertionError("candidate accepted an obsolete role")
    with patch.object(previous, "NOMINAL", NOMINAL):
        identity, _ = old.checked_roles(previous, tree, successor)
    paths = identity["inventory"]
    assert paths.keys() == historical.keys() and len(paths) == 53
    assert [name for name in paths if paths[name] != historical[name]] == [OBS]
    from cloud_edge_robot_arm.vision import observations

    assert Path(observations.__file__).resolve() == tree / OBS
    numpy = import_module("numpy")
    assert callable(numpy.frombuffer) and callable(numpy.isfinite)
    return identity | {
        "bundle_hash": NEW_BUNDLE,
        "rejected_controls": failures,
        "numpy_version": numpy.__version__,
        "nominal_cold_sha256": previous.digest(receipt),
    }, successor


def additional_resets(previous, allocations):
    for number, allocation_path in enumerate(allocations, 12):
        allocation = previous.read(allocation_path)
        raw = Path(allocation["output"])
        registration = previous.read(raw / "execution-plan.json")
        result = previous.read(raw / "result.json")
        assert allocation["assignment_id"] == result["assignment_id"] == f"recovery-{number:04}"
        assert registration["seed"] == 2026100507
        trace = raw / "raw-observations.jsonl"
        digest = previous.digest(trace)
        assert digest == result["payload_hashes"][trace.name]
        with trace.open() as stream:
            [first] = [row for line in stream if (row := json.loads(line))["physics_step"] == 0]
        scene, geometry = old.reset_geometry(previous, registration, first)
        expected_group = {
            12: "g-72ece29905f1114aab1d0771c1ef080c",
            13: "g-e174eadb52174f8c4cf929d741b60f75",
        }[number]
        assert scene.seed == 2026103279 + number - 12 and scene.group_id == expected_group
        a, b = (raw.parent / f"cold-{suffix}.json" for suffix in "ab")
        assert a.read_bytes() == b.read_bytes()
        assert previous.read(a)["scene_hash"] == scene.scene_hash
        yield {
            "assignment": allocation["assignment_id"],
            "scene_group": scene.group_id,
            "scene_hash": scene.scene_hash,
            "scene_seed": scene.seed,
            "protocol_generation_seed": registration["seed"],
            "reset_sha256": digest,
            "geometry": geometry,
        }


def check_reset_state(frame, state):
    assert state == frame["physics_state_hash"]
    assert frame["pass_state_hashes"] == [state] * 3


def nominal_geometry(previous):
    from cloud_edge_robot_arm.simulation.config import SimulatorConfig
    from cloud_edge_robot_arm.simulation.models import PhysicalScenarioConfig
    from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend
    from cloud_edge_robot_arm.simulation.mujoco.camera import MuJoCoRGBDCamera

    path = NOMINAL / "probe/attempt-00/observation.json"
    frame = previous.read(path)
    assert frame["scene_id"] == "S01_NORMAL_STATIC"
    backend = MuJoCoPhysicsBackend()
    try:
        backend.initialize(
            SimulatorConfig(
                seed=0,
                domain_randomization=False,
                camera_width=320,
                camera_height=240,
                render_rgb=True,
                render_depth=True,
            )
        )
        backend.reset(PhysicalScenarioConfig.scenario("S01_NORMAL_STATIC", seed=0))
        actual = backend.current_physics_observation()
        assert backend.total_physics_steps == 0 and not backend.command_records
        state = MuJoCoRGBDCamera._physics_state_hash(backend._data)
        assert backend._data.time == 0.0 and backend._data.qpos[0] == -0.8
        check_reset_state(frame, state)
        return previous.placements.fields(
            actual.object_geom_position_m,
            actual.region_center_m,
            actual.region_half_extent_m,
            actual.object_half_extent_m,
        ), {
            "first_original_observation_sha256": previous.digest(path),
            "physics_state_sha256": state,
            "geometry_source": "SAME_CONFIG_ZERO_STEP_RESET",
            "original_render_pass_hashes": frame["pass_state_hashes"],
        }
    finally:
        backend.shutdown()


def catalog(parent):
    previous = parent.previous
    authority = previous.read(old.H5)
    allocations = sorted(Path(authority["allocation_directory"]).glob("*.json"))
    assert len(allocations) == 13
    assert [path.name for path in allocations] == [
        f"recovery-{index:04}-attempt-1.json" for index in range(1, 14)
    ]
    former = previous.read(PRIOR / "reference-ledger.json")
    hashes = {path.name: previous.digest(path) for path in allocations}
    assert {path.name: hashes[path.name] for path in allocations[:11]} == former["g4_allocations"]
    with (
        patch.object(old, "g4_reset", wraps=old.g4_reset) as historical,
        patch.object(previous, "NOMINAL", PREVIOUS_NOMINAL),
        patch.object(Path, "glob", autospec=True, side_effect=prefix_glob(allocations)),
    ):
        settings, pools, references, groups, seeds, summary = old.catalog(parent)
    assert historical.call_count == 1 and summary == former

    known = {(group, tuple(sorted(values.items()))) for _, group, values in references}
    deduplicated = []

    def add(source, group, values):
        groups.add(group)
        key = group, tuple(sorted(values.items()))
        if key in known:
            deduplicated.append([source, group])
        else:
            known.add(key)
            references.append((source, group, values))

    later = list(additional_resets(previous, allocations[11:]))
    for row in later:
        seeds.add(row["scene_seed"])
        add(row["assignment"], row["scene_group"], row["geometry"])
    old_registration = previous.read(PRIOR / "registration.json")
    measured = previous.read(PRIOR / "native-timing.json")["setup"]
    assert old_registration["scene"]["seed"] == 984569 and measured["physics_step"] == 120
    seeds.add(984569)
    add(
        "prior_float_copy_native_wait",
        old_registration["scene"]["group_id"],
        measured["observed_geometry"],
    )
    geometry, geometry_receipt = nominal_geometry(previous)
    add("vector_nominal_same_state_zero_step", "S01_NORMAL_STATIC", geometry)
    return (
        settings,
        pools,
        references,
        groups,
        seeds,
        summary
        | {
            "g4_allocations": hashes,
            "g4_reset_rows": summary["g4_reset_rows"] + later,
            "current_references": len(references),
            "successor_duplicate_references": deduplicated,
            "vector_nominal_geometry": geometry,
            "vector_nominal_geometry_provenance": geometry_receipt,
        },
    )


def prefix_glob(allocations):
    """Limit only the historical allocation lookup to its fixed 11-entry prefix."""
    glob = Path.glob

    def original_prefix(path, pattern):
        if path == allocations[0].parent and pattern == "*.json":
            return iter(allocations[:11])
        return glob(path, pattern)

    return original_prefix


def register(parent):
    previous = parent.previous
    settings, pools, refs, groups, seeds, catalog_receipt = catalog(parent)
    config = previous.placements.pool_config(settings, groups)
    limit = 2 * previous.read(previous.placements.POLICY)["radius_per_side_m"]
    rejected = []
    for seed in range(984570, 994570):
        scene = previous.sample_scene(config, seed)
        if seed in seeds or scene.group_id in groups:
            rejected.append({"seed": seed, "reason": "EXISTING_SCENE"})
            continue
        xml, geometry = previous.placements.compiled_geometry(scene)
        nearest = min(
            (previous.placements.separation(geometry, row) for row in refs),
            key=lambda row: row["axis_gap_m"],
        )
        if nearest["axis_gap_m"] > limit:
            break
        rejected.append({"seed": seed, "nearest": nearest})
    else:
        raise ValueError("no approved geometry")
    initial = previous.read(PRIOR / "registration.json")
    record = initial | {
        "scope": "NO_MODEL_NATIVE_WAIT_VECTOR_DEPTH",
        "bundle_hash": NEW_BUNDLE,
        "scene": scene.model_dump(mode="json"),
        "scene_hash": scene.scene_hash,
        "scene_xml_sha256": xml,
        "geometry": geometry,
        "nearest_reference": nearest,
        "references_compared": len(refs),
        "rejected_candidates": rejected,
        "pool_digest": previous.content_digest(pools),
        "geometry_radius_limit_m": limit,
    }
    return record, (settings, pools, refs, groups), catalog_receipt


def run(parent, role, authority, record, sources):
    previous, profile = parent.previous, parent.profile
    assert previous.read(PRIVATE / "role.json") == role
    assert record["bundle_hash"] == authority["derived_bundle_hash"]
    scene = previous.SceneSpec.model_validate(record["scene"])
    assert previous.assignment(scene, record)["role_bundle_hash"] == NEW_BUNDLE
    assert profile.verify_descriptors() == 16
    assert os.environ.get("MUJOCO_GL") == "egl" and os.environ.get("LIBGL_ALWAYS_SOFTWARE") == "1"

    def diagnose(planner, robot, capture, policy, registration, refs):
        runtime = policy.worker_runtime
        assert runtime.source.source_root == CANDIDATE
        assert dict(runtime.source.source_hashes) == role["inventory"]
        previous.write(PRIVATE / "actual-worker-sources.json", role["inventory"])
        return profile.diagnose_episode(planner, robot, capture, policy, registration, refs)

    previous.write(PRIVATE / "egl.json", old.software_renderer())
    with (
        patch.object(profile, "ROOT", PRIVATE),
        patch.object(previous, "ROOT", PRIVATE),
        patch.object(previous, "NOMINAL", NOMINAL),
        patch.object(previous, "check_pins", lambda: authority),
        patch.object(previous, "registered_sources", lambda: sources),
        patch.object(previous, "diagnose_episode", diagnose),
    ):
        previous.run()


def main(stage):
    assert sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
    tree = Path.cwd()
    control = stage == "control"
    assert tree == (CONTROL if control else CANDIDATE)
    parent = old.bind_imports(tree)
    previous = parent.previous
    sys.addaudithook(previous.forbid_network)
    role, authority = role_check(parent, tree, control)
    if stage in ("verify-role", "control"):
        print(json.dumps(role, sort_keys=True, indent=2))
        return
    with ExitStack() as stack:
        for lock in LOCKS:
            file = stack.enter_context(lock.open("rb"))
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert "llvmpipe" in old.software_renderer()["renderer"].lower()
        record, sources, receipt = register(parent)
        if stage == "register":
            PRIVATE.mkdir(mode=0o700)
            previous.write(PRIVATE / "role.json", role)
            previous.write(PRIVATE / "registration.json", record)
            previous.write(PRIVATE / "reference-ledger.json", receipt)
            print(
                json.dumps(
                    {"seed": record["scene"]["seed"], "references": record["references_compared"]}
                )
            )
            return
        assert previous.read(PRIVATE / "registration.json") == record
        assert previous.read(PRIVATE / "reference-ledger.json") == receipt
        run(parent, role, authority, record, sources)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("control", "verify-role", "register", "run"))
    main(parser.parse_args().stage)
