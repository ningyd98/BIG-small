"""Fit development residuals by whole physical lineage; never certify a hard bound."""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import cv2
import numpy as np

from cloud_edge_robot_arm.vision.observations import RGBDObservation
from cloud_edge_robot_arm.vision.pose_markers import PoseMarkerRegistration, detect_pose_marker

from support_geometry import (
    angle_error,
    digest,
    load,
    pose_from_marker,
    ray_box,
    rays,
    read_observation,
    save,
)


def _rows(path):
    import json

    with path.open() as stream:
        return [json.loads(line) for line in stream]


def summary(values):
    x = np.asarray(values)
    return dict(max=float(x.max()), median=float(np.median(x)), p95=float(np.percentile(x, 95)))


def fit(record, setup):
    root = Path(record["root"])
    ledger = root / "session"
    registration = load(root / "registration.json")
    assert digest((root / "registration.json").read_bytes()) == record["registration_sha256"]
    for filename in ("physics.jsonl", "frames.jsonl"):
        assert digest((ledger / filename).read_bytes()) == record[filename]
    assert registration["camera"] == setup["camera"] and registration["marker"] == setup["marker"]
    states = {row["physics_step"]: row for row in _rows(ledger / "physics.jsonl")}
    marker = PoseMarkerRegistration(**registration["marker"])
    offset = np.array(setup["marker_in_object_m"])
    half = np.array(setup["object_half_extent_m"])
    camera = np.array(registration["camera"]["camera_to_world"]).reshape(4, 4)
    intrinsics = registration["camera"]["intrinsics"]
    dimensions = registration["camera"]["height"], registration["camera"]["width"]
    ray = rays(*dimensions, intrinsics, camera)
    errors = []
    for row in _rows(ledger / "frames.jsonl"):
        step = row["step"]
        truth = states[step]
        if record["mode"] == "motion":
            blind = ledger / "blind" / f"{step:04d}"
            assert truth["state_sha256"] == row["state_sha256"]
            assert len(set(row["pass_state_sha256"])) == 1
            obs = read_observation(blind, row["files_sha256"])
            assert obs.checksum_sha256 == row["checksum_sha256"]
        else:
            raw = (ledger / row["observation_file"]).read_bytes()
            assert digest(raw) == row["sha256"]
            obs = RGBDObservation.model_validate_json(raw)
            assert obs.checksum_sha256 == row["frame_checksum"]
        assert obs.episode_id == truth["episode_id"]
        assert obs.calibration_version == setup["camera"]["calibration_version"]
        assert math.isclose(obs.sim_time_s, truth["sim_time_s"], abs_tol=1e-9)
        estimate = detect_pose_marker(obs, marker)
        if estimate.status != "OBSERVED":
            errors.append(dict(step=step, unknown=estimate.reason))
            continue

        estimated_center, estimated_axes = pose_from_marker(estimate, offset)
        true_center = np.asarray(truth["object_geom_position_m"])
        true_axes = np.asarray(truth["object_geom_rotation_row_major"]).reshape(3, 3)
        hit, expected, _ = ray_box(camera[:3, 3], ray, true_center, true_axes, half)
        interior = cv2.erode(hit.astype(np.uint8), np.ones((3, 3), dtype=np.uint8)).astype(bool)
        actual = np.asarray(obs.depth_values()).reshape(dimensions)
        valid = np.frombuffer(obs.valid_mask_bytes(), dtype=np.uint8).reshape(dimensions) != 0
        assert int(interior.sum()) > 20 and valid[interior].all()
        residual = np.abs((actual - expected)[interior])
        # Evaluate projected corners against the actual four optical observations.
        half_marker = marker.marker_size_m / 2
        local_corners = np.array(
            [
                [-half_marker, half_marker, 0],
                [half_marker, half_marker, 0],
                [half_marker, -half_marker, 0],
                [-half_marker, -half_marker, 0],
            ]
        )
        ideal_world = true_center + (local_corners + offset) @ true_axes.T
        ideal_camera = (ideal_world - camera[:3, 3]) @ camera[:3, :3]
        fx, fy, cx, cy = intrinsics
        ideal = ideal_camera[:, :2] / ideal_camera[:, 2:] * [fx, fy] + [cx, cy]
        errors.append(
            dict(
                step=step,
                center_m=float(np.linalg.norm(estimated_center - true_center)),
                rotation_rad=angle_error(estimated_axes, true_axes),
                interior_depth_max_m=float(residual.max()),
                corner_error_max_px=float(
                    np.max(np.linalg.norm(ideal - estimate.ordered_corners_px, axis=1))
                ),
            )
        )

    observed = [row for row in errors if "unknown" not in row]
    return {
        "series": record["label"],
        "scope": registration["scope"],
        "ancestor": record["ancestor"],
        "renderer": record["renderer"],
        "count": len(errors),
        "observed": len(observed),
        "statistics": {
            name: summary([row[name] for row in observed])
            for name in ("center_m", "rotation_rad", "interior_depth_max_m", "corner_error_max_px")
        },
        "sample_residuals": errors,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    data = load(args.manifest)
    completed = [fit(item, data["setup"]) for item in data["fit_series"]]
    samples = sum(row["count"] for row in completed)
    maxima = {
        name: max(item["statistics"][name]["max"] for item in completed)
        for name in completed[0]["statistics"]
    }
    result = dict(
        scope="DEVELOPMENT_SENSITIVITY_ONLY",
        manifest_sha256=digest(args.manifest.read_bytes()),
        setup=data["setup"],
        frame_count=samples,
        geometry_ancestor_count=len({item["ancestor"] for item in completed}),
        independent_qualification_groups=0,
        empirical_maxima=maxima,
        series=completed,
        out_of_domain_series=data["excluded_series"],
        hard_bound=None,
        hard_bound_reasons=[
            "camera_raw_metric_noise_has_unbounded_gaussian_support",
            "no_independent_pose_or_alignment_hard_bound",
            "shared_geometry_ancestor_and_uncovered_yaw_and_occluders",
        ],
    )
    save(args.out, result)


if __name__ == "__main__":
    main()
