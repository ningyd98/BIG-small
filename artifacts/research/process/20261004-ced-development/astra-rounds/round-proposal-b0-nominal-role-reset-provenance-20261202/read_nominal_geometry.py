"""Read historical geometry from the bound probe sources and saved frame states."""

import argparse
import ast
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree

ROUNDS = Path(__file__).resolve().parent.parent
ORIGINAL = ROUNDS / "round-proposal-b0-single-native-admission-20261202"
sys.path.insert(0, str(ORIGINAL))
from read_historical_placements import (  # noqa: E402
    CACHE,
    archived_fixed,
    archived_translated,
    check_pins,
    file_hash,
    read,
)

PLAN = Path(__file__).with_name("plan.json")
PROBE_ROUND = ROUNDS / "round-proposal-all-tests-sol62-entry-20261130"
PROBE_DATA = CACHE / "live-sol62-role-01"
CONFIG = "src/cloud_edge_robot_arm/simulation/config.py"
MODELS = "src/cloud_edge_robot_arm/simulation/models.py"
BACKEND = "src/cloud_edge_robot_arm/simulation/mujoco/backend.py"
CAMERA = "src/cloud_edge_robot_arm/simulation/mujoco/camera.py"
CAPTURE = "src/cloud_edge_robot_arm/vision/capture.py"
PROBE_RUNNER = "scripts/probe_rgbd_roles.py"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def actual_bound_files(report):
    result = {}
    for mapping in (
        report["bundle"]["cloud_snapshot"]["source_hashes"],
        report["edge_snapshot"]["source_hashes"],
        report["device_source_hashes"],
    ):
        for path, digest in mapping.items():
            assert result.setdefault(path, digest) == digest
    return result


def read_snapshot(commit, manifest, role_bindings):
    assert all(manifest.get(file) == expected for file, expected in role_bindings.items())
    sources = {}
    for path, expected in manifest.items():
        raw = subprocess.check_output(["git", "show", f"{commit}:{path}"])
        assert sha(raw) == expected, path
        sources[path] = raw
    return sources


def field_default(source, class_name, field_name):
    (model,) = (
        node
        for node in ast.parse(source).body
        if isinstance(node, ast.ClassDef) and node.name == class_name
    )
    (definition,) = (
        node
        for node in model.body
        if isinstance(node, ast.AnnAssign)
        and isinstance(node.target, ast.Name)
        and node.target.id == field_name
    )
    return definition.value


def extract_geometry(sources):
    model_path = ast.literal_eval(field_default(sources[CONFIG], "SimulatorConfig", "model_path"))
    default_pose = field_default(sources[MODELS], "PhysicalScenarioConfig", "object_pose")
    assert isinstance(default_pose, ast.Call) and default_pose.func.id == "field"
    (factory,) = (item.value for item in default_pose.keywords if item.arg == "default_factory")
    assert isinstance(factory, ast.Lambda) and factory.body.func.id == "Pose"
    coordinate = {arg.arg: ast.literal_eval(arg.value) for arg in factory.body.keywords}
    assert set(coordinate) == {"x", "y", "z"}
    object_center = [coordinate[axis] for axis in "xyz"]

    assert b"domain_randomization=False" in sources[PROBE_RUNNER]
    assert b"MuJoCoCaptureSession(simulator)" in sources[PROBE_RUNNER]
    assert (
        b'PhysicalScenarioConfig.scenario("S01_NORMAL_STATIC", seed=self._config.seed)'
        in sources[CAPTURE]
    )
    assert b"self._backend.initialize(self._config)" in sources[CAPTURE]
    assert b"MjModel.from_xml_path(str(model_path))" in sources[BACKEND]
    assert b'self._set_free_body_pose("object", scenario.object_pose)' in sources[BACKEND]
    assert b"self._total_physics_steps = 0" in sources[BACKEND]
    assert b'_set_free_body_pose("target_region"' not in sources[BACKEND]

    root = ElementTree.fromstring(sources[model_path])
    assert not root.findall(".//include")
    target = root.find("./worldbody/body[@name='object']")
    region = root.find("./worldbody/body[@name='target_region']")
    assert target is not None and region is not None
    target_box = target.find("geom[@name='object_geom']")
    region_box = region.find("geom[@name='target_region_geom']")
    assert all(
        element.get("type") == "box"
        and set(element.attrib).isdisjoint({"pos", "quat", "euler", "axisangle"})
        for element in (target_box, region_box)
    )
    assert all(set(body.attrib) == {"name", "pos"} for body in (target, region))
    assert target.find("freejoint[@name='object_free']") is not None
    assert object_center == [float(value) for value in target.get("pos").split()]
    return {
        "model_path": model_path,
        "target_geom_position_m": object_center,
        "target_local_box_half_size_m": [float(value) for value in target_box.get("size").split()],
        "region_center_m": [float(value) for value in region.get("pos").split()],
        "region_half_extent_m": [float(value) for value in region_box.get("size").split()],
        "inferred_physics_step": 0,
    }


