"""Two offline implementations of the original camera's float32 noise composition."""

from __future__ import annotations

import math
import struct

import numpy as np
from sealed_bytes import digest

NOISE_STD_M = 0.001
PLANE_TOLERANCE_M = 0.002


def detached_rng(state):
    if state.get("bit_generator") != "PCG64":
        raise ValueError("unexpected pinned camera generator")
    bit_generator = np.random.PCG64(0)
    bit_generator.state = state
    return np.random.Generator(bit_generator)


def recompose_vector(depth_bytes, mask_bytes, state):
    depth = np.frombuffer(depth_bytes, dtype="<f4").copy()
    validity = np.isfinite(depth) & (depth > 0) & (depth < 10.0)
    if validity.astype(np.uint8).tobytes() != mask_bytes or np.any(depth[~validity] != 0):
        raise ValueError("noiseless mask order or invalid depth payload differs")
    rng = detached_rng(state)
    depth[validity] += rng.normal(0.0, NOISE_STD_M, size=int(validity.sum()))
    depth[~validity | (depth <= 0)] = 0
    corrected_mask = (np.isfinite(depth) & (depth > 0)).astype(np.uint8).tobytes()
    return depth.tobytes(), corrected_mask, digest(rng.bit_generator.state)


def recompose_scalar(depth_bytes, mask_bytes, state):
    depths = struct.unpack(f"<{len(mask_bytes)}f", depth_bytes)
    valid = [int(math.isfinite(value) and 0 < value < 10) for value in depths]
    if bytes(valid) != mask_bytes or any(
        value != 0 for value, measured in zip(depths, valid, strict=True) if not measured
    ):
        raise ValueError("noiseless mask order or invalid depth payload differs")
    rng = detached_rng(state)
    noises = iter(rng.normal(0.0, NOISE_STD_M, size=sum(valid)))
    output = bytearray()
    corrected_mask = bytearray()
    for value, measured in zip(depths, valid, strict=True):
        if measured:
            packed = struct.pack("<f", value + float(next(noises)))
            (observed,) = struct.unpack("<f", packed)
        else:
            observed, packed = 0, b"\x00" * 4
        valid_sample = observed > 0 and math.isfinite(observed)
        output.extend(packed if valid_sample else b"\x00" * 4)
        corrected_mask.append(int(valid_sample))
    return bytes(output), bytes(corrected_mask), digest(rng.bit_generator.state)


def verify_recomposition(implementation, raw, raw_mask, state, measured, mask, rng_after):
    computed, computed_mask, recomposed_rng = implementation(raw, raw_mask, state)
    if computed != measured or computed_mask != mask or recomposed_rng != rng_after:
        raise ValueError("independent depth does not reconstruct the raw noisy source")


def endpoints(frame, center, rotation, half):
    offset = [half[2] * rotation[axis * 3 + 2] for axis in range(3)]
    top = tuple(center[axis] + offset[axis] for axis in range(3))
    transform = frame["camera_to_world"]
    position = transform[3], transform[7], transform[11]
    x, y, z = (top[axis] - position[axis] for axis in range(3))
    camera_coordinates = [
        x * transform[axis] + y * transform[4 + axis] + z * transform[8 + axis] for axis in range(3)
    ]
    if camera_coordinates[2] <= 0:
        raise ValueError("top center is not in front of the camera")
    fx, fy, cx, cy = frame["intrinsics"]
    u = round(cx + fx * camera_coordinates[0] / camera_coordinates[2])
    v = round(cy + fy * camera_coordinates[1] / camera_coordinates[2])
    if not 1 <= u < frame["width"] - 1 or not 1 <= v < frame["height"] - 1:
        raise ValueError("top center has no interior 3×3 patch")
    return top, position, u, v


def plane_vector(frame, sample, depth_bytes):
    center = np.asarray(sample["object_geom_position_m"])
    rotation = np.asarray(sample["object_geom_rotation_row_major"]).reshape(3, 3)
    half = np.asarray(sample["object_half_extent_m"])
    top, origin, u, v = endpoints(frame, center, rotation.ravel(), half)
    direction = np.asarray(frame["camera_to_world"]).reshape(4, 4)[:3, :3]
    fx, fy, cx, cy = frame["intrinsics"]
    dx, dy = np.meshgrid(np.arange(u - 1, u + 2), np.arange(v - 1, v + 2))
    rays = np.stack(((dx - cx) / fx, (dy - cy) / fy, np.ones((3, 3))), axis=-1) @ direction.T
    normal = rotation[:, 2]
    cosines = rays @ normal
    distance = ((top - np.asarray(origin)) @ normal) / cosines
    intersections = np.asarray(origin) + distance[..., None] * rays
    local = (intersections - center) @ rotation
    plane_range = np.frombuffer(depth_bytes, dtype="<f4").reshape(frame["height"], frame["width"])
    selected = plane_range[v - 1 : v + 2, u - 1 : u + 2]
    if (
        not np.all(cosines < 0)
        or not np.all(distance > 0)
        or not np.all(np.abs(local[..., :2]) < half[:2])
        or not np.all(np.isfinite(selected) & (selected > 0))
    ):
        raise ValueError("the projected optical patch includes an edge or invalid ray")
    residual = np.abs((selected - distance) * cosines)
    return (u, v), [float(value) for value in residual.ravel()]


def plane_scalar(frame, sample, depth_bytes):
    center = sample["object_geom_position_m"]
    rotation = sample["object_geom_rotation_row_major"]
    half = sample["object_half_extent_m"]
    transform = frame["camera_to_world"]
    fx, fy, cx, cy = frame["intrinsics"]
    normal = rotation[2::3]
    origin = transform[3:12:4]
    top = [coordinate + half[2] * axis for coordinate, axis in zip(center, normal, strict=True)]
    offsets = [top[axis] - origin[axis] for axis in range(3)]
    optical = [
        math.fsum(offsets[k] * transform[4 * k + dimension] for k in range(3))
        for dimension in range(3)
    ]
    if optical[2] <= 0:
        raise ValueError("top center is not in front of the camera")
    u = round(cx + fx * optical[0] / optical[2])
    v = round(cy + fy * optical[1] / optical[2])
    if not 1 <= u < frame["width"] - 1 or not 1 <= v < frame["height"] - 1:
        raise ValueError("top center has no interior 3×3 patch")
    residues = []
    for row in range(v - 1, v + 2):
        for column in range(u - 1, u + 2):
            coordinates = ((column - cx) / fx, (row - cy) / fy, 1.0)
            ray = tuple(
                math.fsum(transform[4 * axis + dim] * coordinates[dim] for dim in range(3))
                for axis in range(3)
            )
            direction = math.fsum(value * axis for value, axis in zip(ray, normal, strict=True))
            if direction >= 0:
                raise ValueError("the projected optical patch includes an invalid ray")
            plane_depth = (
                math.fsum(value * axis for value, axis in zip(offsets, normal, strict=True))
                / direction
            )
            hit = [origin[axis] + ray[axis] * plane_depth - center[axis] for axis in range(3)]
            (measured,) = struct.unpack_from("<f", depth_bytes, 4 * (row * frame["width"] + column))
            if (
                plane_depth <= 0
                or not math.isfinite(measured)
                or measured <= 0
                or any(
                    abs(math.fsum(hit[k] * rotation[3 * k + axis] for k in range(3))) >= half[axis]
                    for axis in (0, 1)
                )
            ):
                raise ValueError("the projected optical patch includes an edge or invalid ray")
            residues.append(abs((measured - plane_depth) * direction))
    return (u, v), residues
