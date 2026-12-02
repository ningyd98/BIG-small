"""Register an independent geometry and run the original eight-step worker diagnostic."""

import argparse
import fcntl
import json
import os
import sys
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import refresh_nominal_successor as successor  # noqa: E402

source = successor.parent
ROOT, TREE, CACHE = source.ROOT, source.TREE, source.CACHE
NATIVE = source.PRIVATE / "native"
CHECKS = successor.CHECKS
VECTOR = source.HERE.parent / "round-proposal-b0-vector-depth-worker-admission-20261202"
sys.path.insert(0, str(VECTOR))
import read_vector_wait as previous_reader  # noqa: E402
import run_vector_wait as vector  # noqa: E402

from cloud_edge_robot_arm.simulation.config import SimulatorConfig  # noqa: E402

digest, read, write = source.digest, source.read, source.write


def nominal_identity(receipt, directory):
    report_path = directory / "probe/role-probe-report.json"
    start_path = directory / "supervisor/started.json"
    if receipt["role_probe_sha256"] != digest(report_path):
        raise ValueError("nominal report does not belong to the current launch")
    if receipt["started_sha256"] != digest(start_path):
        raise ValueError("nominal start does not belong to the current launch")


def qualified_role(parent):
    cold_a, cold_b = (CHECKS / f"cold-{suffix}.json" for suffix in "ab")
    assert cold_a.read_bytes() == cold_b.read_bytes()
    receipt = read(cold_a)
    assert receipt["available"] and receipt["scope"] == "NOMINAL_PROBE_ONLY"
    assert receipt["http_requests"] == 4 and receipt["physics_steps"] == receipt["commands"] == 0
    assert receipt["bundle_hash"] == source.BUNDLE
    assert receipt["backend_sha256"] == source.PLAN["backend"]["new"]
    nominal_identity(receipt, source.NOMINAL)
    try:
        nominal_identity(receipt, source.PREVIOUS_NOMINAL)
    except ValueError as error:
        assert str(error) == "nominal report does not belong to the current launch"
    else:
        raise AssertionError("historic nominal report reused as current launch")
    authority = vector.verify_inputs(parent.previous) | {"derived_bundle_hash": source.BUNDLE}
    with patch.object(parent.previous, "NOMINAL", source.NOMINAL):
        role, _ = vector.old.checked_roles(parent.previous, TREE, authority)
    assert role["inventory"] == source.pinned_sources()[1]
    return role | {
        "bundle_hash": source.BUNDLE,
        "nominal_cold_sha256": digest(cold_a),
        "nominal_launch_id": receipt["launch_id"],
        "legacy_launch_refused": True,
    }, authority


