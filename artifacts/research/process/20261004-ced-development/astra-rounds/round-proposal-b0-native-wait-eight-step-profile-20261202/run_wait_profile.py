"""Run one registered eight-step WAIT through the existing pilot worker."""

import argparse
import inspect
import os
import shutil
import sqlite3
import statistics
import sys
import time
from collections import Counter
from contextlib import closing
from dataclasses import asdict
from pathlib import Path
from unittest.mock import patch

from wait_timing import WaitTiming

from cloud_edge_robot_arm.repositories.event_autonomy.sqlite import SQLiteEventAutonomyRepository
from cloud_edge_robot_arm.repositories.event_autonomy.visual_bootstrap import VisualBootstrapRecord
from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend
from cloud_edge_robot_arm.vision.worker_runtime import VisualWorkerRuntime

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "round-proposal-b0-postfix-native-throughput-admission-20261202"
COLD_ROUND = HERE.parent / "round-proposal-b0-native-wait-component-attribution-20261202"
sys.path[:0] = [str(PREVIOUS), str(COLD_ROUND)]
import measure_original_wait as cold  # noqa: E402
import run_native_throughput as previous  # noqa: E402

ROOT = previous.CACHE / "b0-native-wait-eight-step-profile-01"
CONTROLS = previous.CACHE / "b0-native-wait-eight-step-software-01"
PRIOR_ROOT = previous.ROOT
STEPS = 8


def check_pins():
    plan = previous.read(HERE / "plan.json")
    for name, receipt in plan["inputs_sha256"].items():
        assert previous.digest(Path(name)) == receipt, name
    prior_plan = previous.check_pins()
    return plan, prior_plan


def source_inputs():
    settings, pools, references, existing = previous_registered_sources()
    registration = previous.read(PRIOR_ROOT / "registration.json")
    original = previous.read(PRIOR_ROOT / "native-timing.json")
    group_id = registration["scene"]["group_id"]
    assert registration["scene"]["seed"] == 984566 and group_id not in existing
    assert original["setup"]["physics_step"] == 120 and original["setup"]["commands"] == 0
    references.append(("prior_consumed_wait", group_id, original["setup"]["observed_geometry"]))
    existing.add(group_id)
    assert len(references) == 4826
    return settings, pools, references, existing


previous_registered_sources = previous.registered_sources


def candidate_registration(prior_plan):
    settings, pools, references, existing = source_inputs()
    config = previous.placements.pool_config(settings, existing)
    limit = 2 * previous.read(previous.placements.POLICY)["radius_per_side_m"]
    rejected = []
    for seed in range(984567, 994567):
        scene = previous.sample_scene(config, seed)
        if scene.group_id in existing:
            rejected.append({"seed": seed, "reason": "EXISTING_GROUP"})
            continue
        xml, coordinates = previous.placements.compiled_geometry(scene)
        nearest = min(
            (previous.placements.separation(coordinates, ref) for ref in references),
            key=lambda row: row["axis_gap_m"],
        )
        if nearest["axis_gap_m"] > limit:
            break
        rejected.append({"seed": seed, "nearest": nearest})
    else:
        raise RuntimeError("no source-separated fixture in the preregistered sequence")
    return {
        "scope": "NO_MODEL_NATIVE_WAIT_COMPONENT_PROFILE",
        "scene": scene.model_dump(mode="json"),
        "scene_hash": scene.scene_hash,
        "scene_xml_sha256": xml,
        "geometry": coordinates,
        "nearest_reference": nearest,
        "rejected_candidates": rejected,
        "references_compared": len(references),
        "geometry_radius_limit_m": limit,
        "pool_digest": previous.content_digest(pools),
        "bundle_hash": prior_plan["derived_bundle_hash"],
        "batch_steps": STEPS,
        "measurement_max_wait_steps": STEPS,
        "maximum_batch_wall_s": STEPS / 240,
        "worker_timeout_s": 120,
        "outer_timeout_s": 60,
        "cloud_requests_allowed": 0,
        "formal_credited": 0,
    }


def stored_shape(_class, raw):
    return {"json_characters": len(raw)} if isinstance(raw, str) else None


def input_revision(_class, payload):
    revision = payload.get("revision") if isinstance(payload, dict) else None
    return {"revision": revision} if type(revision) is int else None


def sqlite_targets():
    return (
        (SQLiteEventAutonomyRepository, "_visual_bootstrap_locked", "bootstrap_sqlite"),
        (VisualBootstrapRecord, "from_json", "bootstrap_sqlite", {"detail": stored_shape}),
        (VisualBootstrapRecord, "from_payload", "bootstrap_sqlite", {"detail": input_revision}),
    )


