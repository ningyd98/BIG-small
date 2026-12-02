"""Measure marker-predicted surface compatibility without deciding identity."""

import hashlib
import itertools
import math
import runpy
import sys
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
PARENT = HERE.parent / "round-proposal-g3-lift-post-optical-evidence-20261202"
OPTICAL = runpy.run_path(str(PARENT / "optical_probe.py"))
ARCHIVE = OPTICAL["ARCHIVE"]
read = OPTICAL["read"]
sha = OPTICAL["sha"]
write = OPTICAL["write"]
MIN_PIXELS = 8
RESIDUAL_M = 0.010
PARALLEL = 1e-12


def slab_depth(origin, ray, half):
    enter, leave = -math.inf, math.inf
    for start, direction, extent in zip(origin, ray, half, strict=True):
        if abs(direction) <= PARALLEL:
            if abs(start) > extent:
                return None
            continue
        edges = ((-extent - start) / direction, (extent - start) / direction)
        enter = max(enter, min(edges))
        leave = min(leave, max(edges))
    return float(enter) if math.isfinite(enter) and 0 < enter <= leave else None


def triangle_depth(origin, direction, half):
    if (np.abs(origin) <= half).all():
        return None
    intersections = []
    for fixed, side in itertools.product(range(3), (-1, 1)):
        varying = [i for i in range(3) if i != fixed]
        corners = []
        for a, b in ((-1, -1), (-1, 1), (1, 1), (1, -1)):
            vertex = np.zeros(3)
            vertex[fixed] = side * half[fixed]
            vertex[varying] = np.array([a, b]) * half[varying]
            corners.append(vertex)
        for a, b, c in ((0, 1, 2), (0, 2, 3)):
            arm_one, arm_two = corners[b] - corners[a], corners[c] - corners[a]
            turning = np.cross(direction, arm_two)
            determinant = np.dot(arm_one, turning)
            if abs(determinant) <= PARALLEL:
                continue
            offset = origin - corners[a]
            u = np.dot(offset, turning) / determinant
            helper = np.cross(offset, arm_one)
            v = np.dot(direction, helper) / determinant
            depth = np.dot(arm_two, helper) / determinant
            if min(u, v) >= -PARALLEL and u + v <= 1 + PARALLEL and depth > 0:
                intersections.append(float(depth))
    return min(intersections, default=None)


def predicted_depth(origin, direction, half):
    one = slab_depth(origin, direction, half)
    two = triangle_depth(origin, direction, half)
    assert (one is None) == (two is None)
    if one is not None:
        assert two is not None
        assert math.isclose(one, two, abs_tol=1e-10, rel_tol=1e-10)
    return one


def component(pixels, measured, predictions):
    residuals, rows = [], []
    for pixel, observed, expected in zip(pixels, measured, predictions, strict=True):
        residual = observed - expected if observed is not None and expected is not None else None
        if residual is not None:
            residuals.append(residual)
        rows.append([pixel, observed, expected, residual])
    compatible = sum(abs(value) <= RESIDUAL_M for value in residuals)
    return {
        "pixel_values_id_measured_expected_residual_m": rows,
        "ray_hits": sum(value is not None for value in predictions),
        "valid_residuals": len(residuals),
        "residual_m_min_median_max": (
            [min(residuals), float(np.median(residuals)), max(residuals)] if residuals else None
        ),
        "compatible_pixels": compatible,
        "surface_compatible": compatible >= MIN_PIXELS,
        "identity": "UNKNOWN",
    }


def verify_projection(projected):
    expected = read(projected.parent / "projection-fingerprint.json")
    actual = {
        path.relative_to(projected).as_posix(): sha(path)
        for path in projected.glob("**/*") if path.is_file()
    }
    assert actual == expected


