"""Reduce two real software lease traces and compare the separate frozen native timing."""

import hashlib
import json
import statistics
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
WORK = CACHE / "b0-owner-source-audit-01"
NEW = CACHE / "b0-capture-float-native-01/native"
OLD = CACHE / "b0-bootstrap-exact-row-native-01"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def clock_median(samples):
    return {
        clock: statistics.median(row[f"{clock}_ns"] / 1e6 for row in samples)
        for clock in ("wall", "cpu")
    }


def native(trial):
    original = read(trial / "native-timing.json")
    measurement = original["measurement"]
    spans = measurement["spans"]
    indexed = {span["index"]: span for span in spans}
    monitors = [span for span in spans if span["label"] == "_VisualEpisode.monitor_physics_state"]
    monitor_ids = {
        span["index"]: step for step, span in zip(original["observer_steps"], monitors, strict=True)
    }
    source = [
        span for span in spans if span["label"] == "VisualWorkerRuntime._validate_role_sources"
    ]
    placement = []
    for span in source:
        path = []
        parent = span["parent"]
        physical = None
        while parent is not None:
            enclosing = indexed[parent]
            path.append(enclosing["label"])
            if parent in monitor_ids:
                physical = monitor_ids[parent]
            parent = enclosing["parent"]
        placement.append(
            {
                "physical_step": physical,
                "parents": path,
                "wall_ns": span["self_wall_ns"],
                "cpu_ns": span["self_cpu_ns"],
            }
        )
    role = sum(span["self_wall_ns"] for span in source)
    assert role == measurement["owner_self_wall_ns_by_group"]["source_files"]
    assert (
        len(source) == 18
        and len([row for row in placement if row["physical_step"] is not None]) == 8
    )
    return {
        "seed": read(trial / "registration.json")["scene"]["seed"],
        "budget_wall_ns": round(8 / 240 * 1e9),
        "whole_wall_ns": measurement["owner_wall_ns"],
        "role_wall_ns": role,
        "role_checks": len(source),
        "roles": placement,
        "role_file_reads_code_path_prediction": 53 * len(source),
        "non_role_wall_ns": measurement["owner_wall_ns"] - role,
        "timing_sha256": digest(trial / "native-timing.json"),
    }


def summarize(receipt, inventory):
    assert receipt["source_files"] == len(inventory) == 53
    assert receipt["released_real_lease"] and receipt["terminal_real_attempt"]
    assert receipt["cloud_requests"] == receipt["native_steps"] == 0
    tree = Path(receipt["trial_root"])
    byte_count = {name: (tree / name).stat().st_size for name in inventory}
    assert all(digest(tree / name) == sha for name, sha in inventory.items())
    metrics = {}
    for name, endpoint in receipt["endpoints"].items():
        checks = endpoint["role_calls"]
        results = endpoint["measurements"]
        assert all(len(times) == 12 for times in results.values())
        for trace in results["heavy"]:
            assert trace["real_file_bytes"] == {path: n * checks for path, n in byte_count.items()}
            assert (
                trace["real_file_hashes"] == trace["real_reads"] == dict.fromkeys(inventory, checks)
            )
        for trace in results["light"] + results["heavy"]:
            assert sum(trace["exclusive_wall_ns"].values()) == trace["wall_ns"]
            assert sum(trace["exclusive_cpu_ns"].values()) == trace["cpu_ns"]
        positive = endpoint["positive"]
        expected = dict(positive["counts"])
        assert expected.pop("positive_delay") == checks
        assert all(trace["counts"] == expected for trace in results["light"])
        times = {grade: clock_median(samples) for grade, samples in results.items()}
        heavy = results["heavy"]
        assert all(row["counts"] == heavy[0]["counts"] for row in heavy)
        top = {
            group: statistics.median(row["exclusive_wall_ns"][group] / 1e6 for row in heavy)
            for group in heavy[0]["exclusive_wall_ns"]
        }
        metrics[name] = {
            "median_wall_cpu_ms": times,
            "light_wall_overhead_ms": times["light"]["wall"] - times["direct"]["wall"],
            "other_role_work_before_inventory_ms": statistics.median(
                (trace["inclusive_role_wall_ns"] - trace["inclusive_inventory_wall_ns"]) / 1e6
                for trace in results["light"]
            ),
            "heavy_exclusive_wall_medians_ms": top,
            "heavy_calls": heavy[0]["counts"],
            "file_reads_and_hashes_each": checks * len(inventory),
            "source_bytes_read_each": sum(byte_count.values()) * checks,
            "positive_delay_ms": positive["exclusive_wall_ns"]["positive_delay"] / 1e6,
        }
    return metrics


def main():
    manifest = read(HERE / "plan.json")["input_sha256"]
    assert all(digest(ROOT / name) == sha for name, sha in manifest.items())
    inventory = read(NEW / "actual-worker-sources.json")
    results = {}
    for order in ("AB", "BA"):
        path = WORK / order / "result.json"
        assert (WORK / f"{order}.exit").read_text() == "0\n"
        receipt = read(path)
        estimates = summarize(receipt, inventory)
        results[order] = {
            "digest": digest(path),
            "owner_cpu": receipt["cpu"],
            "endpoints": estimates,
        }
    estimates = [
        data["endpoints"]["active"]["other_role_work_before_inventory_ms"]
        for data in results.values()
    ]
    native_comparison = [native(trial) for trial in (OLD, NEW)]
    assert native_comparison[-1]["non_role_wall_ns"] > native_comparison[-1]["budget_wall_ns"]
    print(
        json.dumps(
            {
                "software_leases": results,
                "native_comparison": native_comparison,
                "internal_conversion_candidate_admitted": min(estimates) >= 4.167,
                "first_party_files": dict(Counter(Path(path).parts[0] for path in inventory)),
                "physical_steps_added": 0,
                "cloud_requests": 0,
                "formal_b0_added": 0,
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