def measured_targets(timing):
    backend = MuJoCoPhysicsBackend
    episode = previous._VisualEpisode

    def batch_entry(_backend, *_args, **_kwargs):
        timing.mark("step_batch_entry")

    def step_end(instance):
        timing.mark("physics_step_completed", instance.total_physics_steps)

    return sqlite_targets() + (
        (VisualWorkerRuntime, "_read_lease", "lease_owner"),
        (VisualWorkerRuntime, "assert_owned_plan_wait", "lease_owner"),
        (VisualWorkerRuntime, "_validate_role_sources", "source_files"),
        (episode, "check_active", "other_guard"),
        (episode, "monitor_physics_state", "recorder_observer"),
        (backend, "step", "physics_control", {"before": batch_entry}),
        (backend, "_capture_completed_physics_step", "physics_control", {"after": step_end}),
        (backend, "_build_physics_observation", "physics_control"),
        (backend, "_emit_operation_source", "recorder_observer"),
        (backend, "_operation_result", "recorder_observer"),
        (backend, "_operation_camera_state", "recorder_observer"),
        (backend, "capture_sensor_frame_with_instances", "rgbd"),
        (backend, "_update_sensor_frame", "rgbd"),
    )


def read_result(repository, identity):
    try:
        value = repository.get_visual_bootstrap(identity)
    except ValueError as error:
        return {"exception": type(error).__name__, "message": str(error)}
    assert value is not None
    return {"hash": value.digest(), "revision": value.revision}


def check_repository(path):
    with cold.readonly_repository(path) as (repository, connection):
        (row,) = connection.execute("SELECT bootstrap_id FROM visual_bootstraps").fetchall()
        identity = row[0]
        baseline = read_result(repository, identity)
        originals = {(owner, name): vars(owner)[name] for owner, name, *_ in sqlite_targets()}
        timer = WaitTiming()
        with timer.install(sqlite_targets()), timer.enabled(), timer.span("batch", "unclassified"):
            instrumented = read_result(repository, identity)
        assert instrumented == baseline
        assert all(vars(owner)[name] is value for (owner, name), value in originals.items())
        counts = Counter(span.label for span in timer.spans)
        assert counts["VisualBootstrapRecord.from_json"] == 1
        assert counts["VisualBootstrapRecord.from_payload"] >= 1
        return dict(baseline, original_reader_calls=dict(counts))


def observer_overhead():
    # Measure the original function and the same function under one otherwise empty span.
    timer = WaitTiming()

    def empty():
        return None

    intercepted = timer.wrap(empty, "empty", "timer")
    baseline = []
    instrumented = []

    def probe(operation):
        start = time.monotonic_ns()
        operation()
        return time.monotonic_ns() - start

    with timer.enabled(), timer.span("batch", "unclassified"):
        for _ in range(1024):
            baseline.append(probe(empty))
            instrumented.append(probe(intercepted))
    return {
        "unwrapped_median_ns": statistics.median(baseline),
        "wrapped_median_ns": statistics.median(instrumented),
        "wrapped_p95_ns": sorted(instrumented)[int(0.95 * len(instrumented))],
        "samples": len(instrumented),
    }


def verify_descriptors():
    targets = measured_targets(WaitTiming())
    saved = {(owner, name): inspect.getattr_static(owner, name) for owner, name, *_ in targets}
    with WaitTiming().install(targets):
        assert all(
            inspect.getattr_static(owner, name) is not raw for (owner, name), raw in saved.items()
        )
    assert all(inspect.getattr_static(owner, name) is raw for (owner, name), raw in saved.items())
    return len(saved)


def controls():
    plan, _ = check_pins()
    assert (CONTROLS / "pytest.exit").read_text().strip() == "0"
    sys.addaudithook(previous.forbid_network)
    descriptors = verify_descriptors()
    source = PRIOR_ROOT / previous.read(PRIOR_ROOT / "worker-source.json")["database_directory"]
    native_original = source / "events.sqlite"
    native_copy = CONTROLS / "native-copy"
    receipts = cold.copy_original(source, native_copy)
    large = native_copy / "events.sqlite"
    small, cleanup = cold.software_bootstrap(CONTROLS / "software-bootstrap")
    bad = CONTROLS / "tampered-index.sqlite"
    shutil.copy2(large, bad)
    with closing(sqlite3.connect(bad)) as connection, connection:
        connection.execute("UPDATE visual_bootstraps SET definition_hash=?", ("0" * 64,))
    results = {
        key: check_repository(path)
        for key, path in (("large", large), ("small", small), ("tampered", bad))
    }
    assert all(results[k]["revision"] == 3 for k in ("large", "small"))
    assert results["tampered"]["message"] == "bootstrap indexed source differs"
    assert previous.digest(native_original) == previous.digest(large) == receipts["events.sqlite"]
    previous.write(
        CONTROLS / "controls.json",
        {
            "verified_plan_sources": len(plan["inputs_sha256"]),
            "exact_descriptors_restored": descriptors,
            "real_sqlite": results,
            "software_fixture_lifecycle": cleanup,
            "native_source_sha256": receipts,
            "overhead": observer_overhead(),
            "observer_sha256": previous.digest(HERE / "wait_timing.py"),
            "launcher_sha256": previous.digest(Path(__file__)),
            "pytest_junit_sha256": previous.digest(CONTROLS / "pytest.xml"),
            "native_steps": 0,
            "cloud_requests": 0,
        },
    )


