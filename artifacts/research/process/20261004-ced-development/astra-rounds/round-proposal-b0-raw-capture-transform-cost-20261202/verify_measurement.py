"""Recheck source isolation, byte equivalence and the registered timing gate."""

import hashlib
import json
import math
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
OUTPUT = ROOT / "cache/research/proposal-all-tests-sol62-20261130/b0-raw-capture-transform-cost-01"
SOURCE = "src/cloud_edge_robot_arm/simulation/mujoco/backend.py"
PROFILES = ("b0-native-wait-eight-step-profile-01", "b0-bootstrap-exact-row-native-01")


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def timing_summary(result):
    summary = {}
    for name, timing in result["timing"].items():
        observations = timing["samples_wall_cpu_ns"]
        assert len(observations) == 21 and min(value for pair in observations for value in pair) > 0
        wall, cpu = zip(*observations, strict=True)
        median_wall, median_cpu = statistics.median(wall), statistics.median(cpu)
        p90_wall = sorted(wall)[math.ceil(len(wall) * 0.9) - 1]
        assert [median_wall, median_cpu, p90_wall] == [
            timing[name] for name in ("median_wall_ns", "median_cpu_ns", "p90_wall_ns")
        ]
        summary[name] = {
            key: value for key, value in timing.items() if key != "samples_wall_cpu_ns"
        }
    return summary


def data_for(name, order, arm, manifests, receipt_hashes):
    base = OUTPUT / f"{name}.{order}.{arm}"
    receipt = base.with_suffix(base.suffix + ".json")
    assert base.with_suffix(base.suffix + ".exit").read_text().strip() == "0"
    assert base.with_suffix(base.suffix + ".stderr").stat().st_size == 0
    receive = read(receipt)
    assert receive["export"] == arm and receive["source"] == name
    assert (
        receive["environment"]["no_native_call"]
        and receive["environment"]["network_or_cloud_calls"] == 0
    )
    assert all(manifests[arm][path] == sha for path, sha in receive["source_sha256"].items())
    assert SOURCE in receive["source_sha256"]
    receipt_hashes[receipt.name] = digest(receipt)
    return receive


def main():
    frozen = read(HERE / "plan.json")["input_sha256"]
    assert all(digest(ROOT / name) == sha for name, sha in frozen.items())
    manifests = dict(
        zip(("baseline", "candidate"), read(OUTPUT / "source-manifests.json"), strict=True)
    )
    for arm, manifest in manifests.items():
        exported = OUTPUT / arm
        assert manifest == {
            path.relative_to(exported).as_posix(): digest(path)
            for path in (exported / "src").rglob("*")
            if path.is_file()
        }
    baseline, candidate = (manifests[name] for name in ("baseline", "candidate"))
    assert baseline.keys() == candidate.keys()
    assert [path for path in baseline if baseline[path] != candidate[path]] == [SOURCE]
    old_bytes = (OUTPUT / "baseline" / SOURCE).read_bytes()
    start = b"def _operation_detach(value: Any) -> Any:\n"
    expected = old_bytes.replace(
        start, start + b"    if type(value) is float:\n        return value\n", 1
    )
    assert (OUTPUT / "candidate" / SOURCE).read_bytes() == expected
    assert (ROOT / SOURCE).read_bytes() == old_bytes
    profile_reports = {}
    receipt_hashes = {}
    all_pairs_pass = True
    for profile in PROFILES:
        reports, timings, effects, reference = {}, {}, {}, None
        for order in ("AB", "BA", "profile"):
            entry = {}
            for arm in ("baseline", "candidate"):
                value = data_for(profile, order, arm, manifests, receipt_hashes)
                assert value["cpu"] == int((OUTPUT / "pinned-cpu").read_text())
                if reference is None:
                    reference = value["checks"]
                assert value["checks"] == reference and reference["depth_floats"] == 76800
                entry[arm] = value["timing"] if order == "profile" else timing_summary(value)
            if order == "profile":
                reports = entry
                continue
            timings[order] = entry
            a, b = (entry[arm]["full"] for arm in ("baseline", "candidate"))
            wall_removed = a["median_wall_ns"] - b["median_wall_ns"]
            cpu_removed = a["median_cpu_ns"] - b["median_cpu_ns"]
            effects[order] = {"wall_delta_ns": wall_removed, "cpu_delta_ns": cpu_removed}
            all_pairs_pass &= wall_removed >= 4_167_000 and cpu_removed > 0
        profile_reports[profile] = {
            "checks": reference,
            "timing": timings,
            "effects": effects,
            "instrumented_profiles": reports,
        }
    assert len(receipt_hashes) == 12
    print(
        json.dumps(
            {
                "candidate_passed_isolated_software_gate": all_pairs_pass,
                "profiles": profile_reports,
                "fixed_inputs": len(frozen),
                "source_file_count": len(baseline),
                "source_sha256": {"baseline": baseline[SOURCE], "candidate": candidate[SOURCE]},
                "pinned_cpu": int((OUTPUT / "pinned-cpu").read_text()),
                "independent_measurements": 8,
                "independent_instrumented_profiles": 4,
                "raw_receipts_sha256": receipt_hashes,
                "formal_b0_added": 0,
                "cloud_requests": 0,
                "new_native_attempts": 0,
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
