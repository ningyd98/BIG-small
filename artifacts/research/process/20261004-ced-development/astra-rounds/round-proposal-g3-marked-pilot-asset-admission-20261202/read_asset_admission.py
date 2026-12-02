"""Read-only admission checks for the selected marker on the current G3 pilot path."""

import argparse
import hashlib
import json
import sys
from pathlib import Path
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
TREE = CACHE / "g3-live-nominal-offline-01/candidate"
HISTORICAL = Path("/tmp/bigsmall-g3-source-IDgFt5")
PAIR = CACHE / "g3-translated-method-development-01/assigned"
NOMINAL = CACHE / "g3-live-nominal-01/probe"
OLD_NOMINAL = CACHE / "live-sol62-role-postfix-01/probe"
RELATIVE = "assets/robots/franka_panda/scene_pose_marker_side_y_plus_75mm_r593.xml"


def deny_network(event, _args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
        raise PermissionError("no network in marked asset admission readback")


sys.addaudithook(deny_network)
sys.path[:0] = [str(TREE / "src"), str(TREE)]

from scripts import probe_rgbd_roles  # noqa: E402

from cloud_edge_robot_arm.datasets.rgbd.models import SceneSpec  # noqa: E402
from cloud_edge_robot_arm.research import pilot_worker  # noqa: E402
from cloud_edge_robot_arm.research.freeze_evidence import verify_role_probe_evidence  # noqa: E402
from cloud_edge_robot_arm.simulation.config import SimulatorConfig  # noqa: E402
from cloud_edge_robot_arm.vision.top_grasp import calibration_asset_sha256  # noqa: E402


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize(element):
    return (
        element.tag,
        sorted(element.attrib.items()),
        [
            normalize(child)
            for child in element
            if not child.get("name", "").startswith("pose_marker_")
        ],
    )


def marker_geometries(model):
    return [
        element
        for element in model.findall("./worldbody/body[@name='object']/geom")
        if element.get("name", "").startswith("pose_marker_")
    ]


def camera(model):
    camera_element = model.find("./worldbody/camera[@name='rgbd']")
    return {
        key: [float(value) for value in camera_element.attrib[key].split()]
        if key in ("pos", "quat")
        else float(camera_element.attrib[key])
        for key in ("pos", "quat", "fovy")
    }


def controls(path):
    candidates = {}
    for name in ("motion_controller.py", "skill_robot.py", "visual_servo.py"):
        relative = "src/cloud_edge_robot_arm/simulation/mujoco/" + name
        candidate, original = path / relative, HISTORICAL / relative
        candidates[name] = {
            "current_sha256": sha(candidate) if candidate.is_file() else None,
            "historical_sha256": sha(original) if original.is_file() else None,
        }
    return candidates


def readback():
    assert Path.cwd() == TREE
    assert probe_rgbd_roles.ROOT == TREE
    assert Path(pilot_worker.__file__).resolve().is_relative_to(TREE)
    plan = read(HERE / "plan.json")
    for name, expected in plan["inputs_sha256"].items():
        assert sha(ROOT / name) == expected, name
    generation_path = CACHE / "g3-live-nominal-offline-01/candidate-envelope.json"
    generation = read(generation_path)
    for name, expected in generation["files"].items():
        assert sha(TREE / name) == expected, name

    report = verify_role_probe_evidence(NOMINAL)
    assert report["available"] and report["scope"] == "NOMINAL_PROBE_ONLY"
    assert report["report"]["bundle_hash"] == generation["bundle_hash"]
    assert verify_role_probe_evidence(OLD_NOMINAL)["available"] is False
    profile = report["report"]["request_settings"]["grasp_profile"]
    expected = calibration_asset_sha256(profile)
    config = SimulatorConfig(
        render_rgb=True, render_depth=True, camera_width=320, camera_height=240
    )
    default = (TREE / config.model_path).resolve()
    original = HISTORICAL / RELATIVE
    assert default.is_relative_to(TREE) and not (TREE / RELATIVE).exists()
    assert sha(default) == expected and sha(original) != expected
    assert hashlib.sha256(default.read_bytes() + b"\n").hexdigest() != expected

    allocation = read(PAIR / "P.allocation.json")
    geometry = allocation["geometry"]
    marker_metadata = geometry["pose_marker"]
    assert geometry["asset_path"] == RELATIVE
    assert marker_metadata["marked_asset_sha256"] == allocation["asset_sha256"] == sha(original)
    assert marker_metadata["marker_id"] == 7 and marker_metadata["marker_size_m"] == 0.075
    current_xml, original_xml = (ElementTree.parse(path).getroot() for path in (default, original))
    assert not marker_geometries(current_xml)
    geoms = marker_geometries(original_xml)
    assert len(geoms) == 37
    assert all(
        all(geom.get(field) == "0" for field in ("mass", "contype", "conaffinity"))
        for geom in geoms
    )

    identical_xml_sections = {}
    for name, path in {
        "compiler": "compiler",
        "physics_option": "option",
        "default_gains_and_collision": "default",
        "actuators": "actuator",
        "arm_and_fingers": "./worldbody/body[@name='panda_link0']",
        "object_excluding_marker": "./worldbody/body[@name='object']",
        "target_region": "./worldbody/body[@name='target_region']",
    }.items():
        identical_xml_sections[name] = normalize(current_xml.find(path)) == normalize(
            original_xml.find(path)
        )
    assert all(identical_xml_sections.values())
    assert len(current_xml.find("actuator")) == len(original_xml.find("actuator")) == 9
    assert camera(current_xml) == camera(original_xml)

    historical_camera = {}
    for slot in ("P", "N"):
        [record] = read(PAIR / slot / "native/camera-setup.json")
        assert record["accepted"] and record["physics_step"] == 0
        assert record["position_m"] == [0.4, 0.08, 1.35]
        historical_camera[slot] = record["position_m"]
    assert (
        geometry["camera"]["calibration_version"]
        != read(NOMINAL / "attempt-00/observation.json")["calibration_version"]
    )

    prior = CACHE / "b0-vector-depth-worker-admission-01/registration.json"
    registered = read(prior)
    scene = SceneSpec.model_validate(registered["scene"])
    assert scene.asset_family_hash == expected and scene.scene_hash == registered["scene_hash"]
    xml, _ = pilot_worker.compile_pilot_scene(scene, config)
    compiled = ElementTree.fromstring(xml)
    assert not marker_geometries(compiled)
    camera_settings = scene.scene_parameters["camera"]
    assert camera(compiled) == {
        "pos": camera_settings["position"],
        "quat": camera_settings["quaternion"],
        "fovy": camera_settings["fovy"],
    }

    marked = SceneSpec.from_parameters(scene.scene_parameters, sha(original), scene.seed)
    try:
        pilot_worker.compile_pilot_scene(marked, config)
    except ValueError as problem:
        family_refusal = str(problem)
        assert family_refusal == "pilot scene asset family differs from calibrated asset"
    else:
        raise AssertionError("marked asset family passed the default pilot compiler")

    return {
        "scope": "READ_ONLY_MARKED_PILOT_ADMISSION",
        "candidate_manifest_sha256": sha(generation_path),
        "current_nominal_role_bundle_sha256": report["report"]["bundle_hash"],
        "current_nominal_accepted": True,
        "old_nominal_rejected": True,
        "pilot_source_sha256": sha(Path(pilot_worker.__file__)),
        "required_profile": profile,
        "required_profile_asset_sha256": expected,
        "default": {
            "asset_path": config.model_path,
            "asset_sha256": sha(default),
            "marker_geometries": 0,
            "matches_grasp_qualification": True,
            "satisfies_selected_marker": False,
            "compiled_camera_example": camera(compiled),
            "input_geometry_reference_sha256": sha(prior),
        },
        "historical_marked": {
            "asset_path": RELATIVE,
            "asset_sha256": sha(original),
            "marker_id": marker_metadata["marker_id"],
            "marker_size_m": marker_metadata["marker_size_m"],
            "marker_dictionary": marker_metadata["dictionary"],
            "marker_geometries": len(geoms),
            "marker_collision_flags_and_mass_zero": True,
            "matches_grasp_qualification": False,
            "normal_default_compile_refusal": family_refusal,
            "original_recipe_calibration": geometry["camera"],
            "actual_registered_camera_positions": historical_camera,
        },
        "xml_static_camera": camera(current_xml),
        "xml_mechanical_sections_equal_ignoring_marker": identical_xml_sections,
        "controller_source_comparison": controls(TREE),
        "loaded_gripper_geometry": "NOT_OBSERVED",
        "actual_action_admission": "NOT_STARTED",
        "new_jobs": 0,
        "reset_calls": 0,
        "commands": 0,
        "provider_calls": 0,
        "formal_g3_added": 0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = readback()
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")