def verify_frames(frames, scenario_id):
    assert len(frames) == 4 and len({frame["frame_id"] for frame in frames}) == 4
    assert len({(frame["episode_id"], frame["physics_state_hash"]) for frame in frames}) == 1
    for frame in frames:
        assert frame["scene_id"] == scenario_id and frame["sim_time_s"] == 0
        assert len(frame["pass_state_hashes"]) == 3
        assert set(frame["pass_state_hashes"]) == {frame["physics_state_hash"]}
        assert "physics_step" not in frame


def verify_role_geometry(plan):
    report = read(PROBE_DATA / "role-probe-report.json")
    baseline = read(PROBE_ROUND / "plan.json")["baseline"]
    public = read(PROBE_ROUND / "sol62-role-probe.public.json")
    assert file_hash(PROBE_DATA / "role-probe-report.json") == public["role_report_sha256"]
    bindings = actual_bound_files(report)
    assert bindings == plan["actual_role_source_union"] and len(bindings) == 26
    manifest = plan["git_object_files_sha256"][baseline]
    snapshot = read_snapshot(baseline, manifest, bindings)
    config = report["probe_config"]
    assert config["scenario_id"] == "S01_NORMAL_STATIC" and config["seed"] == 0
    assert report["capture"] == {"synchronized": True, "image_size": [320, 240]}
    geometry = extract_geometry(snapshot)
    raw_paths = [PROBE_DATA / f"attempt-{index:02}" / "observation.json" for index in range(4)]
    frames = [read(path) for path in raw_paths]
    verify_frames(frames, config["scenario_id"])
    return geometry | {
        "scene_id": config["scenario_id"],
        "seed": config["seed"],
        "comparison_baseline": read(PROBE_ROUND / "plan.json")["comparison_git_object"],
        "documented_root_baseline": baseline,
        "runtime_head_directly_recorded": False,
        "direct_physics_geometry": False,
        "evidence_kind": "FROZEN_RESET_PATH_AND_RAW_FRAME_STATE_IDENTITY",
        "sim_time_s_from_frames": frames[0]["sim_time_s"],
        "observation_sha256": [file_hash(path) for path in raw_paths],
        "raw_role_bound_paths": bindings,
        "parent_plan_root_inputs": {CONFIG: manifest[CONFIG]},
        "root_tree_reset_derivation": {path: manifest[path] for path in (MODELS, BACKEND, CAMERA)},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    plan = read(PLAN)
    check_pins(plan["inputs_sha256"])
    result = {
        "nominal_role_scene": verify_role_geometry(plan),
        "translated_g3": archived_translated(),
        "fixed_g3": archived_fixed(),
        "physical_disjointness_accepted": False,
        "new_cases": 0,
        "cloud_requests": 0,
    }
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    main()
