"""Conservative support diagnostics on detached RGB-D, with no execution authority."""

from __future__ import annotations

import base64
import hashlib
import itertools
import json
import math
from pathlib import Path

import numpy as np

from cloud_edge_robot_arm.vision.observations import RGBDObservation

_EPS = 1e-9


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load(path: Path):
    return json.loads(path.read_bytes())


def save(path: Path, value) -> None:
    with path.open("x") as stream:
        json.dump(value, stream, sort_keys=True, allow_nan=False, indent=2)
        stream.write("\n")


def read_observation(directory: Path, expected: dict[str, str]) -> RGBDObservation:
    sources = {}
    for filename in ("observation.json", "rgb.png", "depth.f32", "mask.u8"):
        path = directory / filename
        if path.is_symlink():
            raise ValueError("blind input cannot be a symlink")
        content = path.read_bytes()
        if digest(content) != expected[filename]:
            raise ValueError("frame original hash changed: " + filename)
        sources[filename] = content
    metadata = json.loads(sources["observation.json"])
    data = {key: metadata[key] for key in RGBDObservation.model_fields if key in metadata}
    data.update(
        rgb_png_base64=base64.b64encode(sources["rgb.png"]).decode(),
        depth_float32_base64=base64.b64encode(sources["depth.f32"]).decode(),
        valid_mask_base64=base64.b64encode(sources["mask.u8"]).decode(),
    )
    return RGBDObservation.model_validate(data)


def angle_error(first: np.ndarray, second: np.ndarray) -> float:
    relative = first.T @ second
    return math.acos(float(np.clip((np.trace(relative) - 1) / 2, -1, 1)))