def diagnose_episode(planner, robot, capture, policy, registration, references):
    backend = robot._backend
    runtime = policy.worker_runtime
    assert runtime is not None and not runtime._local_mode
    assert runtime.source.task_timeout_s == 120 and len(runtime.source.source_hashes) == 53
    reset = previous.episode_boundary(backend, registration, references)
    limits = previous.CompletionCriteria("object", "target_region")
    samples = [previous.sample_physical_observation(backend.current_physics_observation(), limits)]
    run = previous._VisualEpisode(planner, robot, capture, policy)
    assert run.supervision is not None and run.wait_clock is not None
    timer = WaitTiming()
    observer_steps = []

    def collect(snapshot):
        with timer.span("sample_physical_observation", "recorder_observer"):
            samples.append(previous.sample_physical_observation(snapshot, limits))
        run.monitor_physics_state()
        observer_steps.append(snapshot.physics_step)

    with run.supervision, backend.observe_physics_steps(collect):
        observation = run.recapture()
        assert observation.episode_id == backend._episode_id and not observer_steps
        run._worker_plan_wait_claim = runtime.reserve_plan(robot.get_state())
        timer_started = time.monotonic_ns()
        try:
            with timer.install(measured_targets(timer)), timer.enabled():
                with timer.span("original _advance_wait_steps", "unclassified"):
                    run._advance_wait_steps(STEPS)
        finally:
            measured = timer.report()
            run._worker_plan_wait_claim = None
            finished = time.monotonic_ns()
            assert not backend.command_records and not backend.fault_records and run.actions == 0
            assert backend.total_physics_steps <= 120 + STEPS
            previous.write(
                ROOT / "native-timing.json",
                {
                    "scope": "NO_MODEL_NATIVE_WAIT_COMPONENT_PROFILE",
                    "setup": reset,
                    "observer_steps": observer_steps,
                    "physical_step_at_return": backend.total_physics_steps,
                    "claim_window_wall_ns_with_installation": finished - timer_started,
                    "measurement": measured,
                    "cloud_requests": 0,
                    "commands": 0,
                    "real_frame_captured_at": observation.captured_at.isoformat(),
                    "formal_credited": 0,
                },
            )
    assert observer_steps == list(range(121, 129)) and backend.total_physics_steps == 128
    assert [part["physics_step"] for part in measured["intervals"]] == [None, *observer_steps, None]
    physical = previous.evaluate_episode(
        backend, limits, evidence=samples, evaluation_start_step=120
    )
    previous.write(ROOT / "physical.json", asdict(physical))
    return previous.combine_outcome(
        physical,
        online_complete=False,
        records=tuple(run.records),
        terminal_reason="DIAGNOSTIC_WAIT_COMPONENT_PROFILE_COMPLETE_NO_MODEL",
        model_calls=0,
        executed_actions=0,
        observation_count=run.count,
        episode_id=backend._episode_id,
    )


def main(stage):
    if stage == "controls":
        controls()
        return
    _, prior = check_pins()
    software = previous.read(CONTROLS / "controls.json")
    assert software["observer_sha256"] == previous.digest(HERE / "wait_timing.py")
    assert software["launcher_sha256"] == previous.digest(Path(__file__))
    fresh = candidate_registration(prior)
    if stage == "register":
        os.umask(0o077)
        ROOT.mkdir(mode=0o700)
        previous.write(ROOT / "registration.json", fresh)
        seed, compared = fresh["scene"]["seed"], fresh["references_compared"]
        print(f"seed {seed} with {compared} geometry comparisons")
        return
    assert previous.read(ROOT / "registration.json") == fresh
    with (
        patch.object(previous, "ROOT", ROOT),
        patch.object(previous, "registered_sources", source_inputs),
        patch.object(previous, "diagnose_episode", diagnose_episode),
    ):
        previous.run()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("controls", "register", "run"))
    main(parser.parse_args().stage)
