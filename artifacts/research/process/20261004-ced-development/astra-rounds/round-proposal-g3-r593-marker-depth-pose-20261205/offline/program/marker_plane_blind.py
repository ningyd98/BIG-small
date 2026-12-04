"""Replay the existing marker and isolate optical depth and normal on fixed rays."""

from __future__ import annotations

import argparse
import math
import re
from datetime import datetime
from pathlib import Path
from statistics import NormalDist

import cv2
import numpy as np

from cloud_edge_robot_arm.vision.pose_markers import PoseMarkerRegistration, detect_pose_marker
from support_geometry import digest, footprint_area, load, pose_from_marker, projected_box
from support_geometry import ray_box, rays, read_observation, save


ALPHA = 0.01
FAMILY_PIXELS = 9 * 320 * 240
ROI_INSET_PX = 2
MIN_SAMPLES = 16
SEPARATIONS_M = (0.01, 0.02)
SCALES = (1.0, 2.0, 4.0)
CAMERA_FIELDS = ("calibration_version", "camera_to_world", "height", "intrinsics", "source", "width")
EPS = 1e-9


class UnresolvedPlane(ValueError):
    """A conditional estimate cannot be constructed for this input."""


def marker_pixels(corners, depth, valid):
    """Registered RGB quadrilateral only. Do not use depth to choose the ROI."""
    yy, xx = np.indices(depth.shape)
    image_points = np.stack((xx, yy), axis=-1)
    distance = []
    for a, b in zip(corners, np.roll(corners, -1, axis=0), strict=True):
        edge = b - a
        if np.linalg.norm(edge) <= EPS:
            raise UnresolvedPlane("degenerate_marker_edges")
        delta = image_points - a
        distance.append((edge[0] * delta[..., 1] - edge[1] * delta[..., 0]) / np.linalg.norm(edge))
    signed = np.stack(distance)
    roi = np.all(signed >= ROI_INSET_PX, axis=0) | np.all(signed <= -ROI_INSET_PX, axis=0)
    usable = roi & valid & np.isfinite(depth) & (depth > 0)
    split = (xx + yy) % 2 == 0
    return usable & split, usable & ~split, int(roi.sum()), int((roi & ~usable).sum())


def inverse_depth_design(rays_cam, anchor, pixel_scale):
    ones = np.ones_like(rays_cam[..., :1])
    return np.concatenate(((rays_cam[..., :2] - anchor[:2]) / pixel_scale, ones), axis=-1)


def inverse_intervals(depth, tolerance):
    if np.any(depth <= tolerance):
        raise UnresolvedPlane("depth_interval_touches_camera")
    return 1 / (depth + tolerance), 1 / (depth - tolerance)


class ConditionalPlane:
    """Bound linear functionals of the inverse-depth plane using a 3-D LP."""

    def __init__(self, design, depth, all_design, all_depth, tolerance):
        if len(design) < MIN_SAMPLES or len(all_design) - len(design) < MIN_SAMPLES:
            raise UnresolvedPlane("insufficient_fit_or_holdout")
        if any(np.ptp(data[:, axis]) <= EPS for data in (design, all_design[len(design):])
               for axis in (0, 1)) or np.linalg.matrix_rank(design) != 3:
            raise UnresolvedPlane("degenerate_marker_samples")
        weight = (depth / float(np.median(depth))) ** 2
        self.estimate = np.linalg.lstsq(design * weight[:, None], weight / depth, rcond=None)[0]
        low, high = inverse_intervals(depth, tolerance)
        pinv = np.linalg.pinv(design)
        lower = np.maximum(pinv, 0) @ low + np.minimum(pinv, 0) @ high
        # Any feasible coefficients are also the pseudoinverse of their sampled values.
        self.origin = lower - EPS
        self.constraints = self._constraints(design, low, high)
        self._maximum(np.ones(3), self.constraints)
        hold_lo, hold_hi = inverse_intervals(all_depth, tolerance)
        held_check = self._constraints(all_design, hold_lo, hold_hi)
        self._maximum(np.ones(3), held_check)

    def _constraints(self, design, low, high):
        prior = design @ self.origin
        return np.vstack((np.column_stack((design, high - prior)),
                          np.column_stack((-design, prior - low))))

    def _maximum(self, objective, constraints):
        code, solution = cv2.solveLP(np.asarray(objective, dtype=float)[None, :], constraints, constr_eps=EPS)
        if code not in (cv2.SOLVELP_SINGLE, cv2.SOLVELP_MULTI) or solution is None:
            raise UnresolvedPlane("conditional_lp_empty_or_unbounded")
        change = solution.ravel()
        if np.any(change < -EPS) or np.max(constraints[:, :3] @ change - constraints[:, 3]) > 20 * EPS:
            raise UnresolvedPlane("conditional_lp_numeric_residual")
        return float(objective @ (self.origin + change)) + 20 * EPS

    def interval(self, objective):
        low = -self._maximum(-objective, self.constraints)
        high = self._maximum(objective, self.constraints)
        if low > high:
            raise UnresolvedPlane("conditional_lp_reversed_interval")
        return low, high


