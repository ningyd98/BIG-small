"""Run the preregistered codec pairs against two verified local source exports."""

import hashlib
import json
import os
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

BASELINE = "ed81a77c9f27a6e092d34970b44481967ccbcfc1"
CHANGED = "src/cloud_edge_robot_arm/vision/local_temporal.py"
LOCAL = Path("cache/research/proposal-all-tests-sol62-20261130").resolve()
INPUTS = LOCAL / "closure-supervision-codec-cost-01"
RUN = LOCAL / "closure-supervision-copy-performance-01"
MEASURE = (
    Path(__file__).resolve().parent.parent
    / "round-proposal-runtime-closure-supervision-codec-cost-20261202"
    / "measure_supervision_codec.py"
)
SEQUENCE = (
    ("baseline", "late"),
    ("candidate", "late"),
    ("candidate", "late"),
    ("baseline", "late"),
    ("baseline", "late"),
    ("candidate", "late"),
    ("baseline", "early"),
    ("candidate", "early"),
    ("baseline", "profile"),
    ("candidate", "profile"),
)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, data):
    with path.open("x") as stream:
        json.dump(data, stream, sort_keys=True, indent=2)
        stream.write("\n")


def manifests():
    tree = subprocess.check_output(
        ["git", "ls-tree", "-rz", BASELINE, "--", "src", "pyproject.toml"]
    )
    sources = {}
    for line in tree.rstrip(b"\0").split(b"\0"):
        metadata, path = line.decode().split("\t", 1)
        mode, kind, sha1 = metadata.split()
        assert kind == "blob" and mode in {"100644", "100755"}
        sources[path] = sha1
    manifests_by_kind = {"baseline": {}, "candidate": {}}
    differences = []
    for path, git_sha in sources.items():
        baseline = (RUN / "baseline" / path).read_bytes()
        entry = f"blob {len(baseline)}\0".encode() + baseline
        assert hashlib.sha1(entry).hexdigest() == git_sha
        candidate = (RUN / "candidate" / path).read_bytes()
        manifests_by_kind["baseline"][path] = sha256(baseline)
        manifests_by_kind["candidate"][path] = sha256(candidate)
        if candidate != baseline:
            differences.append(path)
    for kind in manifests_by_kind:
        root = RUN / kind
        observed = {(root / "pyproject.toml").relative_to(root).as_posix()}
        observed.update(
            path.relative_to(root).as_posix()
            for path in (root / "src").rglob("*")
            if path.is_file()
        )
        assert observed == set(sources)
    assert differences == [CHANGED]
    return manifests_by_kind


def run_case(directory, root, manifest, mode, budget_s):
    directory.mkdir()
    name = "supervision-0.json" if mode == "early" else "supervision-3.json"
    shutil.copy2(INPUTS / name, directory / name)
    assert sha256((directory / name).read_bytes()) == sha256((INPUTS / name).read_bytes())
    write(directory / "historical-manifest.json", manifest)
    environment = dict(os.environ, PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1")
    environment["PYTHONPATH"] = str(root / "src")
    with (directory / "process.txt").open("xb") as transcript:
        result = subprocess.run(
            [
                "timeout",
                "--kill-after=2s",
                f"{min(15, budget_s):.6f}s",
                sys.executable,
                str(MEASURE),
                "--child",
                mode,
                "--shadow",
                str(root),
                "--output",
                str(directory),
            ],
            stdout=transcript,
            stderr=subprocess.STDOUT,
            env=environment,
            check=False,
        )
    write(directory / "process-exit.json", {"exit_code": result.returncode})
    assert result.returncode == 0, directory
    raw = directory / f"{mode}.result.json"
    scoped = read(raw)
    assert scoped["imports"][CHANGED] == manifest[CHANGED]
    assert scoped["controlled_rejection"] is None
    del scoped["imports"]
    scoped["original_result_sha256"] = sha256(raw.read_bytes())
    return scoped


def compare(results):
    pairs = []
    for index in range(0, 6, 2):
        base, trial = sorted(results[index : index + 2], key=lambda row: row["source"])
        assert base["input_sha256"] == trial["input_sha256"]
        pairs.append({name: trial[f"{name}_ns"] / base[f"{name}_ns"] for name in ("cpu", "wall")})
    early_cpu_ratio = results[7]["cpu_ns"] / results[6]["cpu_ns"]
    total_copies = [
        next(row["total_calls"] for row in part["measured_functions"] if row["function"] == "_copy")
        for part in results[-2:]
    ]
    summary = {
        "pair_ratios": pairs,
        "median_cpu_ratio": statistics.median(row["cpu"] for row in pairs),
        "median_wall_ratio": statistics.median(row["wall"] for row in pairs),
        "cpu_improvements": sum(row["cpu"] < 1 for row in pairs),
        "s0_cpu_ratio": early_cpu_ratio,
        "copy_total_calls_baseline_candidate": total_copies,
    }
    summary["passes"] = (
        summary["median_cpu_ratio"] <= 0.95
        and summary["median_wall_ratio"] <= 1.05
        and summary["cpu_improvements"] >= 2
        and early_cpu_ratio <= 1.15
        and total_copies[1] < total_copies[0]
    )
    return summary


def main():
    assert (RUN / "before.exit").read_text().strip() == "0"
    assert (RUN / "after.exit").read_text().strip() == "0"
    assert read(RUN / "structure.identity.before.json")["repeated_body_copies"] == 1
    assert read(RUN / "structure.identity.after.json")["repeated_body_copies"] == 0
    assert read(RUN / "controls.identity.before.json") == read(RUN / "controls.identity.after.json")
    manifests_by_kind = manifests()
    cpu = min(os.sched_getaffinity(0))
    os.sched_setaffinity(0, {cpu})
    stage = RUN / "timings"
    stage.mkdir()
    started = time.monotonic()
    results = []
    for index, (kind, mode) in enumerate(SEQUENCE, 1):
        budget = 178 - (time.monotonic() - started)
        assert budget > 2
        root = RUN / kind
        measured = run_case(
            stage / f"{index:02d}-{kind}-{mode}", root, manifests_by_kind[kind], mode, budget
        )
        results.append(dict(measured, source=kind, mode=mode))
    result = {
        "scope": "ISOLATED_ARCHIVED_CODEC_CANDIDATE",
        "baseline_commit": BASELINE,
        "verified_files_per_export": len(manifests_by_kind["baseline"]),
        "sole_changed_source": CHANGED,
        "source_sha256": {kind: manifest[CHANGED] for kind, manifest in manifests_by_kind.items()},
        "elapsed_s": time.monotonic() - started,
        "cpu_affinity": [cpu],
        "measurements": results,
        "summary": compare(results),
        "actual_cloud_calls": 0,
        "historical_utc_nodes_credited": 0,
    }
    write(stage / "terminal.json", result)
    print(json.dumps(result["summary"], sort_keys=True))


if __name__ == "__main__":
    main()