def refreshed_catalog(parent):
    previous = parent.previous
    settings, pools, references, groups, seeds, historical = vector.catalog(parent)
    prior_ledger = read(source.PREVIOUS / "reference-ledger.json")
    assert historical == prior_ledger
    known = {(group, tuple(sorted(fields.items()))) for _, group, fields in references}

    def include(label, group, fields):
        key = group, tuple(sorted(fields.items()))
        groups.add(group)
        if key not in known:
            references.append((label, group, fields))
            known.add(key)

    registrations = {}
    paths = sorted(CACHE.glob("*/registration.json")) + sorted(
        CACHE.glob("*/native/registration.json")
    )
    for path in paths:
        if path.parent == NATIVE:
            continue
        registration = read(path)
        if not isinstance(registration.get("scene"), dict):
            continue
        scene = previous.SceneSpec.model_validate(registration["scene"])
        seeds.add(scene.seed)
        fields = previous.placements.scene_fields(scene)
        name = str(path.relative_to(CACHE))
        include(name, scene.group_id, fields)
        registrations[name] = digest(path)

    assert 984572 in seeds
    prior_observed = read(source.PREVIOUS / "native-timing.json")["setup"]["observed_geometry"]
    include(
        "prior_vector_984572_observed",
        read(source.PREVIOUS / "registration.json")["scene"]["group_id"],
        prior_observed,
    )
    expired = CACHE / "g4-sol62-expired-refusal-01/paid/raw/physics.json"
    first = read(expired)[0]
    assert first["physics_step"] == 0
    include(
        "real_sol_expired_development",
        first["episode_id"],
        previous.placements.fields(
            first["object_position_m"],
            first["region_center_xy_m"],
            first["region_half_extent_xy_m"],
        ),
    )
    passive = CACHE / "g3-marked-family-passive-collection-01"
    passive_registered = read(passive / "registration.json")
    seeds.add(passive_registered["scenario"]["seed"])
    passive_raw = passive / "session/physics.jsonl"
    with passive_raw.open() as stream:
        first = json.loads(stream.readline())
    assert first["physics_step"] == 0
    include(
        "g3_marked_development",
        first["episode_id"],
        previous.placements.fields(
            first["object_geom_position_m"],
            first["region_center_m"],
            first["region_half_extent_m"],
            first["object_half_extent_m"],
        ),
    )
    with patch.object(vector, "NOMINAL", source.NOMINAL):
        reset_fields, reset_receipt = vector.nominal_geometry(previous)
    include("frame_freeze_nominal_zero_step", "S01_NORMAL_STATIC", reset_fields)
    catalog = historical | {
        "current_references": len(references),
        "registrations": registrations,
        "expired_initial_source_sha256": digest(expired),
        "g3_initial_source_sha256": digest(passive_raw),
        "fresh_nominal_reset": reset_receipt,
    }
    return settings, pools, references, groups, seeds, catalog


def zero_step(previous, scene, expected_geometry, expected_xml):
    config = SimulatorConfig(
        seed=scene.seed,
        render_rgb=True,
        render_depth=True,
        camera_width=320,
        camera_height=240,
        domain_randomization=False,
    )
    xml, scenario = previous.pilot_worker.compile_pilot_scene(scene, config)
    engine = source.backend.MuJoCoPhysicsBackend()
    try:
        engine.initialize(config, model_xml=xml)
        engine._sensor_noise_std_m = 0.0
        engine.reset(scenario)
        actual = engine.current_physics_observation()
        assert actual.physics_step == 0 and actual.sim_time_s == 0.0 and not engine.command_records
        assert engine.model_parameter_evidence["spec_xml_sha256"] == expected_xml
        observed = previous.placements.fields(
            actual.object_geom_position_m,
            actual.region_center_m,
            actual.region_half_extent_m,
            actual.object_half_extent_m,
        )
        assert observed == expected_geometry
        state = source.backend.MuJoCoRGBDCamera._physics_state_hash(engine._data)
        return {"physics_step": actual.physics_step, "state_sha256": state, "geometry": observed}
    finally:
        engine.shutdown()


def register(parent):
    previous = parent.previous
    settings, pools, refs, groups, seeds, catalog = refreshed_catalog(parent)
    config = previous.placements.pool_config(settings, groups)
    limit = 2 * read(previous.placements.POLICY)["radius_per_side_m"]
    rejected = []
    for seed in range(984573, 994573):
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
        raise ValueError("no independent geometry within the planned seed range")
    registration = read(source.PREVIOUS / "registration.json") | {
        "scope": "NO_MODEL_NATIVE_WAIT_FRAME_FREEZE",
        "capture_backend_sha256": source.PLAN["backend"]["new"],
        "scene": scene.model_dump(mode="json"),
        "scene_hash": scene.scene_hash,
        "scene_xml_sha256": xml,
        "geometry": geometry,
        "nearest_reference": nearest,
        "references_compared": len(refs),
        "rejected_candidates": rejected,
        "pool_digest": previous.content_digest(pools),
        "zero_step": zero_step(previous, scene, geometry, xml),
    }
    return registration, (settings, pools, refs, groups), catalog


