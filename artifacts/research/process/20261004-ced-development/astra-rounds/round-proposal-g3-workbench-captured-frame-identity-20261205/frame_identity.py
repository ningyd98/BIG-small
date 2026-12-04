"""Identify observable color components in one sealed RGB-D acquisition."""

import argparse
import base64
import hashlib
import io
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from cloud_edge_robot_arm.vision.observations import RGBDObservation
from cloud_edge_robot_arm.vision.online_intent import _INSTRUCTIONS, _matches

SCHEMA = "research.workbench.fresh-frame-blind.v1"
MIN_COMPONENT_AREA = 8


def _component(mask, depth, valid, name):
    count, labels, stats, _ = cv2.connectedComponentsWithStats(
        mask.astype(np.uint8), connectivity=8
    )
    matches = [i for i in range(1, count) if stats[i, cv2.CC_STAT_AREA] >= MIN_COMPONENT_AREA]
    if len(matches) != 1:
        reason = "COLOR_NOT_UNIQUE" if matches else "COLOR_NOT_VISIBLE"
        return None, f"{name}_{reason}"
    index = matches[0]
    x, y, width, height, area = (int(v) for v in stats[index])
    component = labels == index
    if x == 0 or y == 0 or x + width == mask.shape[1] or y + height == mask.shape[0]:
        return None, f"{name}_TOUCHES_FRAME_EDGE"
    selected = depth[component]
    if not valid[component].all() or not (np.isfinite(selected) & (selected > 0)).all():
        return None, f"{name}_DEPTH_INCOMPLETE"
    # An interior pixel follows the newly observed component only.
    distance = cv2.distanceTransform(component.astype(np.uint8), cv2.DIST_L2, 5)
    iy, ix = np.unravel_index(distance.argmax(), component.shape)
    if name == "DESTINATION" and (
        min(width, height) < 3
        or not component[y + 1:y + height - 1, x + 1:x + width - 1].all()
    ):
        return None, "DESTINATION_RECTANGULAR_INTERIOR_UNAVAILABLE"
    return {
        "bbox_xywh": [x, y, width, height],
        "pixels": area,
        "valid_depth_pixels": int(selected.size),
        "median_optical_depth_m": float(np.median(selected)),
        "interior_pixel_xy": [int(ix), int(iy)],
    }, None


def identify(instruction, rgb, depth, valid):
    """Return measured component candidates without inferring pose or action eligibility."""
    target_color = _INSTRUCTIONS.get(instruction.strip())
    unavailable = {"status": "UNAVAILABLE", "pose_status": "UNKNOWN"}
    if target_color is None:
        return {**unavailable, "reason": "UNREGISTERED_INSTRUCTION"}
    if target_color == "green":
        return {**unavailable, "reason": "TARGET_DESTINATION_SHARE_COLOR"}
    if rgb.ndim != 3 or rgb.shape[2] != 3 or depth.shape != rgb.shape[:2] or valid.shape != depth.shape:
        raise ValueError("RGB, depth and valid mask must share the registered image dimensions")
    unique, inverse = np.unique(rgb.reshape(-1, 3), axis=0, return_inverse=True)
    measured = {}
    for name, color in (("target", target_color), ("destination", "green")):
        color_by_value = np.fromiter(
            (_matches(color, pixel / 255.0) for pixel in unique), bool, count=len(unique)
        )
        mask = color_by_value[inverse].reshape(depth.shape)
        feature, reason = _component(mask, depth, valid, name.upper())
        if reason is not None:
            return {**unavailable, "reason": reason}
        measured[name] = {"color": color, **feature}
    return {"status": "VISIBLE_COLOR_PAIR", "pose_status": "UNKNOWN", **measured}


def read_seal(path, expected_sha):
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != expected_sha:
        raise ValueError("sealed new-frame digest differs")
    package = json.loads(content)
    if set(package) != {"schema", "instruction", "acquisition_id", "observation"} or package["schema"] != SCHEMA:
        raise ValueError("unexpected source field in blind new-frame package")
    values = package["observation"]
    if set(values) != set(RGBDObservation.model_fields):
        raise ValueError("unexpected sensor field in blind new-frame package")
    observation = RGBDObservation.model_validate(values)
    if observation.source != "mujoco_camera" or not observation.calibration_version:
        raise ValueError("new frame lacks its registered optical sensor")
    with Image.open(io.BytesIO(base64.b64decode(observation.rgb_png_base64, validate=True))) as image:
        rgb = np.asarray(image.convert("RGB"))
    shape = (observation.height, observation.width)
    depth = np.frombuffer(
        base64.b64decode(observation.depth_float32_base64, validate=True), dtype="<f4"
    ).reshape(shape)
    valid = np.frombuffer(observation.valid_mask_bytes(), dtype=np.uint8).reshape(shape) != 0
    return {
        "scope": "OFFLINE_NEW_FRAME_IDENTITY_ONLY",
        "acquisition_id": package["acquisition_id"],
        "frame_id": observation.frame_id,
        "calibration_version": observation.calibration_version,
        "seal_sha256": expected_sha,
        **identify(package["instruction"], rgb, depth, valid),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seal", type=Path)
    parser.add_argument("sha256")
    args = parser.parse_args()
    print(json.dumps(read_seal(args.seal, args.sha256), sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
