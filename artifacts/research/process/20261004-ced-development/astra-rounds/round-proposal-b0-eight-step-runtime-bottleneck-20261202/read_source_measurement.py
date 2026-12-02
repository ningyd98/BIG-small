"""Reconcile balanced A/B guard timing with the original B0 endpoint counts."""

import hashlib
import json
import math
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = (
    ROOT / "cache/research/proposal-all-tests-sol62-20261130/b0-eight-step-runtime-bottleneck-01"
)
ENDPOINTS = ("active", "owned_wait")
METRICS = ("wall_ns", "thread_ns")
MINIMUM_NS = 4_167_000


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verified_stats(order, variant):
    raw_path = CACHE / f"measure-{order}-{variant}/measurements.json"
    row = read(raw_path)
    assert row["variant"] == variant and row["order"] == order and row["cpu"] == 15
    assert (
        row["lease_released"] and row["attempt_ended"] and row["paired_source_generation_rejected"]
    )
    assert row["role_sources"] == 53 and row["cloud_requests"] == row["physical_steps"] == 0
    outcome = {"raw_sha256": sha(raw_path), "source_sha256": row["distinct_source_hash"]}
    for endpoint in ENDPOINTS:
        entry = row["measurements"][endpoint]
        assert len(entry["raw"]) == 24
        outcome[endpoint] = {}
        for metric in METRICS:
            values = sorted(item[metric] for item in entry["raw"])
            outcome[endpoint][metric] = {
                "median_ns": statistics.median(values),
                "p90_ns": values[math.ceil(0.9 * len(values)) - 1],
            }
        assert outcome[endpoint] == entry["stats"]
    outcome["cpu_total_tick_deltas"] = [
        b - a for a, b in zip(row["before_cpu_ticks"], row["after_cpu_ticks"], strict=True)
    ]
    return outcome


def equivalence():
    receipt = CACHE / "source-equivalence-green.json"
    controls = read(receipt)
    base, candidate = controls["variant-a"], controls["variant-b"]
    assert base.keys() == candidate.keys()
    cases = {}
    for label, recorded in base.items():
        replay = candidate[label]
        assert recorded["decision"] == replay["decision"]
        assert recorded["path_checks"] == replay["path_checks"]
        cases[label] = {
            "decision": replay["decision"] if isinstance(replay["decision"], dict) else "accepted",
            "fresh_byte_reads": sum(check[0] == "read_bytes" for check in replay["path_checks"]),
            "baseline_digest_calls": len(recorded["hash_byte_lengths"]),
            "candidate_digest_calls": len(replay["hash_byte_lengths"]),
        }
    assert cases["warm"]["candidate_digest_calls"] == 0
    assert cases["warm"]["fresh_byte_reads"] == 2
    assert (CACHE / "source-equivalence-red.exit").read_text().strip() == "1"
    assert (CACHE / "source-equivalence-green.exit").read_text().strip() == "0"
    return {
        "red_sha256": sha(CACHE / "source-equivalence-red.json"),
        "green_sha256": sha(receipt),
        "cases": cases,
    }


def mains():
    source = read(HERE / "intervals.public.json")
    calls = source["calls"]
    counts = {
        "active": calls["_VisualEpisode.check_active"],
        "owned_wait": calls["VisualWorkerRuntime.assert_owned_plan_wait"],
    }
    assert counts["active"] + 4 * counts["owned_wait"] == 18
    comparison = {}
    for order in ("AB", "BA"):
        a, b = (verified_stats(order, variant) for variant in "ab")
        assert a["source_sha256"] != b["source_sha256"]
        estimate = sum(
            counts[endpoint]
            * (a[endpoint]["wall_ns"]["median_ns"] - b[endpoint]["wall_ns"]["median_ns"])
            for endpoint in ENDPOINTS
        )
        p90_change = {
            endpoint: b[endpoint]["wall_ns"]["p90_ns"] - a[endpoint]["wall_ns"]["p90_ns"]
            for endpoint in ENDPOINTS
        }
        comparison[order] = {
            "baseline": a,
            "candidate": b,
            "predicted_eight_step_savings_ns": estimate,
            "p90_wall_change_ns": p90_change,
            "meets_performance_gate": estimate >= MINIMUM_NS and max(p90_change.values()) <= 0,
        }
    assert not any(row["meets_performance_gate"] for row in comparison.values())
    return {
        "disposition": "ARCHIVE_PERFORMANCE_GATE_FAILED",
        "source_fixture": equivalence(),
        "comparisons": comparison,
        "original_endpoint_calls": counts,
        "minimum_savings_ns": MINIMUM_NS,
        "added_native_or_formal_credit": 0,
    }


if __name__ == "__main__":
    print(json.dumps(mains(), indent=2, sort_keys=True))
