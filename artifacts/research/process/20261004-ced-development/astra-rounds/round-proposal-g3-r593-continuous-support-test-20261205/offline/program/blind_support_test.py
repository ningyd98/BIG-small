"""Conditional RGB-D clearance evidence. This program has zero control privileges."""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path
import re

import numpy as np

from cloud_edge_robot_arm.vision.pose_markers import PoseMarkerRegistration, detect_pose_marker

from support_geometry import (
    digest,
    evaluate_pixels,
    load,
    pose_from_marker,
    read_observation,
    save,
)

_CAMERA_FIELDS = (
    "calibration_version",
    "camera_to_world",
    "height",
    "intrinsics",
    "source",
    "width",
)


def evaluate(scenario, root, calibration, rule):
    token = scenario["id"]
    if not re.fullmatch(r"case-[0-9]{2}", token):
        raise ValueError("invalid blind case id")
    obs = read_observation(root / token, scenario["hashes"])
    result = {"id": token, "verdict": "UNKNOWN", "observations": []}
    expected = calibration["setup"]
    measured = obs.model_dump(mode="json")
    if any(measured[key] != expected["camera"][key] for key in _CAMERA_FIELDS):
        return dict(result, reason="CAMERA_OUTSIDE_REGISTERED_DOMAIN")
    evaluated = datetime.fromisoformat(scenario["evaluation_at"])
    age = (evaluated - obs.captured_at).total_seconds()
    if not 0 <= age <= rule["max_age_s"]:
        return dict(result, reason="OUTSIDE_FROZEN_FRAME_TIME")
    estimate = detect_pose_marker(obs, PoseMarkerRegistration(**expected["marker"]))
    if estimate.status != "OBSERVED":
        return dict(result, reason="REGISTERED_MARKER_UNKNOWN", marker_rejection=estimate.reason)
    center, rotation = pose_from_marker(estimate, np.asarray(expected["marker_in_object_m"]))
    height, width = obs.height, obs.width
    depth = np.asarray(obs.depth_values()).reshape(height, width)
    valid = np.frombuffer(obs.valid_mask_bytes(), dtype=np.uint8).reshape(height, width) != 0
    empirical = calibration["empirical_maxima"]
    for scale in rule["empirical_scales"]:
        measured = evaluate_pixels(
            height=height,
            width=width,
            intrinsics=obs.intrinsics,
            camera=np.asarray(obs.camera_to_world).reshape(4, 4),
            center=center,
            rotation=rotation,
            half=np.asarray(expected["object_half_extent_m"]),
            depth=depth,
            valid=valid,
            translation_error_m=scale * empirical["center_m"],
            rotation_error_rad=scale * empirical["rotation_rad"],
            depth_error_m=scale * empirical["interior_depth_max_m"],
            foreground_separation_m=rule["diagnostic_separation_m"],
        )
        result["observations"].append(dict(scale=scale, **measured))
    return dict(
        result,
        reason="UNCERTIFIED_ERROR_BOUNDS_AND_UNRESOLVED_BOUNDARY",
        marker="OBSERVED",
        pose_has_hard_bound=estimate.geometric_error_bound_m is not None,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--bounds", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    document = load(args.manifest)
    calibration = load(args.bounds)
    if calibration.get("hard_bound") is not None:
        raise ValueError("this diagnostic only accepts uncertified sensitivity estimates")
    if set(document) != {"cases", "rule"} or document["rule"] != dict(
        empirical_scales=[1.0, 2.0, 4.0],
        diagnostic_separation_m=0.01,
        max_age_s=5.0,
        formal_bound_required=True,
    ):
        raise ValueError("blind diagnostic scope changed")
    save(
        args.out,
        dict(
            manifest_sha256=digest(args.manifest.read_bytes()),
            bounds_sha256=digest(args.bounds.read_bytes()),
            mode="CONDITIONAL_SUPPORT_ONLY",
            rows=[
                evaluate(case, args.manifest.parent, calibration, document["rule"])
                for case in document["cases"]
            ],
            qualified_groups=0,
        ),
    )


if __name__ == "__main__":
    main()
