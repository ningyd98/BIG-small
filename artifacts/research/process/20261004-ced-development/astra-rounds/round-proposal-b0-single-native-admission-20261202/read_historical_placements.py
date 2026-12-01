"""Read the original eight translated-study resets, four fixed actions and role pose."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from xml.etree import ElementTree

from read_development_placements import CACHE, ROUNDS, file_hash, read

from cloud_edge_robot_arm.simulation.config import SimulatorConfig
from cloud_edge_robot_arm.simulation.models import PhysicalScenarioConfig

GEOMETRY_FIELDS = (
    "object_geom_position_m",
    "object_geom_rotation_row_major",
    "object_half_extent_m",
    "region_center_m",
    "region_half_extent_m",
)


def check_pins(pins):
    for path, expected in pins.items():
        assert file_hash(Path(path)) == expected, path


def archived_translated():
    plan = read(ROUNDS / "round-proposal-g3-common-method-development-20261201/plan.json")
    pins = plan["source_index"]["private_reference_sha256"]
    check_pins(pins)
    directory = Path(plan["source_index"]["raw_root"]) / "translated/episodes"
    path = directory / "allocation.json"
    allocation_sha = file_hash(path)
    group = read(path)
    rows = []
    for case in group["cases"]:
        original = directory / case["allocation_file"]
        assert file_hash(original) == case["allocation_sha256"]
        instance = original.parent / "instance"
        receipt = read(instance / "receipt.json")
        assert receipt["case"] == case["id"] and receipt["batch_sha256"] == allocation_sha
        assert receipt["allocation_sha256"] == case["allocation_sha256"]
        reset = instance / "reset-observed.json"
        assert file_hash(reset) == receipt["reset_sha256"]
        (end,) = [row for row in read(reset) if row["phase"] == "END" and not row["error"]]
        physical = end["result"]["physics_state"]
        assert physical["physics_step"] == receipt["physical_reset"]["physics_step"] == 0
        assert case["seed"] == receipt["physical_reset"]["seed"]
        assert physical["episode_id"] == receipt["physical_reset"]["episode_id"]
        assert physical["object_geom_position_m"] == receipt["physical_reset"]["observed_center_m"]
        assert physical["object_geom_position_m"] == case["reset_fixture_center_m"]
        assert (
            physical["object_geom_rotation_row_major"]
            == receipt["physical_reset"]["observed_rotation_row_major"]
        )
        rows.append(
            {
                "case_id": case["id"],
                "group": case["group"],
                "camera_view": case["view"],
                "seed": case["seed"],
                "physics_step": 0,
                "allocation_sha256": receipt["allocation_sha256"],
                "reset_sha256": receipt["reset_sha256"],
            }
            | {field: physical[field] for field in GEOMETRY_FIELDS}
        )
    assert len(rows) == 8 and len({row["case_id"] for row in rows}) == 8
    for group_id in {row["group"] for row in rows}:
        nominal, translated = sorted(
            (row for row in rows if row["group"] == group_id), key=lambda row: row["camera_view"]
        )
        assert nominal["camera_view"] == "nominal" and translated["camera_view"] == "translated"
        assert all(nominal[field] == translated[field] for field in GEOMETRY_FIELDS)
    return {"batch_allocation_sha256": allocation_sha, "resets": rows}


def archived_fixed():
    plan = read(ROUNDS / "round-proposal-g3-source-readback-20261201/plan.json")
    pins = plan["private_input_sha256"]
    check_pins(pins)
    rows = []
    for case in plan["assigned_ids"]:
        directory = Path(plan["private_raw_root"]) / case
        seal_file = directory / "acquisition-seal.json"
        assert file_hash(seal_file) == pins[str(seal_file)]
        seal = read(seal_file)
        assert seal["case_id"] == case
        oracle_seal = directory / "oracle-seal.json"
        assert file_hash(oracle_seal) == pins[str(oracle_seal)] == seal["oracle"]
        listed = read(oracle_seal)["files"]
        files = {
            name: directory / "oracle" / name
            for name in ("context.json", "physical-observations.json")
        }
        initial_pins = {str(path): listed[name] for name, path in files.items()}
        check_pins(initial_pins)
        context = read(files["context.json"])
        physical = read(files["physical-observations.json"])[0]
        assert context["reset_step"] == physical["physics_step"] == 0
        assert context["episode_id"] == physical["episode_id"]
        rows.append(
            {
                "case_id": case,
                "scene_hash": context["scene_hash"],
                "group_id": context["group_id"],
                "physics_step": 0,
                "oracle_seal_sha256": seal["oracle"],
                "physical_rows_sha256": listed["physical-observations.json"],
            }
            | {field: physical[field] for field in GEOMETRY_FIELDS}
        )
    assert len(rows) == 4
    return {"original_input_pins_matched": len(pins), "resets": rows}


def role_probe_geometry():
    parent = ROUNDS / "round-proposal-all-tests-sol62-entry-20261130"
    archive = CACHE / "live-sol62-role-01"
    original = archive / "role-probe-report.json"
    assert (
        file_hash(original) == read(parent / "sol62-role-probe.public.json")["role_report_sha256"]
    )
    plan = read(parent / "plan.json")
    git_object = plan["comparison_git_object"]
    names = (
        "scripts/probe_rgbd_roles.py",
        "src/cloud_edge_robot_arm/vision/capture.py",
        "src/cloud_edge_robot_arm/simulation/config.py",
        "src/cloud_edge_robot_arm/simulation/models.py",
        "src/cloud_edge_robot_arm/simulation/mujoco/backend.py",
        "assets/robots/franka_panda/scene.xml",
    )
    source_pins = {}
    for name in names:
        source = subprocess.check_output(["git", "show", f"{git_object}:{name}"])
        expected = hashlib.sha256(source).hexdigest()
        assert expected == file_hash(Path(name)), name
        source_pins[name] = expected
    config = read(original)["probe_config"]
    assert config["scenario_id"] == "S01_NORMAL_STATIC" and config["seed"] == 0
    simulator = SimulatorConfig(domain_randomization=False, seed=config["seed"])
    scenario = PhysicalScenarioConfig.scenario(config["scenario_id"], seed=simulator.seed)
    asset = ElementTree.parse(simulator.model_path).getroot()
    target = asset.find("./worldbody/body[@name='object']")
    region = asset.find("./worldbody/body[@name='target_region']")
    assert target is not None and region is not None
    target_box, region_box = target.find("geom"), region.find("geom")
    assert target_box is not None and region_box is not None
    pose = [getattr(scenario.object_pose, axis) for axis in "xyz"]
    assert pose == [float(value) for value in target.get("pos").split()]
    fields = []
    for index in range(config["warm_runs"] + 1):
        path = archive / f"attempt-{index:02}" / "observation.json"
        frame = read(path)
        assert frame["scene_id"] == scenario.scenario_id and frame["sim_time_s"] == 0
        assert len(frame["pass_state_hashes"]) == 3
        assert set(frame["pass_state_hashes"]) == {frame["physics_state_hash"]}
        fields.append((frame["episode_id"], frame["physics_state_hash"], file_hash(path)))
    assert len(fields) == 4 and len({(episode, state) for episode, state, _ in fields}) == 1
    return {
        "scene_id": scenario.scenario_id,
        "seed": scenario.seed,
        "target_geom_position_m": pose,
        "target_local_box_half_size_m": [float(value) for value in target_box.get("size").split()],
        "region_center_m": [float(value) for value in region.get("pos").split()],
        "region_half_extent_m": [float(value) for value in region_box.get("size").split()],
        "evidence_kind": "FROZEN_RESET_PATH_AND_RAW_FRAME_STATE_IDENTITY",
        "frozen_git_object": git_object,
        "source_sha256": source_pins,
        "observation_sha256": [digest for _, _, digest in fields],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    report = {
        "translated_g3": archived_translated(),
        "fixed_g3": archived_fixed(),
        "nominal_role_scene": role_probe_geometry(),
        "physical_disjointness_accepted": False,
        "new_cases": 0,
        "cloud_requests": 0,
    }
    with args.output.open("x") as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    main()