def blind(projected, output):
    verify_projection(projected)
    sys.path.insert(0, str(ARCHIVE / "src"))
    from cloud_edge_robot_arm.vision.registered_objects import derive_registered_object_geometry

    from cloud_edge_robot_arm.research.native_collection_grounding import (
        collection_bootstrap_evidence,
    )
    from cloud_edge_robot_arm.vision.native_calibration import NativeGeometryRegistration
    from cloud_edge_robot_arm.vision.observations import RGBDObservation
    from cloud_edge_robot_arm.vision.tracking import OpenCVTargetTracker, _rgb

    scope = read(projected / "scope.json")
    registration = NativeGeometryRegistration(scope["geometry"])
    registration.validate_asset(ARCHIVE)
    assert registration.pose_marker.marker_id == 7
    assert registration.pose_marker.marker_size_m == 0.075
    half = np.asarray(scope["geometry"]["object_half_extent_m"])
    assert np.array_equal(half, [0.035, 0.035, 0.035])
    assert scope["geometry"]["camera"]["calibration_version"] == "f33940579c533afe"
    reference = OPTICAL["load_observation"](
        projected / scope["active_reference"], RGBDObservation
    )
    grounding = collection_bootstrap_evidence(reference, scope["geometry"])
    tracker = OpenCVTargetTracker._inspect_frozen_geometry(reference, grounding, {})
    x, y = grounding["original_pixel_target"]
    template = _rgb(reference)[y, x]
    frames = {}
    for identifier in OPTICAL["FRAMES"]:
        directory = projected / f"acquisition-{identifier}"
        obs = OPTICAL["load_observation"](directory, RGBDObservation)
        distance, saturation = OPTICAL["pixel_gates"](_rgb(obs), template)
        groups = [
            group for group in OPTICAL["pixels_by_component"](distance & saturation)
            if len(group) >= MIN_PIXELS
        ]
        _, reason = tracker._geometry(obs, tracker.target_color, target=True)
        frame = {
            "observation_sha256": obs.checksum_sha256,
            "frozen_color_reason": reason,
            "color_component_sizes": [len(group) for group in groups],
            "clock_qualification": "NO_MATCHING_ORIGINAL_EVALUATION_TIME",
            "surface_components": [],
            "identity_upgraded": False,
        }
        frames[directory.name] = frame
        if identifier == 11109:
            evaluated = datetime.fromisoformat(scope["tracker_evaluated_at"])
            assert tracker._binding_reason_at(obs, evaluated) is None
            frame["clock_qualification"] = "ORIGINAL_BINDING_PASS"
        if len(groups) < 2:
            continue
        assert reason == "color_identity_ambiguous"
        inferred = derive_registered_object_geometry(obs, registration, corner_refinement="NONE")
        frame["model_status"] = inferred.status
        frame["model_reason"] = inferred.reason
        frame["calibrated_error_bound_m"] = inferred.geometric_error_bound_m
        if inferred.status != "DERIVED":
            continue
        assert inferred.object_center_world_m is not None
        assert inferred.rotation_object_to_world is not None
        camera = np.array(obs.camera_to_world).reshape(4, 4)
        rotation = np.array(inferred.rotation_object_to_world).reshape(3, 3)
        origin = rotation.T @ (camera[:3, 3] - np.asarray(inferred.object_center_world_m))
        transform = rotation.T @ camera[:3, :3]
        fx, fy, cx, cy = obs.intrinsics
        depth = np.fromfile(directory / "depth.f32", dtype="<f4")
        valid = np.fromfile(directory / "mask.u8", dtype=np.uint8)
        assert len(depth) == len(valid) == obs.width * obs.height
        for group in groups:
            actual, predictions = [], []
            for index in group:
                v, u = divmod(index, obs.width)
                ray = transform @ np.array([(u - cx) / fx, (v - cy) / fy, 1.0])
                predictions.append(predicted_depth(origin, ray, half))
                z = float(depth[index])
                actual.append(z if valid[index] and math.isfinite(z) and z > 0 else None)
            frame["surface_components"].append(component(group, actual, predictions))
    library = next(Path(cv2.__file__).parent.glob("cv2*.so"))
    write(output, {
        "frames": frames,
        "cv2_version": cv2.__version__,
        "cv2_binary_sha256": sha(library),
        "cv2_build_sha256": hashlib.sha256(cv2.getBuildInformation().encode()).hexdigest(),
        "formal_g3_opportunities": 0,
        "shadow_residual_threshold_m": RESIDUAL_M,
        "shadow_minimum_compatible_pixels": MIN_PIXELS,
    })


if __name__ == "__main__":
    assert sys.flags.isolated and sys.dont_write_bytecode
    action = sys.argv[1]
    target = Path(sys.argv[2]).resolve()
    if action == "prepare":
        pins = read(HERE / "plan.json")["inputs_sha256"]
        assert all(sha(ROOT / name) == digest for name, digest in pins.items())
        OPTICAL["prepare"](target)
        fingerprint = {
            path.relative_to(target).as_posix(): sha(path)
            for path in target.glob("**/*") if path.is_file()
        }
        write(target.parent / "projection-fingerprint.json", fingerprint)
    else:
        assert action == "blind"
        blind(target, Path(sys.argv[3]).resolve())