def cold_read(stage):
    assert (CHECKS / "native.exit").read_text().strip() == "0"
    role, registration = (read(NATIVE / f"{name}.json") for name in ("role", "registration"))
    sources = role["inventory"]
    assert sources == source.pinned_sources()[1] == read(NATIVE / "actual-worker-sources.json")
    assert read(NATIVE / "native-started.json")["registration_sha256"] == digest(
        NATIVE / "registration.json"
    )
    worker = read(NATIVE / "worker-source.json")
    assert worker["research_acceptance"] == "NOT_ACCEPTED" and worker["status"] == "FAILED"
    with patch.object(previous_reader, "PRIVATE", NATIVE):
        ledger = previous_reader.worker_record(worker, registration, sources)
    timing = read(NATIVE / "native-timing.json")
    assert timing["cloud_requests"] == timing["commands"] == timing["formal_credited"] == 0
    assert read(NATIVE / "case/commands.json") == read(NATIVE / "case/fault-events.json") == []
    assert not read(NATIVE / "physical.json")["safety_events"]
    assert "llvmpipe" in read(NATIVE / "egl.json")["renderer"].lower()
    with patch.object(previous_reader.prior, "TRIAL", NATIVE):
        measured = previous_reader.prior.rebuild_wait(timing, NATIVE / "case/raw_episode_v3")
    paths = (
        "native-started.json",
        "native-timing.json",
        "actual-worker-sources.json",
        "reference-ledger.json",
        "case/raw_episode_v3/allocation-ledger.json",
        "case/raw_episode_v3/raw-artifacts.json",
    )
    write(
        CHECKS / f"{stage}.json",
        {
            "scene_seed": registration["scene"]["seed"],
            "bundle_hash": source.BUNDLE,
            "references_compared": registration["references_compared"],
            "nearest_reference": registration["nearest_reference"],
            "controller": ledger,
            "worker_sources_checked": len(sources),
            "native": measured,
            "native_real_time_pass": measured["owner_wall_ns"] <= 1e9 * 8 / 240,
            "budget_s": 8 / 240,
            "backend_sha256": sources[source.BACKEND],
            "formal_b0_added": 0,
            "candidate_path_directly_counted": False,
            "cloud_requests": 0,
            "commands": 0,
            "new_nominal_sha256": role["nominal_cold_sha256"],
            "raw_evidence_sha256": {path: digest(NATIVE / path) for path in paths},
        },
    )


def main(stage):
    os.umask(0o077)
    assert source.verify_inputs() == read(CHECKS / "tree.json")
    successor.verify_recovery_pins()
    sys.addaudithook(successor.reject_network)
    if stage.startswith("native-cold-"):
        cold_read(stage)
        return
    parent = vector.old.bind_imports(TREE)
    role, authority = qualified_role(parent)
    with ExitStack() as locks:
        for path in vector.LOCKS:
            lock = locks.enter_context(path.open("rb"))
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert "llvmpipe" in vector.old.software_renderer()["renderer"].lower()
        registration, inputs, ledger = register(parent)
        if stage == "register":
            NATIVE.mkdir(mode=0o700)
            write(NATIVE / "registration.json", registration)
            write(NATIVE / "reference-ledger.json", ledger)
            write(NATIVE / "role.json", role)
            print(json.dumps({"seed": registration["scene"]["seed"], "references": len(inputs[2])}))
            return
        assert (
            read(NATIVE / "registration.json") == registration
            and read(NATIVE / "reference-ledger.json") == ledger
        )
        assert not (NATIVE / "native-started.json").exists()
        write(
            NATIVE / "launch-intent.json",
            {
                "registration_sha256": digest(NATIVE / "registration.json"),
                "role_sha256": digest(NATIVE / "role.json"),
                "plan_sha256": digest(source.HERE / "plan.json"),
            },
        )
        with patch.multiple(vector, CANDIDATE=TREE, NOMINAL=source.NOMINAL, PRIVATE=NATIVE):
            vector.run(parent, role, authority, registration, inputs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("register", "native", "native-cold-a", "native-cold-b"))
    main(parser.parse_args().stage)
