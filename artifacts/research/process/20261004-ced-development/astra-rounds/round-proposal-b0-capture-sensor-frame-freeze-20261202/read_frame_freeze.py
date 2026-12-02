"""Verify the frozen-media A/B decision without touching the actual backend."""

import hashlib
import json
import math
import statistics
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
DATA = CACHE / "b0-capture-sensor-frame-freeze-01"
RAW = CACHE / "b0-vector-depth-worker-admission-01/case/raw_episode_v3/frames/acquisition-5"
ENDPOINTS = ("full", "frozen_event", "callback")


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_run(label):
    source = DATA / label / "result.json"
    result = read(source)
    assert result["label"] == label and label.endswith(result["variant"])
    assert result["cloud_requests"] == result["native_steps"] == result["formal_credited"] == 0
    assert (DATA / f"{label}.exit").read_text().strip() == "0"
    assert result["cpu"] == 15
    metrics = {}
    for endpoint in ENDPOINTS:
        entry = result["timings"][endpoint]
        assert len(entry["samples"]) == 24
        summary = {}
        for metric in ("wall_ns", "thread_ns"):
            values = sorted(item[metric] for item in entry["samples"])
            summary[metric] = {
                "median_ns": statistics.median(values),
                "p90_ns": values[math.ceil(24 * 0.9) - 1],
            }
        assert entry["stats"] == summary
        metrics[endpoint] = summary
    expected = {media.name: sha(media) for media in RAW.iterdir()}
    assert result["controls"]["saved_files"] == expected
    for media in expected:
        emitted = DATA / label / "saved/frames/acquisition-5" / media
        assert emitted.read_bytes() == (RAW / media).read_bytes()
    return result, {
        "sha256": sha(source),
        "backend_sha256": result["backend_sha256"],
        "metrics": metrics,
    }


def pair(order):
    baseline, a = validate_run(order + "-a")
    candidate, b = validate_run(order + "-b")
    assert a["backend_sha256"] != b["backend_sha256"]
    assert baseline["noncanonical_identity"] == candidate["noncanonical_identity"]
    baseline_errors = baseline["controls"]["bad_inputs"]
    assert baseline_errors == candidate["controls"]["bad_inputs"]
    elapsed_a, elapsed_b = (variant["metrics"]["full"] for variant in (a, b))
    savings = elapsed_a["wall_ns"]["median_ns"] - elapsed_b["wall_ns"]["median_ns"]
    assert savings >= 4_167_000
    assert elapsed_a["thread_ns"]["median_ns"] > elapsed_b["thread_ns"]["median_ns"]
    assert elapsed_a["wall_ns"]["p90_ns"] >= elapsed_b["wall_ns"]["p90_ns"]
    return {
        "baseline": a,
        "candidate": b,
        "full_wall_median_saved_ns": savings,
        "verified_equal_identity_cases": sorted(candidate["noncanonical_identity"]),
        "verified_aborted_media_controls": sorted(baseline_errors),
    }


def verify():
    plan = read(HERE / "plan.json")
    for relative, digest in plan["input_sha256"].items():
        assert sha(ROOT / relative) == digest, relative
    assert (DATA / "red.exit").read_text().strip() == "1"
    assert "AssertionError: [4, 4]" in (DATA / "red.stderr").read_text()
    controls = {}
    for label in ("QC-a", "QC-b"):
        assert (DATA / f"{label}.exit").read_text().strip() == "0"
        row = read(DATA / label / "result.json")
        assert row["separate_threads_depth_detached"] and row["concurrent_observation_detached"]
        controls[label] = row | {"sha256": sha(DATA / label / "result.json")}
    outcomes = {order: pair(order) for order in ("AB", "BA")}
    smallest = min(row["full_wall_median_saved_ns"] for row in outcomes.values())
    ordinary = {}
    for variant in "ab":
        lane = DATA / f"ordinary-{variant}"
        junit = lane / "junit.xml"
        suite = ET.parse(junit)
        tests = suite.findall(".//testcase")
        assert len(tests) == 6 and all(not list(test) for test in tests)
        assert (lane / "exit").read_text().strip() == "0"
        ordinary[variant] = {
            "junit_sha256": sha(junit),
            "passed_software_nodes": sorted(test.attrib["name"] for test in tests),
        }
    assert ordinary["a"]["passed_software_nodes"] == ordinary["b"]["passed_software_nodes"]
    return {
        "scope": "ISOLATED_SYNCHRONOUS_SOFTWARE_CANDIDATE",
        "disposition": "SOFTWARE_CANDIDATE_RETAINED",
        "qualification_not_run_in_native_worker": True,
        "isolated_raw_media_verified": sorted(path.name for path in RAW.iterdir()),
        "red_stderr_sha256": sha(DATA / "red.stderr"),
        "pairs": outcomes,
        "ordinary_recorder_checks": ordinary,
        "separate_thread_and_memory_controls": controls,
        "remaining_media_physics_if_min_saving_transfers_ns": 42_467_046 - smallest,
        "formal_credit_added": 0,
    }


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2, sort_keys=True))
