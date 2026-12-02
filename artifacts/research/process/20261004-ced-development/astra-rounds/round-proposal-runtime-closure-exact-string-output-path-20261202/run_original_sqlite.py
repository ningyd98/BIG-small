"""Run the one admitted SQLite UTC node with the isolated string candidate."""

import json
import shlex
import sys
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
REPO = next(parent for parent in HERE.parents if (parent / "pyproject.toml").is_file())
REMAINING = HERE.parent / "round-proposal-runtime-closure-remaining-20261202"
sys.path.insert(0, str(REMAINING))
import run_next  # noqa: E402

observe = run_next.observe
MEASUREMENT = HERE.parent / "round-proposal-runtime-closure-durable-reader-purity-review-20261202"
ROOT = REPO / observe.DATA / "utc-exact-string-01"
CODEC = "src/cloud_edge_robot_arm/vision/local_temporal.py"
NODE = (
    "tests/test_operational_runtime_closure.py::"
    "test_local_new_schema_ignores_utc_jump_but_external_does_not[sqlite]"
)


def read(path):
    return json.loads(path.read_bytes())


def preflight():
    for path in (HERE / "plan.json", MEASUREMENT / "plan.json", REMAINING / "plan.json"):
        observe.verify_inputs(read(path))
    baseline = read(ROOT / "base-manifest.json")
    candidate = read(ROOT / "trial-manifest.json")
    assert {name for name in baseline if baseline[name] != candidate[name]} == {CODEC}
    assert baseline.keys() == candidate.keys()
    for label, manifest in (("base", baseline), ("trial", candidate)):
        for name, digest in manifest.items():
            assert observe.digest(ROOT / label / name) == digest, name
    assert (ROOT / "red.exit").read_text().strip() == "1"
    assert (ROOT / "green.exit").read_text().strip() == "0"
    assert (ROOT / "base-controls.json").read_bytes() == (ROOT / "trial-controls.json").read_bytes()

    results = []
    for index in range(1, 7):
        pair = ROOT / "absolute-pairs" / f"pair-{index}"
        assert pair.with_suffix(".exit").read_text().strip() == "0"
        assert read(pair / "terminal.json")["completed_reads"] == 4
        results.append(
            [
                sum(read(pair / f"{category}-{rep}.json")[metric] for rep in (1, 2))
                for metric in ("cpu_ns", "wall_ns")
                for category in ("bootstrap", "supervision")
            ]
        )
    ratios = [
        [
            trial[0] / base[0],
            trial[1] / base[1],
            sum(trial[:2]) / sum(base[:2]),
            sum(trial[2:]) / sum(base[2:]),
        ]
        for base, trial in (
            (results[0], results[1]),
            (results[3], results[2]),
            (results[4], results[5]),
        )
    ]
    medians = [median(column) for column in zip(*ratios, strict=True)]
    assert all(
        actual <= limit for actual, limit in zip(medians, (1.02, 1.02, 0.95, 1.05), strict=True)
    )
    assert sum(row[2] < 1 for row in ratios) >= 2
    return {
        "pair_ratios": ratios,
        "median_ratios": medians,
        "candidate_codec_sha256": candidate[CODEC],
    }


def main():
    assert Path.cwd() == REPO
    output = ROOT / "original-sqlite-single"
    evidence = preflight()
    plan = read(REMAINING / "plan.json")
    assert observe.F20_EXIT.read_text().strip() == "0"
    assert plan["timeout_seconds"] == 900 and plan["term_grace_seconds"] == 5
    assert any(target["nodeid"] == NODE for target in plan["targets"])
    output.mkdir(mode=0o700)
    observe.write(output / "admission.json", evidence)
    run_next.extended_monitor(output)
    original_environment = observe.scoped_environment
    candidate_sources = ROOT / "trial" / "src"

    def candidate_environment(inner_plan, directory):
        return original_environment(inner_plan, directory) | {
            "PYTHONPATH": f"{candidate_sources}:{REPO}",
            "PYTEST_ADDOPTS": shlex.join(["-o", f"pythonpath={candidate_sources} {REPO}"]),
        }

    observe.scoped_environment = candidate_environment
    observe.PLAN = MEASUREMENT / "plan.json"
    return observe.run(plan | {"nodeid": NODE}, output, 0)


if __name__ == "__main__":
    raise SystemExit(main())
