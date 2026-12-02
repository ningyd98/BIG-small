"""Independently recompute the sealed B0 software comparison and its pass rule."""

import hashlib
import json
import math
import statistics
import sys
from pathlib import Path

ROOT = next(path for path in Path(__file__).resolve().parents if (path / ".git").exists())
PRIVATE = ROOT / "cache/research/proposal-all-tests-sol62-20261130/b0-recording-critical-path-01"
MINIMUM_NS = 4_167_000


def read(name):
    return json.loads((PRIVATE / f"{name}.json").read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def statistics_of(record):
    assert len(record["samples_wall_cpu_ns"]) == 21
    wall, cpu = zip(*record["samples_wall_cpu_ns"], strict=True)
    expected = {
        "median_wall_ns": statistics.median(wall),
        "median_cpu_ns": statistics.median(cpu),
        "p90_wall_ns": sorted(wall)[math.ceil(len(wall) * 0.9) - 1],
    }
    assert all(record[name] == value for name, value in expected.items())
    return expected


def main(output):
    a, b, clean = map(read, ("gate-a-argfix", "gate-b-argfix", "no-numpy"))
    assert a["gates"] == b["gates"]
    expected = a["numeric_controls"]
    assert expected == b["numeric_controls"] == {key: clean[key] for key in expected}
    assert expected["ieee_cases"] == 65551
    summary = {}
    all_speeds = []
    for order in ("AB", "BA"):
        baseline, candidate = read(f"bench-{order}-A"), read(f"bench-{order}-B")
        assert baseline["cpu"] == candidate["cpu"] == [4]
        summary[order] = {
            "numpy_import_ns": {
                "A": baseline["numpy_cold_import_ns"], "B": candidate["numpy_cold_import_ns"],
            },
            "frames": {},
        }
        for name, original in baseline["gates"].items():
            fresh = candidate["gates"][name]
            for key, value in a["gates"][name].items():
                assert original[key] == fresh[key] == value
            capture_a, capture_b = (
                statistics_of(arm["capture_end"]) for arm in (original, fresh)
            )
            savings = capture_a["median_wall_ns"] - capture_b["median_wall_ns"]
            passed = (
                savings >= MINIMUM_NS
                and capture_b["median_cpu_ns"] < capture_a["median_cpu_ns"]
                and capture_b["p90_wall_ns"] <= capture_a["p90_wall_ns"]
            )
            all_speeds.append(passed)
            summary[order]["frames"][name] = {
                "capture_end_a": capture_a,
                "capture_end_b": capture_b,
                "capture_end_wall_saved_ns": savings,
                "capture_end_software_gate": passed,
                "strict_validator_a": statistics_of(original["strict_validator"]),
                "strict_validator_b": statistics_of(fresh["strict_validator"]),
            }
    assert len(all_speeds) == 6
    result = {
        "orders": summary,
        "numeric_controls": expected,
        "gates_bytes_matched": True,
        "software_gate_pass": all(all_speeds),
        "software_gate_checks_passed": sum(all_speeds),
        "minimum_wall_savings_ns": MINIMUM_NS,
        "same_baseline_a_source_sha256": a["source_sha256"],
        "isolated_candidate_b_source_sha256": b["source_sha256"],
        "historical_durable_ack_misses": 48,
        "native_b0_new_runs": 0,
        "formal_b0_new_assignments": 0,
        "input_results_sha256": {
            name: sha(PRIVATE / f"{name}.json")
            for name in (
                "gate-a-argfix", "gate-b-argfix", "no-numpy",
                "bench-AB-A", "bench-AB-B", "bench-BA-A", "bench-BA-B",
            )
        },
    }
    with Path(output).open("x") as stream:
        json.dump(result, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    assert sys.flags.isolated and sys.dont_write_bytecode
    main(sys.argv[1])