def axis_with_yaw(normal, yaw):
    if abs(normal[2]) <= EPS:
        raise UnresolvedPlane("marker_normal_near_horizontal")
    horizontal = np.array([math.cos(yaw), math.sin(yaw)])
    x_axis = np.r_[horizontal, -(normal[:2] @ horizontal) / normal[2]]
    x_axis /= np.linalg.norm(x_axis)
    return np.column_stack((x_axis, np.cross(normal, x_axis), normal))


def largest_absolute(interval):
    return np.maximum(np.abs(interval[:, 0]), np.abs(interval[:, 1]))


def mul_bounds(left, right):
    products = np.multiply.outer(left, right)
    return float(products.min()), float(products.max())


def quotient(left, right):
    if right[0] <= 0 <= right[1]:
        raise UnresolvedPlane("projection_crosses_camera_plane")
    return mul_bounds(left, (1 / right[1], 1 / right[0]))


def top_depth_from_anchor(ray, anchor, center_depth, normal_cam, rotation_error, offset):
    """Translate one marker-plane depth while retaining the original normal cone."""
    normal_delta = 2 * math.sin(rotation_error / 2)
    rx = anchor - ray
    numerator_error = normal_delta * float(np.linalg.norm(rx))
    denominator_error = normal_delta * float(np.linalg.norm(ray))
    numerator = float(normal_cam @ rx)
    denominator = float(normal_cam @ ray)
    denom = (denominator - denominator_error, denominator + denominator_error)
    ratio_low, ratio_high = quotient((numerator - numerator_error, numerator + numerator_error), denom)
    ray_low, ray_high = mul_bounds(center_depth, (1 + ratio_low, 1 + ratio_high))
    offset_low, offset_high = quotient((offset, offset), denom)
    return ray_low + offset_low, ray_high + offset_high


def fixed_support(obs, center, rotation, half, lateral_margin):
    """Use the same full-coverage ray set in all three diagnostic branches."""
    height, width = obs.height, obs.width
    camera = np.array(obs.camera_to_world).reshape(4, 4)
    ray = rays(height, width, obs.intrinsics, camera)
    outer, inner = half + lateral_margin, half - lateral_margin
    outer_poly = projected_box(center, rotation, outer, camera, obs.intrinsics)
    possible = footprint_area(outer_poly, height, width) > EPS
    outer_hit, entry, exit_ = ray_box(camera[:3, 3], ray, center, rotation, outer)
    if np.any(inner <= 0):
        return np.zeros_like(possible), possible, entry, exit_
    inner_poly = projected_box(center, rotation, inner, camera, obs.intrinsics)
    inner_hit, inner_entry, _ = ray_box(camera[:3, 3], ray, center, rotation, inner)
    core = (
        (footprint_area(inner_poly, height, width) >= 1 - EPS)
        & inner_hit & outer_hit
    )
    return core, possible, entry, np.minimum(inner_entry, exit_)


def summary(interval, observed, usable, noise):
    if not len(interval):
        return {"maximum_width_m": None, "median_width_m": None, "definite_foreground": [],
                "definite_background": [], "separated_possible": [[], []]}
    if np.any(interval[:, 0] > interval[:, 1]):
        raise UnresolvedPlane("top_depth_interval_reversed")
    widths = interval[:, 1] - interval[:, 0]
    return dict(
        maximum_width_m=float(widths.max()),
        median_width_m=float(np.median(widths)),
        definite_foreground=np.flatnonzero(usable & (observed + noise < interval[:, 0] - EPS)).tolist(),
        definite_background=np.flatnonzero(usable & (observed - noise > interval[:, 1] + EPS)).tolist(),
        separated_possible=[
            np.flatnonzero(~usable | (observed - noise <= interval[:, 1] - distance + EPS)).tolist()
            for distance in SEPARATIONS_M
        ],
    )


