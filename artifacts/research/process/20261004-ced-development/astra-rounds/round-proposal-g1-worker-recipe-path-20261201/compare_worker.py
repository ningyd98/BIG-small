"""Compare unsigned worker deployment receipts while retaining their real absolute paths."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def compare_deployment(data):
    builds = [read(data / f"g1-worker-assembly-{number}.json") for number in ("01", "02")]
    if any(builds[0][key] != builds[1][key] for key in builds[0] if key != "source_root"):
        raise ValueError("independent source trees differ")
    parents = [read(data / f"g1-worker-deploy-{number}-primary.json") for number in ("01", "02")]
    first, second = parents
    fields = ("generation", "derivation", "optical_batch", "loaded_modules")
    if any(first[key] != second[key] for key in fields):
        raise ValueError("assembly, derived identities or resolved source files differ")
    results = {}
    for slot in ("fit-a", "fit-b"):
        details = []
        sources = []
        for number, compiled in zip(("01", "02"), parents, strict=True):
            primary = data / f"g1-worker-deploy-{number}-primary"
            cold = data / f"g1-worker-deploy-{number}-cold"
            request_bytes, recipe_bytes = (
                (primary / f"{slot}-{kind}.json").read_bytes() for kind in ("request", "recipe")
            )
            if (
                request_bytes != (cold / f"{slot}-request.json").read_bytes()
                or recipe_bytes != (cold / f"{slot}-recipe.json").read_bytes()
            ):
                raise ValueError(
                    f"independent processes disagree in deployment {number}, slot {slot}"
                )
            request, recipe = map(json.loads, (request_bytes, recipe_bytes))
            request_sha, recipe_sha = digest(request_bytes), digest(recipe_bytes)
            receipt = compiled["recipes"][slot]
            expected_ledger = str(
                data / f"g1-worker-assembly-{number}" / "execution-ledger" / first["optical_batch"]
            )
            if (
                request_sha != receipt["request_sha256"]
                or recipe_sha != receipt["recipe_sha256"]
                or request.pop("training_resource_ledger_directory") != expected_ledger
                or recipe["settings"].pop("registered_training_execution_request") != request_sha
                or recipe["authorization_in_recipe"] is not False
                or receipt["release_refusal"]
                != "no registered development training release authority"
            ):
                raise ValueError(f"the original deployment proof changes on slot {slot}")
            details.append(receipt)
            sources.append((request, recipe))
        if sources[0] != sources[1]:
            raise ValueError(f"unexpected non-path field differs on slot {slot}")
        results[slot] = details
    return {
        "generation": first["generation"],
        "derivation": first["derivation"],
        "optical_batch": first["optical_batch"],
        "resolved_sources_sha256": first["loaded_modules"],
        "recipes": results,
        "same_root_cold_recipe_comparisons": 4,
        "permitted_absolute_path_differences_verified": True,
        "registered_training_release": False,
    }


def read_dispatch(path):
    raw = path.read_bytes()
    result = json.loads(raw)
    delays = []
    for trial in result["trials"]:
        reason = trial["terminal_reason"]
        prefix = "ValueError:visual servo sample/IK deadline exceeded"
        if reason.startswith(prefix):
            value = float(reason[len(prefix) :].strip().lstrip("(").removesuffix("s)"))
            if value <= 0.100:
                raise ValueError("the original fixture did not cross the latency gate")
            delays.append(value)
            trial["terminal_reason"] = prefix
    if len(delays) != 1 or result["native_physics_steps"] != 0 or not result["recording_only"]:
        raise ValueError("recording scope or measured delay gate missing")
    return result, digest(raw), delays[0]


def compare_dispatch(data):
    a, b = (
        read_dispatch(data / f"g1-worker-dispatch-checked-{number}.json") for number in ("01", "02")
    )
    if a[0] != b[0] or not a[0]["ordinary_dispatch_checked"]:
        raise ValueError("recording control, measured feedback or raw actuator records differ")
    projections = []
    refusals = []
    terminal = None
    for trial in a[0]["trials"]:
        if "comparison" in trial:
            projections.append(
                {"case": trial["case"], "mode": trial["mode"], **trial["comparison"]}
            )
        elif trial["mode"] == "retain":
            terminal = trial["controller_readback"]["dispatch"][-1]
        else:
            refusals.append(
                {
                    "mode": trial["mode"],
                    "stop_tick": trial["recorded_tick"],
                    "reason": trial["terminal_reason"],
                    "accepted_before_refusal": len(trial["controller_readback"]["dispatch"]),
                }
            )
    if len(projections) != 5 or len(refusals) != 7 or terminal is None:
        raise ValueError("incomplete recording coverage")
    return {
        "projected_lanes": projections,
        "refusals": refusals,
        "terminal_hold_tick": terminal["tick"],
        "ordinary_controller_forwards": True,
        "raw_readback_sha256": [a[1], b[1]],
        "raw_recording_latency_s": [a[2], b[2]],
        "cold_recording_matches_except_sample_latency": True,
        "training_worker_physics_attempts": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    data = args.data.resolve()
    proved = {"deployment": compare_deployment(data), "recording": compare_dispatch(data)}
    with args.output.open("x") as stream:
        json.dump(proved, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    main()
