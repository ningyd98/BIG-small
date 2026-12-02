"""Exercise synthetic surface and camera-binding controls around a frozen marker frame."""

import base64
import io
import runpy
import sys
from datetime import timedelta
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
RUNNER = runpy.run_path(str(HERE / "read_fragment_depth.py"))
OPTICAL = RUNNER["OPTICAL"]
ARCHIVE = RUNNER["ARCHIVE"]
predict = RUNNER["predicted_depth"]
component = RUNNER["component"]


def surface_controls():
    unit = np.array([0.0, 0.0, 1.0])
    half = np.array([0.035, 0.035, 0.035])
    origin = np.array([0.0, 0.0, -1.0])
    assert predict(origin, unit, half) == 0.965
    assert predict(np.array([0.035, 0.0, -1.0]), unit, half) == 0.965
    assert predict(np.array([0.10, 0.0, -1.0]), unit, half) is None
    assert predict(origin, -unit, half) is None
    assert predict(origin, np.array([0.024, 0.011, 1.0]), half) == 0.965
    indices = list(range(9))
    expected = [0.965] * 9
    matching = component(indices, expected, expected)
    matching_foreign = component(indices, expected.copy(), expected)
    assert matching == matching_foreign
    assert matching["surface_compatible"] and matching["identity"] == "UNKNOWN"
    front = component(indices, [0.92] * 9, expected)
    mixed = component(indices, [0.92] + expected[1:], expected)
    missing = component(indices, [None] * 9, expected)
    outside = component(indices, expected, [None] * 9)
    assert not front["surface_compatible"] and front["compatible_pixels"] == 0
    assert mixed["compatible_pixels"] == 8 and mixed["identity"] == "UNKNOWN"
    assert not missing["surface_compatible"] and missing["valid_residuals"] == 0
    assert not outside["surface_compatible"] and outside["ray_hits"] == 0
    return {
        "coincident_surface_and_foreign_input_equal": matching == matching_foreign,
        "same_depth_identity": matching["identity"],
        "foreground_compatible_pixels": front["compatible_pixels"],
        "mixed_compatible_pixels": mixed["compatible_pixels"],
        "missing_valid_residuals": missing["valid_residuals"],
        "outside_ray_hits": outside["ray_hits"],
    }


def marker_controls(projected):
    sys.path.insert(0, str(ARCHIVE / "src"))
    from cloud_edge_robot_arm.vision.registered_objects import derive_registered_object_geometry

    from cloud_edge_robot_arm.research.native_collection_grounding import (
        collection_bootstrap_evidence,
    )
    from cloud_edge_robot_arm.vision.native_calibration import NativeGeometryRegistration
    from cloud_edge_robot_arm.vision.observations import RGBDObservation
    from cloud_edge_robot_arm.vision.tracking import OpenCVTargetTracker, _rgb

    scope = OPTICAL["read"](projected / "scope.json")
    registration = NativeGeometryRegistration(scope["geometry"])
    original = OPTICAL["load_observation"](projected / "acquisition-11109", RGBDObservation)
    reference = OPTICAL["load_observation"](
        projected / scope["active_reference"], RGBDObservation
    )
    grounding = collection_bootstrap_evidence(reference, scope["geometry"])
    tracker = OpenCVTargetTracker._inspect_frozen_geometry(reference, grounding, {})
    x, y = grounding["original_pixel_target"]
    template = _rgb(reference)[y, x]

    def change(**values):
        return RGBDObservation.model_validate(
            original.model_dump() | {"checksum_sha256": ""} | values
        )

    def rgb_payload(rgb):
        stream = io.BytesIO()
        Image.fromarray(rgb).save(stream, format="PNG")
        return base64.b64encode(stream.getvalue()).decode("ascii")

    augmented = _rgb(original).copy()
    augmented[20:23, 20:23] = template
    with_foreign = change(rgb_png_base64=rgb_payload(augmented))
    measured = derive_registered_object_geometry(with_foreign, registration)
    assert measured.status == "DERIVED" and measured.marker_estimate is not None
    assert measured.marker_estimate.observed_marker_ids == (7,)
    color, intensity = OPTICAL["pixel_gates"](augmented, template)
    component_ids = [
        group for group in OPTICAL["pixels_by_component"](color & intensity)
        if len(group) >= 8
    ]
    assert len(component_ids) == 3
    added = [row * original.width + col for row in range(20, 23) for col in range(20, 23)]
    assert added in component_ids
    camera = np.array(original.camera_to_world).reshape(4, 4)
    rotation = np.array(measured.rotation_object_to_world).reshape(3, 3)
    origin = rotation.T @ (camera[:3, 3] - np.asarray(measured.object_center_world_m))
    transform = rotation.T @ camera[:3, :3]
    fx, fy, cx, cy = original.intrinsics
    for index in added:
        v, u = divmod(index, original.width)
        ray = transform @ np.array([(u - cx) / fx, (v - cy) / fy, 1.0])
        assert predict(origin, ray, np.array([0.035, 0.035, 0.035])) is None
    wrong_camera = derive_registered_object_geometry(
        change(calibration_version="unregistered"), registration
    )
    assert wrong_camera.reason == "registered_camera_mismatch"
    stale = tracker._binding_reason_at(original, original.captured_at + timedelta(seconds=61))
    assert stale is not None

    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    reasons = {}
    for label, markers in (("wrong", (8,)), ("multiple", (7, 8))):
        canvas = np.full((original.height, original.width, 3), 255, dtype=np.uint8)
        for index, marker_id in enumerate(markers):
            left = 30 + 120 * index
            marker = cv2.aruco.generateImageMarker(dictionary, marker_id, 72)
            canvas[50:122, left:left + 72] = marker[:, :, None]
        result = derive_registered_object_geometry(
            change(rgb_png_base64=rgb_payload(canvas)), registration
        )
        assert result.reason == "foreign_or_ambiguous_marker"
        assert result.marker_estimate is not None
        assert set(result.marker_estimate.observed_marker_ids) == set(markers)
        reasons[label] = result.reason
    return {
        "foreign_component_pixels": len(added),
        "true_marker_still_identified": True,
        "foreign_component_ray_hits": 0,
        "camera_rejection_reason": wrong_camera.reason,
        "stale_rejection_reason": stale,
        "wrong_and_multiple_marker_reasons": reasons,
    }


if __name__ == "__main__":
    projected, output = map(Path, sys.argv[1:])
    RUNNER["verify_projection"](projected)
    OPTICAL["write"](output, {
        "surface": surface_controls(),
        "marker": marker_controls(projected),
        "evidence": "SOFTWARE_CONTROLS",
        "formal_g3_opportunities": 0,
    })