def summarize_patch(corners, depth):
    rows = []
    for x, y in (*corners, corners.mean(axis=0)):
        u, v = round(float(x)), round(float(y))
        patch = depth[v - 1:v + 2, u - 1:u + 2]
        rows.append([float(np.min(patch)), float(np.median(patch)), float(np.max(patch))])
    return rows


def fit_branch(obs, estimate, depth, valid, geometry, camera, ray_cam, noise):
    corners = np.asarray(estimate.ordered_corners_px)
    fx, fy, cx, cy = obs.intrinsics
    u, v = corners.mean(axis=0)
    anchor = np.array([(u - cx) / fx, (v - cy) / fy, 1.0])
    scale = np.array([np.ptp(corners[:, 0]) / fx, np.ptp(corners[:, 1]) / fy])
    design = inverse_depth_design(ray_cam, anchor, scale)
    fit, held, roi_size, bad = marker_pixels(corners, depth, valid)
    all_design = np.concatenate((design[fit], design[held]))
    all_depth = np.concatenate((depth[fit], depth[held]))
    model = ConditionalPlane(design[fit], depth[fit], all_design, all_depth, noise)
    # Convert from anchor-relative inverse-depth coefficients to camera units.
    basis = np.eye(3)
    basis[0, 0], basis[1, 1] = 1 / scale
    basis[2, :2] = -anchor[:2] / scale
    p = basis @ model.estimate
    projection = design @ model.estimate
    if np.any(projection[fit | held] <= EPS) or model.estimate[2] <= EPS:
        raise UnresolvedPlane("inverse_depth_not_positive")
    cam_basis = camera[:3, :3]
    origin = camera[:3, 3]
    offset = np.asarray(geometry["marker_in_object_m"])
    base_center, base_rotation = pose_from_marker(estimate, offset)
    base_normal = base_rotation[:, 2]
    orientation = 1 if (cam_basis @ p) @ base_normal > 0 else -1
    normal = orientation * (cam_basis @ p) / np.linalg.norm(p)
    axes = axis_with_yaw(normal, estimate.yaw_world_rad)
    marker_center = origin + cam_basis @ (anchor / model.estimate[2])
    depth_center = marker_center - base_rotation @ offset
    full_center = marker_center - axes @ offset
    lower, upper = model.interval(np.array([0.0, 0.0, 1.0]))
    if lower <= 0:
        raise UnresolvedPlane("anchor_interval_crosses_camera")
    anchor_interval = (1 / upper, 1 / lower)
    bounds_p = np.array([model.interval(row) for row in basis])
    min_abs_p = np.where(bounds_p[:, 0] * bounds_p[:, 1] <= 0, 0, np.min(np.abs(bounds_p), axis=1))
    p_low, p_high = float(np.linalg.norm(min_abs_p)), float(np.linalg.norm(largest_absolute(bounds_p)))
    plane_shift = float(geometry["object_half_extent_m"][2]) - offset[2]
    shift = sorted((1 + plane_shift * orientation * p_low, 1 + plane_shift * orientation * p_high))
    if shift[0] <= 0:
        raise UnresolvedPlane("top_plane_shift_crosses_camera")
    hold_residual = depth[held] - 1 / projection[held]
    optical_center = (np.asarray(estimate.marker_center_world_m) - origin) @ cam_basis
    measurements = dict(
        fit_count=int(fit.sum()), holdout_count=int(held.sum()), roi_pixels=roi_size,
        roi_invalid_pixels=bad, patch_min_median_max_m=summarize_patch(corners, depth),
        marker_anchor_depth_baseline_m=float(optical_center[2]),
        marker_anchor_depth_fitted_m=float(1 / model.estimate[2]),
        marker_anchor_depth_interval_m=anchor_interval,
        holdout_residual_min_m=float(hold_residual.min()),
        holdout_residual_max_m=float(hold_residual.max()),
        holdout_residual_rmse_m=float(np.sqrt(np.mean(hold_residual**2))),
        baseline_center_m=base_center.tolist(), baseline_axes=base_rotation.tolist(),
        depth_only_center_m=depth_center.tolist(), full_center_m=full_center.tolist(),
        full_axes=axes.tolist(), normal_camera=normal @ cam_basis,
    )
    measurements["normal_camera"] = measurements["normal_camera"].tolist()
    return model, anchor, design, shift, plane_shift, anchor_interval, measurements


