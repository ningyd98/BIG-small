"""Verify a development-only marked recipe against actual compiled MuJoCo models."""

import argparse
import fcntl
import hashlib
import json
import math
import shutil
import sys
from contextlib import ExitStack
from pathlib import Path
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
TREE = CACHE / "g3-live-nominal-offline-01/candidate"
HISTORICAL = Path("/tmp/bigsmall-g3-source-IDgFt5")
STATIC = CACHE / "g3-marked-static-calibration-01"
NOMINAL = CACHE / "g3-live-nominal-01/probe"
BASE = TREE / "assets/robots/franka_panda/scene.xml"
MARKED = HISTORICAL / "assets/robots/franka_panda/scene_pose_marker_side_y_plus_75mm_r593.xml"
CONFIG = HISTORICAL / "configs/research/native_operational_calibration_side_y_plus_75mm_r593.yaml"
CONTROLLER = "src/cloud_edge_robot_arm/simulation/mujoco"
LOCKS = (
    ROOT / "cache/worktrees/harness-candidate-v10-phase2-20261121"
    "/experiments/results/g1-visibility-pose-repair-20261124/egl.lock",
    HERE.parent.parent / "astra-repair-execution/R07/producer/renderer.lock",
    CACHE / "g3-native-renderer.lock",
)
TOL = 1e-9


