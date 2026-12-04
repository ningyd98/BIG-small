"""Run one application-owned MuJoCo pilot with guaranteed PLAN request loss."""

import argparse
import fcntl
import hashlib
import json
import os
import sys
from contextlib import ExitStack
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
PRIOR = HERE.parent / "round-proposal-b0-sensor-frame-freeze-native-20261203"
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
HISTORICAL = CACHE / "b0-capture-sensor-frame-freeze-01/variant-b"
sys.path[:0] = [str(HISTORICAL / "src"), str(HISTORICAL), str(PRIOR)]


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def save(path, content):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(content, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


def prohibit_network(event, args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
        if event == "socket.getaddrinfo" or args[0].family in {2, 10}:
            raise PermissionError("internet sockets prohibited in the request-loss run")


def preflight(prior):
    plan = read(HERE / "plan.json")
    for path, expected in plan["inputs_sha256"].items():
        assert digest(ROOT / path) == expected, path
    diagnostics = prior.vector.old.bind_imports(HISTORICAL)
    previous = diagnostics.previous
    previous.NOMINAL = prior.source.NOMINAL
    role, (planner, binding) = prior.vector.old.checked_roles(
        previous, HISTORICAL, {"derived_bundle_hash": prior.source.BUNDLE}
    )
    historical = read(prior.NATIVE / "actual-worker-sources.json")
    assert len(historical) == 53 and historical == role["inventory"]
    drift = sorted(name for name, sha in historical.items() if digest(ROOT / name) != sha)
    assert len(drift) == 4

    settings, pools, references, groups, seeds, catalog = prior.refreshed_catalog(diagnostics)
    config = previous.placements.pool_config(settings, groups)
    limit = 2 * read(previous.placements.POLICY)["radius_per_side_m"]
    rejected = []
    for seed in range(984577, 994573):
        scene = previous.sample_scene(config, seed)
        if seed in seeds or scene.group_id in groups:
            rejected.append({"seed": seed, "reason": "EXISTING_SCENE"})
            continue
        xml, geometry = previous.placements.compiled_geometry(scene)
        nearest = min(
            (previous.placements.separation(geometry, ref) for ref in references),
            key=lambda row: row["axis_gap_m"],
        )
        if nearest["axis_gap_m"] > limit:
            break
        rejected.append({"seed": seed, "nearest": nearest})
    else:
        raise ValueError("no independent geometry within the registered seed range")

    from cloud_edge_robot_arm.research.network import NetworkSchedule

    assignment = previous.assignment(
        scene, {"bundle_hash": prior.source.BUNDLE, "pool_digest": previous.content_digest(pools)}
    )
    name = f"dev-g3-plan-request-loss-{scene.seed}"
    assignment["assignment_id"] = name + "::B0@5"
    assignment["base_assignment"]["assignment_id"] = name
    assignment["network_schedule"] = NetworkSchedule(
        schedule_id=name, rtt_ms=0, jitter_fraction=0, loss_rate=1.0, seed=seed
    ).model_dump(mode="json")
    receipt = {
        "scope": "HISTORICAL_984576_GENERATION_NEW_DEVELOPMENT_REQUEST_LOSS",
        "assignment": assignment,
        "compiled_scene_sha256": xml,
        "geometry": geometry,
        "references_compared": len(references),
        "nearest_reference": nearest,
        "independence_threshold_m": limit,
        "rejected_candidates": rejected,
        "catalog": catalog,
        "source_generation": {"sources": historical, "current_source_drift": drift},
        "role_report_sha256": digest(prior.source.NOMINAL / "probe/role-probe-report.json"),
        "real_provider_calls_allowed": 0,
    }
    return receipt, planner, binding


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("preflight", "run"))
    parser.add_argument("directory", type=Path)
    parser.add_argument("host_network_namespace")
    args = parser.parse_args()
    os.umask(0o077)
    assert Path("/proc/self/ns/net").readlink().as_posix() != args.host_network_namespace
    sys.addaudithook(prohibit_network)
    assert Path.cwd() == HISTORICAL
    import run_native as prior

    receipt, planner, binding = preflight(prior)
    if args.stage == "preflight":
        save(args.directory, receipt)
        return

    from scripts.run_rgbd_pilot import _RoleBoundPilotExecutor

    output = args.directory
    registration = read(output / "preflight-a.json")
    assert registration == read(output / "preflight-b.json") == receipt
    assert os.environ.get("MUJOCO_GL") == "egl" and os.environ.get("LIBGL_ALWAYS_SOFTWARE") == "1"
    with ExitStack() as locks:
        for path in prior.vector.LOCKS:
            lock = locks.enter_context(path.open("rb"))
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        renderer = prior.vector.old.software_renderer()
        assert "llvmpipe" in renderer["renderer"].lower()
        save(output / "claim.json", {
            "assignment_id": receipt["assignment"]["assignment_id"],
            "plan_sha256": digest(HERE / "plan.json"),
            "registration_sha256": digest(output / "preflight-a.json"),
            "network_namespace_isolated": True,
            "renderer": renderer,
        })
        case = output / "case"
        case.mkdir()
        executor = _RoleBoundPilotExecutor(
            {"role_probe": prior.source.NOMINAL / "probe", "timeout_s": 120},
            planner,
            binding,
            output,
        )
        assert planner._api_key == ""
        result = executor(receipt["assignment"], case)
        save(output / "outcome.json", result)


if __name__ == "__main__":
    main()