def evaluate(case, folder, calibration, radius):
    if re.fullmatch(r"case-[0-9]{2}", case["id"]) is None:
        raise ValueError("malformed blind case")
    obs = read_observation(folder / case["id"], case["hashes"])
    setup = calibration["setup"]
    record = obs.model_dump(mode="json")
    result = {"id": case["id"], "verdict": "UNKNOWN"}
    if any(record[key] != setup["camera"][key] for key in CAMERA_FIELDS):
        return dict(result, reason="CAMERA_OUTSIDE_REGISTERED_DOMAIN")
    age = (datetime.fromisoformat(case["evaluation_at"]) - obs.captured_at).total_seconds()
    if not 0 <= age <= 5.0:
        return dict(result, reason="OUTSIDE_FROZEN_FRAME_TIME")
    estimate = detect_pose_marker(obs, PoseMarkerRegistration(**setup["marker"]))
    if estimate.status != "OBSERVED":
        return dict(result, reason="REGISTERED_MARKER_UNKNOWN", detector_reason=estimate.reason)

    camera = np.array(obs.camera_to_world).reshape(4, 4)
    width, height = obs.width, obs.height
    depth = np.asarray(obs.depth_values()).reshape(height, width)
    valid = np.frombuffer(obs.valid_mask_bytes(), np.uint8).reshape(height, width) > 0
    valid &= np.isfinite(depth) & (depth > 0)
    ray_cam = rays(height, width, obs.intrinsics, camera) @ camera[:3, :3]
    half = np.asarray(setup["object_half_extent_m"])
    prior = calibration["empirical_maxima"]
    center, rotation = pose_from_marker(estimate, np.asarray(setup["marker_in_object_m"]))

    try:
        model, anchor, design, shift, plane_shift, anchor_range, measurements = fit_branch(
            obs, estimate, depth, valid, setup, camera, ray_cam, radius,
        )
        scales = []
        for scale in SCALES:
            angle = prior["rotation_rad"] * scale
            margin = scale * prior["center_m"] + 2 * math.sin(angle / 2) * np.linalg.norm(half) + EPS
            core, possible, base_lo, base_hi = fixed_support(obs, center, rotation, half, margin)
            values = depth[core]
            usable = valid[core]
            coords = np.argwhere(core)
            full = []
            depth_only = []
            for ray, vector in zip(ray_cam[core], design[core], strict=True):
                plane_lo, plane_hi = model.interval(vector)
                if plane_lo <= 0:
                    raise UnresolvedPlane("core_ray_crosses_marker_plane")
                full.append((shift[0] / plane_hi, shift[1] / plane_lo))
                depth_only.append(top_depth_from_anchor(
                    ray, anchor, anchor_range, rotation[:, 2] @ camera[:3, :3], angle, plane_shift,
                ))
            modes = {
                "baseline": np.column_stack((base_lo[core], base_hi[core])),
                "depth_only": np.array(depth_only).reshape(-1, 2),
                "depth_and_normal": np.array(full).reshape(-1, 2),
            }
            scales.append(dict(
                scale=scale, core_yx=coords.tolist(), possible_boundary_pixels=int((possible & ~core).sum()),
                modes={name: summary(interval, values, usable, radius) for name, interval in modes.items()},
                depth_intervals_m={name: interval.tolist() for name, interval in modes.items()},
            ))
    except UnresolvedPlane as failure:
        return dict(result, reason=str(failure))

    return dict(result, reason="NO_AUTHORIZED_SYSTEM_OR_EDGE_ERROR_BOUND", measurements=measurements, scales=scales)


def main():
    cv2.setNumThreads(1)
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--bounds", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    manifest = load(args.manifest)
    bounds = load(args.bounds)
    if len(manifest["cases"]) != 9 or bounds.get("hard_bound") is not None:
        raise ValueError("changed diagnostic input scope")
    sigma = bounds["setup"]["nominal_gaussian_sd_m"]
    if sigma != 0.001:
        raise ValueError("unregistered depth noise model")
    radius = sigma * NormalDist().inv_cdf(1 - ALPHA / (2 * FAMILY_PIXELS))
    save(args.out, dict(
        scope="RETROSPECTIVE_CONDITIONAL_CAMERA_MODEL",
        manifest_sha256=digest(args.manifest.read_bytes()),
        bounds_sha256=digest(args.bounds.read_bytes()),
        depth_random_noise_radius_m=radius, conditional_family_alpha=ALPHA,
        missing_systematic_error_bound=True, conditions={"core": "unchanged_empirical_lateral_support"},
        rows=[evaluate(case, args.manifest.parent, bounds, radius) for case in manifest["cases"]],
    ))


if __name__ == "__main__":
    main()
