"""Read the pinned development reset placements without starting MuJoCo."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np

ROUNDS = Path(__file__).resolve().parent.parent
PLAN = Path(__file__).with_name("plan.json")
CACHE = Path("cache/research/proposal-all-tests-sol62-20261130")
CANDIDATE_TREE = Path("cache/worktrees/harness-candidate-v10-phase2-20261121")
G1 = Path("experiments/results/g1-skill-handoff-20261125/physical-capture-01")
G1_PLAN = ROUNDS / "round-proposal-g1-continuous-cpu-branches-20261201/plan.json"


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def recover_g1_sources(plan):
    found = {}
    for relative in plan["missing_at_listed_paths"]:
        path = CANDIDATE_TREE / relative
        assert path.is_file() and not path.is_symlink()
        digest = file_hash(path)
        assert digest == plan["historical_g1_index"][relative], relative
        found[relative] = {
            "sha256": digest,
            "size": path.stat().st_size,
            "verified_alternate_root": str(CANDIDATE_TREE),
        }
    return found


def g1_placement(case, frozen):
    relative = G1 / case
    parent = CANDIDATE_TREE / relative
    normal, geometry = (parent / name for name in ("normal.npz", "physical-geometries.npz"))
    normal_sha = file_hash(normal)
    assert normal_sha == frozen["local_readonly_inputs_sha256"][str(relative / normal.name)]
    (script,) = [
        (name, row)
        for name, row in frozen["git_inputs"].items()
        if name.endswith("/handoff-physics-native.py")
    ]
    source = subprocess.check_output(["git", "show", f"{script[1]['commit']}:{script[0]}"])
    assert hashlib.sha256(source).hexdigest() == script[1]["sha256"]
    assert b"geom('object_geom')" in source
    assert b"centers'][end,10,:2]-[.2,.25]" in source
    with (
        np.load(normal, allow_pickle=False) as states,
        np.load(geometry, allow_pickle=False) as geoms,
    ):
        assert states["step"][0] == 0
        names = geoms["names"].tolist()
        index = names.index("object_geom")
        assert index == 10 and states["centers"].shape[1] == len(names)
        vertices = geoms["local_vertices"][index]
        half_size = (vertices.max(axis=0) - vertices.min(axis=0)) / 2
        return {
            "case": case,
            "seed": read(parent / "summary.json")["seed"],
            "physics_step": int(states["step"][0]),
            "target_geom_center_world_m": states["centers"][0, index].tolist(),
            "target_local_box_half_size_m": half_size.tolist(),
            "region_xy_from_original_containment_reader_m": [0.2, 0.25],
            "region_half_extent_xy_from_original_containment_reader_m": [0.08, 0.08],
            "physics_sha256": normal_sha,
            "local_geometries_sha256": file_hash(geometry),
            "original_reader_sha256": script[1]["sha256"],
        }


def g3_placement(parent, arm):
    directory = CACHE / parent / "assigned" / arm
    path = directory / "native/reset-observed.json"
    (ended,) = [row for row in read(path) if row["phase"] == "END" and not row["error"]]
    state = ended["result"]["physics_state"]
    assert state["physics_step"] == ended["physics_step"] == 0
    return {
        "batch": parent,
        "arm": arm,
        "seed": ended["parameters"]["requested"]["seed"],
        "physics_step": state["physics_step"],
        "target_geom_center_world_m": state["object_geom_position_m"],
        "target_local_box_half_size_m": state["object_half_extent_m"],
        "region_center_world_m": state["region_center_m"],
        "region_half_size_m": state["region_half_extent_m"],
        "reset_sha256": file_hash(path),
    }


def g4_placement(arm):
    directory = CACHE / "g4-pair-live-sol62-02" / arm
    path = directory / "physics.json"
    initial = read(path)[0]
    assert initial["physics_step"] == 0
    result = read(directory / "result.json")
    return {
        "arm": arm,
        "seed": result["seed"],
        "physics_step": initial["physics_step"],
        "target_center_world_m": initial["object_position_m"],
        "target_world_projected_half_extent_xy_m": initial["object_half_extent_xy_m"],
        "region_center_xy_m": initial["region_center_xy_m"],
        "region_half_extent_xy_m": initial["region_half_extent_xy_m"],
        "fault_start_step": result["fault_start_step"],
        "physics_sha256": file_hash(path),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    plan = read(PLAN)
    assert all(
        file_hash(Path(path)) == expected for path, expected in plan["inputs_sha256"].items()
    )
    g1 = recover_g1_sources(plan)
    result = {
        "frozen_inputs_matched": len(plan["inputs_sha256"]),
        "g1_historical_originals_recovered": g1,
        "g1_native_resets": [g1_placement(case, read(G1_PLAN)) for case in ("fit-a", "fit-b")],
        "g3_native_resets": [
            g3_placement(parent, arm)
            for parent in ("g3-common-method-development-01", "g3-translated-method-development-01")
            for arm in ("P", "N")
        ],
        "g4_native_resets": [g4_placement(arm) for arm in ("LOCAL", "FULL_REMAINING")],
        "physical_disjointness_accepted": False,
        "new_cases": 0,
        "cloud_requests": 0,
    }
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    main()