def pose_from_marker(estimate, marker_in_object: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    axes = np.asarray(estimate.rotation_marker_to_world).reshape(3, 3)
    center = np.asarray(estimate.marker_center_world_m) - axes @ marker_in_object
    return center, axes


def rays(height: int, width: int, intrinsics: tuple, camera: np.ndarray):
    yy, xx = np.indices((height, width), dtype=float)
    fx, fy, cx, cy = intrinsics
    camera_axes = np.stack([(xx - cx) / fx, (yy - cy) / fy, np.ones_like(xx)], axis=-1)
    return camera_axes @ camera[:3, :3].T


def ray_box(
    origin: np.ndarray,
    direction: np.ndarray,
    center: np.ndarray,
    rotation: np.ndarray,
    half: np.ndarray,
):
    """Exact center-ray slab intersection in optical z parameterization."""
    eye = (origin - center) @ rotation
    slope = direction @ rotation
    parallel = np.abs(slope) < _EPS
    possible = ~np.any(parallel & (np.abs(eye) > half + _EPS), axis=-1)
    safe = np.where(parallel, 1, slope)
    early = (-half - eye) / safe
    late = (half - eye) / safe
    start = np.max(np.where(parallel, -np.inf, np.minimum(early, late)), axis=-1)
    stop = np.min(np.where(parallel, np.inf, np.maximum(early, late)), axis=-1)
    possible &= (stop >= start) & (stop > 0)
    return possible, np.maximum(start, 0), stop


def _convex(points: np.ndarray) -> np.ndarray:
    ordered = sorted({tuple(row) for row in points.tolist()})

    def chain(rows):
        result = []
        for point in rows:
            while len(result) >= 2:
                a, b = result[-2:]
                turn = (b[0] - a[0]) * (point[1] - a[1]) - (b[1] - a[1]) * (point[0] - a[0])
                if turn > 0:
                    break
                result.pop()
            result.append(point)
        return result

    return np.asarray(chain(ordered)[:-1] + chain(reversed(ordered))[:-1])


def projected_box(
    center: np.ndarray,
    rotation: np.ndarray,
    half: np.ndarray,
    camera: np.ndarray,
    intrinsics: tuple,
) -> np.ndarray:
    corners = np.asarray(list(itertools.product((-1, 1), repeat=3))) * half
    world = center + corners @ rotation.T
    optical = (world - camera[:3, 3]) @ camera[:3, :3]
    if np.any(optical[:, 2] <= _EPS):
        raise ValueError("box partly behind the pinhole")
    fx, fy, cx, cy = intrinsics
    pixels = optical[:, :2] / optical[:, 2:] * [fx, fy] + [cx, cy]
    return _convex(pixels)


def _clip(poly, axis: int, border: float, side: int):
    points = []
    for start, end in zip(poly, [*poly[1:], poly[0]], strict=True):
        a, b = side * (start[axis] - border), side * (end[axis] - border)
        if (a >= 0) != (b >= 0):
            points.append(start + a / (a - b) * (end - start))
        if b >= 0:
            points.append(end)
    return points


def footprint_area(poly: np.ndarray, height: int, width: int) -> np.ndarray:
    """Area of intersection of the continuous convex hull with each pixel square."""
    result = np.zeros((height, width))
    values = poly.min(axis=0)
    limits = poly.max(axis=0)
    for y in range(max(0, math.floor(values[1])), min(height, math.ceil(limits[1]) + 1)):
        for x in range(max(0, math.floor(values[0])), min(width, math.ceil(limits[0]) + 1)):
            intersection = list(poly)
            for axis, border, side in (
                (0, x - 0.5, 1),
                (0, x + 0.5, -1),
                (1, y - 0.5, 1),
                (1, y + 0.5, -1),
            ):
                if not intersection:
                    break
                intersection = _clip(intersection, axis, border, side)
            if len(intersection) >= 3:
                # Translate before the shoelace calculation to bound numerical cancellation.
                v = np.asarray(intersection) - [x, y]
                result[y, x] = (
                    abs(np.sum(v[:, 0] * np.roll(v[:, 1], -1) - v[:, 1] * np.roll(v[:, 0], -1))) / 2
                )
    return np.clip(result, 0, 1)


def evaluate_pixels(
    *,
    height: int,
    width: int,
    intrinsics: tuple,
    camera: np.ndarray,
    center: np.ndarray,
    rotation: np.ndarray,
    half: np.ndarray,
    depth: np.ndarray,
    valid: np.ndarray,
    translation_error_m: float,
    rotation_error_rad: float,
    depth_error_m: float,
    foreground_separation_m: float,
) -> dict:
    """Conditional, set-valued tests. Unknown pose/boundary solutions are kept.

    A rotation ball through angle a moves a cuboid vertex of radius r by at most
    2 r sin(a/2). Adding the translation radius yields an outer box and an inner
    box contained in every admissible pose. Unit pixels are clipped against both
    projected hulls. Optical depth is separately tested on center rays. It is
    not assumed to share the RGB multisample weighting.
    """
    if min(translation_error_m, rotation_error_rad, depth_error_m) < 0:
        raise ValueError("negative uncertainty")
    margin = (
        translation_error_m
        + 2 * math.sin(min(math.pi, rotation_error_rad) / 2) * np.linalg.norm(half)
        + _EPS
    )
    outer = half + margin
    outer_poly = projected_box(center, rotation, outer, camera, intrinsics)
    upper = footprint_area(outer_poly, height, width)
    possible = upper > _EPS
    lower = np.zeros_like(upper)
    confirmed = np.zeros_like(possible)
    inner = half - margin
    ray = rays(height, width, intrinsics, camera)
    outer_hit, outer_enter, outer_exit = ray_box(camera[:3, 3], ray, center, rotation, outer)
    if np.all(inner > 0):
        inner_poly = projected_box(center, rotation, inner, camera, intrinsics)
        lower = footprint_area(inner_poly, height, width)
        inner_hit, inner_enter, _ = ray_box(camera[:3, 3], ray, center, rotation, inner)
        confirmed = (lower >= 1 - _EPS) & inner_hit & outer_hit
    else:
        inner_enter = np.full_like(upper, np.inf)

    usable = valid & np.isfinite(depth) & (depth > 0)
    dmin, dmax = depth - depth_error_m, depth + depth_error_m
    definite_foreground = confirmed & usable & (dmax + _EPS < outer_enter)
    background = confirmed & usable & (dmin - _EPS > np.minimum(inner_enter, outer_exit))
    bad_depth = confirmed & ~usable
    separated_possible = (
        confirmed
        & usable
        & (dmin <= np.minimum(inner_enter, outer_exit) - foreground_separation_m + _EPS)
    )
    nominal_hit, nominal_enter, _ = ray_box(camera[:3, 3], ray, center, rotation, half)
    nominal_support = (
        confirmed & usable & nominal_hit & (abs(depth - nominal_enter) <= depth_error_m)
    )
    y, x = np.nonzero(confirmed)
    core_useful = bool(x.size and np.ptp(x) >= 3 and np.ptp(y) >= 3)
    return {
        "margin_m": float(margin),
        "projected_lower_area_px": float(lower.sum()),
        "projected_upper_area_px": float(upper.sum()),
        "possible_pixels": int(possible.sum()),
        "core_pixels": int(confirmed.sum()),
        "core_has_two_axis_support": core_useful,
        "possible_boundary_pixels": int((possible & ~confirmed).sum()),
        "bad_depth_core_pixels": int(bad_depth.sum()),
        "foreground_core_pixels": int(definite_foreground.sum()),
        "background_core_pixels": int(background.sum()),
        "nominal_depth_supported_core_pixels": int(nominal_support.sum()),
        "conditional_clear_contradicted": bool(definite_foreground.any() or background.any()),
        "separated_foreground_possible_core_pixels": int(separated_possible.sum()),
        "boundary_occlusion_excluded": False,
        "foreground_pixel_uv": [[int(i), int(j)] for j, i in np.argwhere(definite_foreground)],
    }