def deny_network(event, _args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
        raise PermissionError("no network in the development recipe bridge")


sys.addaudithook(deny_network)
sys.path[:0] = [str(TREE / "src"), str(TREE)]

import mujoco  # noqa: E402
import numpy as np  # noqa: E402

from cloud_edge_robot_arm.datasets.rgbd.models import SceneSpec  # noqa: E402
from cloud_edge_robot_arm.research import native_calibration_collection, pilot_worker  # noqa: E402
from cloud_edge_robot_arm.research.freeze_evidence import verify_role_probe_evidence  # noqa: E402
from cloud_edge_robot_arm.simulation.config import SimulatorConfig  # noqa: E402
from cloud_edge_robot_arm.vision.native_calibration import (  # noqa: E402
    APPLICATION_INDEX_PATH,
    NativeCalibrationSource,
)
from cloud_edge_robot_arm.vision.role_models import (  # noqa: E402
    RoleModelBundle,
    RoleProviderSnapshot,
)
from cloud_edge_robot_arm.vision.runtime_binding import RoleRuntimeBinding  # noqa: E402
from cloud_edge_robot_arm.vision.top_grasp import (  # noqa: E402
    CURRENT_GRASP_PROFILE,
    calibration_asset_sha256,
    matches_calibrated_gripper,
)


def pairs(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("duplicate JSON member")
    return result


def reject_constant(value):
    raise ValueError(f"nonfinite JSON value: {value}")


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=pairs, parse_constant=reject_constant)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sha(path):
    if not path.is_file() or path.resolve(strict=True) != path.absolute():
        raise ValueError("evidence file must be a regular nonsymlink path")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write(path, value):
    with path.open("xb") as stream:
        stream.write(canonical(value) + b"\n")


def refusal(function, expected):
    try:
        function()
    except ValueError as failure:
        if str(failure) != expected:
            raise
    else:
        raise AssertionError("required rejection did not occur")
    return expected


def marker_nodes(tree):
    return {
        geom.attrib["name"]: dict(geom.attrib)
        for geom in tree.findall("./worldbody/body[@name='object']/geom")
        if geom.get("name", "").startswith("pose_marker_")
    }


def expected_recipe():
    plan = HERE / "plan.json"
    for name, expected in read(plan)["inputs_sha256"].items():
        assert sha(ROOT / name) == expected, name
    for function in (
        matches_calibrated_gripper,
        pilot_worker.compile_pilot_scene,
        NativeCalibrationSource.from_application,
    ):
        assert Path(function.__code__.co_filename).resolve().is_relative_to(TREE)
    stat = read(STATIC / "registration.json")
    a, b = [read(STATIC / slot / "reference.json") for slot in ("P", "N")]
    assert a["state_sha256"] == b["state_sha256"]
    optical = read(STATIC / "cold-a.json")
    assert optical == read(STATIC / "cold-b.json") and optical["positive_and_negative_as_expected"]
    assert sha(BASE) == stat["slots"]["N"]["sha256"]
    assert sha(MARKED) == stat["slots"]["P"]["sha256"]
    for row in optical["results"]:
        path = STATIC / row["slot"] / "blind/observation.json"
        assert sha(path) == row["frame_sha256"]
    marker = stat["marker"]
    assert marker["marker_id"] == 7 and marker["marker_size_m"] == 0.075
    assert marker["marked_asset_sha256"] == sha(MARKED)
    geoms = marker_nodes(ElementTree.parse(MARKED).getroot())
    assert len(geoms) == 37
    assert all(
        all(geom[key] == "0" for key in ("mass", "contype", "conaffinity"))
        for geom in geoms.values()
    )
    assert not marker_nodes(ElementTree.parse(BASE).getroot())
    sources = {
        name: sha(TREE / name)
        for name in (
            f"{CONTROLLER}/motion_controller.py",
            f"{CONTROLLER}/skill_robot.py",
            f"{CONTROLLER}/camera.py",
            f"{CONTROLLER}/backend.py",
            "src/cloud_edge_robot_arm/vision/pose_markers.py",
            "src/cloud_edge_robot_arm/vision/top_grasp.py",
        )
    }
    return {
        "schema": "g3.marked-family.recipe-development.v1",
        "source_plan_sha256": sha(plan),
        "candidate_commit": "5487935bf48082802dd5cb41bd7de196b42106ce",
        "base": {"file": str(BASE.relative_to(TREE)), "sha256": sha(BASE)},
        "marked": {"file": str(MARKED.relative_to(HISTORICAL)), "sha256": sha(MARKED)},
        "effective_camera": stat["camera"],
        "marker": marker,
        "registered_optical_geoms": geoms,
        "static_receipt_sha256": sha(STATIC / "cold-a.json"),
        "frame_hashes": {row["slot"]: row["frame_sha256"] for row in optical["results"]},
        "controller_and_camera_sources": sources,
        "permitted_overlay": {
            "camera_pos": stat["camera_position_m"],
            "camera_quat": [1.0, 0.0, 0.0, 0.0],
            "camera_fovy_deg": stat["fovy_deg"],
            "object_xyz": stat["reset_request"]["object_pose"],
            "object_yaw_rad": stat["reset_request"]["object_yaw_rad"],
        },
        "library": {"mujoco": mujoco.__version__, "numpy": np.__version__},
        "dynamic_bounds": None,
        "execution_admitted": False,
    }


def verify_recipe(recipe, expected):
    if canonical(recipe) != canonical(expected):
        raise ValueError("development recipe differs from the frozen inputs")


def named(model, kind, size):
    enum = getattr(mujoco.mjtObj, f"mjOBJ_{kind}")
    result = {mujoco.mj_id2name(model, enum, index): index for index in range(size)}
    if None in result or len(result) != size:
        raise ValueError(f"complete unique {kind} names required")
    return result


def qpos_width(kind):
    if kind == mujoco.mjtJoint.mjJNT_FREE:
        return 7
    if kind == mujoco.mjtJoint.mjJNT_BALL:
        return 4
    return 1


def compare_loaded(base, marked, marker_names):
    specs = (
        ("BODY", "nbody", "body", ("mass", "inertia", "ipos", "iquat", "pos", "quat", "gravcomp")),
        ("JOINT", "njnt", "jnt", ("type", "pos", "axis", "range", "stiffness", "limited")),
        (
            "GEOM",
            "ngeom",
            "geom",
            (
                "type",
                "size",
                "pos",
                "quat",
                "contype",
                "conaffinity",
                "friction",
                "margin",
                "gap",
                "solref",
                "solimp",
                "condim",
            ),
        ),
        ("SITE", "nsite", "site", ("type", "pos", "quat", "size")),
        (
            "ACTUATOR",
            "nu",
            "actuator",
            (
                "trntype",
                "gaintype",
                "biastype",
                "gainprm",
                "biasprm",
                "gear",
                "ctrlrange",
                "ctrllimited",
                "forcerange",
            ),
        ),
    )
    maximum = 0.0
    comparisons = 0

    def same(label, left, right):
        nonlocal maximum, comparisons
        lhs, rhs = np.asarray(left), np.asarray(right)
        if lhs.shape != rhs.shape or not np.isfinite(lhs).all() or not np.isfinite(rhs).all():
            raise ValueError(f"compiled model differs: {label}")
        if lhs.dtype.kind in "biu" and rhs.dtype.kind in "biu":
            if not np.array_equal(lhs, rhs):
                raise ValueError(f"compiled model differs: {label}")
        else:
            error = float(np.max(np.abs(lhs - rhs), initial=0.0))
            maximum = max(maximum, error)
            if error > TOL:
                raise ValueError(f"compiled model differs: {label}")
        comparisons += 1

    bodies = [named(model, "BODY", model.nbody) for model in (base, marked)]
    joints = [named(model, "JOINT", model.njnt) for model in (base, marked)]
    body_names = [{v: k for k, v in part.items()} for part in bodies]
    joint_names = [{v: k for k, v in part.items()} for part in joints]
    for kind, size, prefix, fields in specs:
        a, b = [named(model, kind, getattr(model, size)) for model in (base, marked)]
        extras = set(marker_names) if kind == "GEOM" else set()
        if set(b) - set(a) != extras or set(a) - set(b):
            raise ValueError(f"compiled {kind} names differ")
        for name, ai in a.items():
            bi = b[name]
            for field in fields:
                attr = f"{prefix}_{field}"
                same(f"{name}.{attr}", getattr(base, attr)[ai], getattr(marked, attr)[bi])
            if kind in {"BODY", "JOINT", "GEOM", "SITE"}:
                field = "body_parentid" if kind == "BODY" else f"{prefix}_bodyid"
                if (
                    body_names[0][int(getattr(base, field)[ai])]
                    != body_names[1][int(getattr(marked, field)[bi])]
                ):
                    raise ValueError(f"compiled parent differs: {name}")
            if kind == "JOINT":
                width = qpos_width(base.jnt_type[ai])
                x, y = int(base.jnt_qposadr[ai]), int(marked.jnt_qposadr[bi])
                same(f"{name}.qpos0", base.qpos0[x : x + width], marked.qpos0[y : y + width])
            if kind == "ACTUATOR":
                x, y = base.actuator_trnid[ai], marked.actuator_trnid[bi]
                if (
                    any(int(item) != -1 for item in (x[1], y[1]))
                    or joint_names[0][int(x[0])] != joint_names[1][int(y[0])]
                ):
                    raise ValueError(f"compiled actuator target differs: {name}")
        for name in extras:
            index = b[name]
            if body_names[1][int(marked.geom_bodyid[index])] != "object":
                raise ValueError(f"marked geometry is on the wrong body: {name}")
            same(
                f"{name}.collision_bits",
                [marked.geom_contype[index], marked.geom_conaffinity[index]],
                [0, 0],
            )
    for attr in ("timestep", "gravity", "integrator", "solver", "iterations"):
        same(attr, getattr(base.opt, attr), getattr(marked.opt, attr))
    for attr in ("nq", "nv", "na", "nu", "nconmax"):
        same(attr, getattr(base, attr), getattr(marked, attr))
    return {"field_comparisons": comparisons, "maximum_component_delta": maximum}


def overlay(path, recipe):
    root = ElementTree.parse(path).getroot()
    fixed = recipe["permitted_overlay"]
    camera = root.find("./worldbody/camera[@name='rgbd']")
    body = root.find("./worldbody/body[@name='object']")
    for key, value in (("pos", fixed["camera_pos"]), ("quat", fixed["camera_quat"])):
        camera.set(key, " ".join(str(item) for item in value))
    camera.set("fovy", str(fixed["camera_fovy_deg"]))
    body.set("pos", " ".join(str(fixed["object_xyz"][axis]) for axis in "xyz"))
    half = fixed["object_yaw_rad"] / 2
    body.set("quat", f"{math.cos(half)} 0 0 {math.sin(half)}")
    return ElementTree.tostring(root, encoding="unicode")


def measured_optics(model):
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    assert data.time == 0.0
    index = model.camera("rgbd").id
    rotation = data.cam_xmat[index].reshape(3, 3) @ np.diag([1, -1, -1])
    transform = np.eye(4)
    transform[:3, :3] = rotation
    transform[:3, 3] = data.cam_xpos[index]
    focal = 120 / math.tan(math.radians(model.cam_fovy[index]) / 2)
    intrinsics = (focal, focal, 159.5, 119.5)
    key = np.asarray((*intrinsics, *transform.ravel()), dtype="<f8")
    return {
        "camera_to_world": transform.ravel().tolist(),
        "intrinsics": list(intrinsics),
        "calibration_version": hashlib.sha256(key.tobytes()).hexdigest()[:16],
        "source": "mujoco_camera",
        "width": 320,
        "height": 240,
    }


def role_refusal():
    proof = verify_role_probe_evidence(NOMINAL)
    assert proof["available"] and proof["scope"] == "NOMINAL_PROBE_ONLY"
    report = proof["report"]
    role = report["bundle"]
    bundle = RoleModelBundle(
        RoleProviderSnapshot(**role["cloud_snapshot"]),
        role["edge_provider_id"],
        role["edge_provider_hash"],
        role["device_pipeline_hash"],
    )
    binding = RoleRuntimeBinding(
        bundle,
        RoleProviderSnapshot(**report["edge_snapshot"]),
        report["device_source_hashes"],
        report["edge_policy"],
    )
    assert binding.root == TREE and binding.bundle.digest() == report["bundle_hash"]
    assert APPLICATION_INDEX_PATH not in binding.device_source_hashes
    assert not (TREE / APPLICATION_INDEX_PATH).exists()
    return bundle.digest(), refusal(
        lambda: NativeCalibrationSource.from_application(binding),
        "native source is not anchored by the actual application",
    )


def inspect(recipe, output):
    assert Path.cwd() == TREE
    assert shutil.disk_usage(output.parent).free >= 256 * 1024**2
    with ExitStack() as locks:
        for lock in LOCKS:
            handle = locks.enter_context(lock.open("rb"))
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        a, b = [mujoco.MjModel.from_xml_path(str(path)) for path in (BASE, MARKED)]
        diff = compare_loaded(a, b, recipe["registered_optical_geoms"])
        configured_xml = [overlay(path, recipe) for path in (BASE, MARKED)]
        x, y = [mujoco.MjModel.from_xml_string(text) for text in configured_xml]
        overlay_diff = compare_loaded(x, y, recipe["registered_optical_geoms"])
        optics = [measured_optics(model) for model in (x, y)]
        assert optics[0] == optics[1] == recipe["effective_camera"]
        local_geometry = [
            matches_calibrated_gripper(model, CURRENT_GRASP_PROFILE) for model in (a, b, x, y)
        ]
        assert all(local_geometry)
        scene = read(CACHE / "b0-vector-depth-worker-admission-01/registration.json")["scene"]
        normal = SceneSpec.model_validate(scene)
        other = SceneSpec.from_parameters(normal.scene_parameters, sha(MARKED), normal.seed)
        compiler_refusal = refusal(
            lambda: pilot_worker.compile_pilot_scene(other, SimulatorConfig()),
            "pilot scene asset family differs from calibrated asset",
        )
        default_compiled, _ = pilot_worker.compile_pilot_scene(normal, SimulatorConfig())
        actual_pilot_optics = measured_optics(mujoco.MjModel.from_xml_string(default_compiled))
        assert actual_pilot_optics != optics[0]
        collection_refusal = refusal(
            lambda: native_calibration_collection._protocol(CONFIG),
            "fixed registered collection policy required",
        )
        bundle_hash, source_refusal = role_refusal()
        assert calibration_asset_sha256(CURRENT_GRASP_PROFILE) == recipe["base"]["sha256"]
        assert recipe["marked"]["sha256"] != recipe["base"]["sha256"]
    write(
        output,
        {
            "status": "DEVELOPMENT_RECIPE_VERIFIED",
            "execution_admitted": False,
            "dynamic_bounds": None,
            "recipe_sha256": hashlib.sha256(canonical(recipe) + b"\n").hexdigest(),
            "role_bundle_sha256": bundle_hash,
            "loaded_local_gripper_checks": dict(
                zip(
                    ("base", "marked", "base_overlay", "marked_overlay"),
                    local_geometry,
                    strict=True,
                )
            ),
            "original_models": diff,
            "development_overlays": overlay_diff,
            "overlay_model_sha256": [
                hashlib.sha256(text.encode()).hexdigest() for text in configured_xml
            ],
            "measured_camera": optics[0],
            "original_pilot_camera": actual_pilot_optics,
            "original_pilot_geometry_reference_sha256": sha(
                CACHE / "b0-vector-depth-worker-admission-01/registration.json"
            ),
            "original_pilot_compiler_refusal": compiler_refusal,
            "original_calibration_collection_refusal": collection_refusal,
            "original_application_source_refusal": source_refusal,
            "job": 0,
            "motion": 0,
            "render_passes": 0,
            "controller_calls": 0,
            "cloud": 0,
        },
    )


def run_negatives(recipe, output):
    results = {}
    mutations = {
        "marked_variant_path": ("marked", dict(recipe["marked"], file="other_asset.xml")),
        "alternate_marker_size": ("marker", dict(recipe["marker"], marker_size_m=0.1)),
        "controller_identity": ("controller_and_camera_sources", {}),
        "camera_changed": ("effective_camera", {}),
        "missing_original_frame": ("frame_hashes", {}),
        "new_self_signed_source_index": (
            "app_source_index",
            {"publisher": "APP_OWNED_RAW_V3_CALIBRATION"},
        ),
    }
    for name, (key, value) in mutations.items():
        results[name] = refusal(
            lambda key=key, value=value: verify_recipe(recipe | {key: value}, recipe),
            "development recipe differs from the frozen inputs",
        )
    gain = ElementTree.parse(MARKED).getroot()
    actuator = gain.find("./actuator/position[@name='left_finger_act']")
    actuator.set("kp", str(float(actuator.attrib["kp"]) + 10))
    altered_xml = ElementTree.tostring(gain, encoding="unicode")
    original = mujoco.MjModel.from_xml_path(str(BASE))
    recalculated = mujoco.MjModel.from_xml_string(altered_xml)
    results["changed_actuator_after_rehash"] = {
        "new_xml_sha256": hashlib.sha256(altered_xml.encode()).hexdigest(),
        "reason": refusal(
            lambda: compare_loaded(original, recalculated, recipe["registered_optical_geoms"]),
            "compiled model differs: left_finger_act.actuator_gainprm",
        ),
    }
    write(output, results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("freeze", "inspect", "verify"))
    parser.add_argument("--recipe", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    expected = expected_recipe()
    if args.mode == "freeze":
        write(args.out, expected)
    else:
        recipe = read(args.recipe)
        verify_recipe(recipe, expected)
        if args.mode == "inspect":
            inspect(recipe, args.out)
        else:
            run_negatives(recipe, args.out)
