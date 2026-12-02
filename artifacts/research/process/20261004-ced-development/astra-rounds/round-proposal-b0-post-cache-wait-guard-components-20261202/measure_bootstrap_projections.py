"""Measure legacy detached bootstrap projections without a live lease or model."""

import argparse
import json
import os
import statistics
import sys
import time
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from cloud_edge_robot_arm.repositories.event_autonomy import visual_bootstrap

HERE = Path(__file__).resolve().parent
OLDER = HERE.parent / "round-proposal-b0-native-wait-component-attribution-20261202"
sys.path.insert(0, str(OLDER))
import measure_original_wait as cold  # noqa: E402

CACHE = Path("cache/research/proposal-all-tests-sol62-20261130")
NATIVE = CACHE / "b0-bootstrap-exact-row-native-01"
EXPECTED = {
    "VisualWorkerRuntime._validate_role_sources": 18,
    "_VisualEpisode.check_active": 10,
    "VisualWorkerRuntime._read_lease": 18,
    "VisualWorkerRuntime.assert_owned_plan_wait": 2,
    "MuJoCoPhysicsBackend._emit_operation_source": 34,
    "MuJoCoPhysicsBackend._update_sensor_frame": 1,
    "SQLiteEventAutonomyRepository._visual_bootstrap_locked": 74,
}


def check_pins():
    pins = cold.read(HERE / "plan.json")["inputs_sha256"]
    for name, digest in pins.items():
        assert cold.sha(Path(name)) == digest, name
    return len(pins)


def original_spans():
    observed = cold.read(NATIVE / "native-timing.json")["measurement"]
    counted, durations = Counter(), Counter()
    owner_spans = (row for row in observed["spans"] if row["thread"] == observed["owner_thread"])
    for row in owner_spans:
        if row["label"] in EXPECTED:
            counted[row["label"]] += 1
            durations[row["label"]] += row["self_wall_ns"]
    assert counted == EXPECTED
    assert sum(observed["owner_self_wall_ns_by_group"].values()) == observed["owner_wall_ns"]
    assert all(
        max(part["wall_self_ns_by_group"], key=part["wall_self_ns_by_group"].get) == "other_guard"
        for part in observed["intervals"][1:-1]
    )
    return {
        "calls": dict(counted),
        "exclusive_wall_ns": dict(durations),
        "batch_wall_ns": observed["owner_wall_ns"],
        "original_sha256": cold.sha(NATIVE / "native-timing.json"),
    }


def timed(operation):
    wall, cpu = time.monotonic_ns(), time.thread_time_ns()
    result = operation()
    return result, {"wall_ns": time.monotonic_ns() - wall, "cpu_ns": time.thread_time_ns() - cpu}


def measure_projections(path, order):
    with cold.readonly_repository(path) as (repository, connection):
        (row,) = connection.execute(
            "SELECT bootstrap_id, payload_json FROM visual_bootstraps"
        ).fetchall()
        record = repository.get_visual_bootstrap(row["bootstrap_id"])
        assert type(record) is visual_bootstrap.VisualBootstrapRecord
        assert record.revision == 3 and record.pending_claim_id is not None
        operations = {
            "definition": lambda: record.definition,
            "definition_digest": lambda: record.definition.digest(),
            "episode_id": lambda: record.definition.episode_id,
            "revision": lambda: record.revision,
            "terminal_reason": lambda: record.terminal_reason,
            "verification_state": lambda: record.verification_state,
            "pending_claim_id": lambda: record.pending_claim_id,
            "full_payload": record.to_payload,
        }
        emitted = {name: {} for name in operations}
        for name, operation in operations.items():
            reference = operation()
            for instrumented in order:
                measurements, load_counts = [], []
                if instrumented:
                    original = visual_bootstrap._load
                    count = [0]

                    def observe(*args, current=count, loader=original, **kwargs):
                        current[0] += 1
                        return loader(*args, **kwargs)

                    with patch.object(visual_bootstrap, "_load", observe):
                        for _ in range(12):
                            prior = count[0]
                            result, metrics = timed(operation)
                            assert result == reference
                            measurements.append(metrics)
                            load_counts.append(count[0] - prior)
                else:
                    for _ in range(12):
                        result, metrics = timed(operation)
                        assert result == reference
                        measurements.append(metrics)
                emitted[name]["instrumented" if instrumented else "unwrapped"] = {
                    "samples": measurements,
                    "wall_median_ns": statistics.median(row["wall_ns"] for row in measurements),
                    "cpu_median_ns": statistics.median(row["cpu_ns"] for row in measurements),
                    "strict_json_load_counts": load_counts,
                }
        assert record.to_json() == row["payload_json"]
        return {
            "payload_chars": len(row["payload_json"]),
            "record_digest": record.digest(),
            "measurements": emitted,
        }


def run(output, reverse):
    sys.addaudithook(cold.no_network)
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    pins = check_pins()
    output.mkdir(mode=0o700)
    native = NATIVE / cold.read(NATIVE / "worker-source.json")["database_directory"]
    hashes = cold.copy_original(native, output / "native-copy")
    small, lifecycle = cold.software_bootstrap(output / "software-bootstrap")
    fixtures = [("native", output / "native-copy/events.sqlite"), ("software", small)]
    order = (True, False) if reverse else (False, True)
    measured = {
        name: measure_projections(db, order) for name, db in fixtures[:: (-1 if reverse else 1)]
    }
    assert cold.sha(native / "events.sqlite") == hashes["events.sqlite"]
    data = {
        "scope": "DETACHED_RECORD_SOFTWARE_PROJECTION_COST",
        "pinned_inputs": pins,
        "native_completed_profile_spans": original_spans(),
        "native_original_sha256": hashes,
        "order": order,
        "fixtures": measured,
        "software_fixture_lifecycle": lifecycle,
        "live_worker_cost_measured": False,
        "new_native_steps": 0,
        "cloud_requests": 0,
    }
    with (output / "result.json").open("x") as file:
        json.dump(data, file, indent=2, sort_keys=True)
        file.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reverse", action="store_true")
    args = parser.parse_args()
    run(args.output, args.reverse)
