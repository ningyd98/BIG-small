"""Check the preregistered geometry and exact noisy-byte provenance without motion."""

import math

import numpy as np
import pytest
from noise_witness import (
    NOISE_STD_M,
    PLANE_TOLERANCE_M,
    plane_scalar,
    plane_vector,
    recompose_scalar,
    recompose_vector,
    verify_recomposition,
)
from sealed_bytes import digest


@pytest.fixture
def sensor():
    rng = np.random.default_rng(24112501)
    original = rng.bit_generator.state
    clean = np.array([0, 0.00007, 0, 1.23456, 2.0, 9.95, 3, 0, 2.5], dtype="<f4")
    can_measure = clean > 0
    noisy = clean.copy()
    noisy[can_measure] += rng.normal(0, NOISE_STD_M, size=int(can_measure.sum()))
    noisy = np.where(noisy > 0, noisy, np.float32(0)).astype("<f4")
    return (
        clean.tobytes(),
        can_measure.astype(np.uint8).tobytes(),
        original,
        noisy.tobytes(),
        (noisy > 0).astype(np.uint8).tobytes(),
        digest(rng.bit_generator.state),
    )


@pytest.mark.parametrize("method", [recompose_vector, recompose_scalar])
def test_composition_matches_camera_rounding_and_valid_order(sensor, method):
    verify_recomposition(method, *sensor)


@pytest.mark.parametrize("method", [recompose_vector, recompose_scalar])
@pytest.mark.parametrize("changed", ["noise", "valid_order", "one_byte"])
def test_reject_injected_random_state_mask_or_byte(sensor, method, changed):
    raw, mask, state, measured, expected_mask, rng = sensor
    if changed == "noise":
        state = np.random.default_rng(1).bit_generator.state
    elif changed == "valid_order":
        mask = mask[1:] + mask[:1]
    else:
        measured = bytes([measured[0] ^ 1]) + measured[1:]
    with pytest.raises(ValueError, match="mask order|does not reconstruct"):
        verify_recomposition(method, raw, mask, state, measured, expected_mask, rng)


@pytest.fixture
def top_view():
    return {
        "camera_to_world": [1, 0, 0, 0, 0, -1, 0, 0, 0, 0, -1, 1, 0, 0, 0, 1],
        "intrinsics": [100, 100, 3, 3],
        "width": 7,
        "height": 7,
    }, {
        "object_geom_position_m": [0, 0, 0.035],
        "object_geom_rotation_row_major": np.eye(3).ravel().tolist(),
        "object_half_extent_m": [0.035] * 3,
    }


@pytest.mark.parametrize("plane", [plane_vector, plane_scalar])
def test_plane_tolerance_is_inclusive_and_next_float_over_fails(top_view, plane):
    frame, physical = top_view
    boundary = np.float32(0.93 + PLANE_TOLERANCE_M)
    low = np.nextafter(boundary, np.float32(0))
    high = np.nextafter(boundary, np.float32(1.0))
    for value, expected in [(low, True), (high, False)]:
        depth = np.full((7, 7), value, dtype="<f4").tobytes()
        center, residues = plane(frame, physical, depth)
        assert center == (3, 3)
        assert (max(residues) <= PLANE_TOLERANCE_M) is expected


@pytest.mark.parametrize("plane", [plane_vector, plane_scalar])
def test_tilted_plane_agrees_with_its_optical_ray_intersections(top_view, plane):
    frame, physical = top_view
    angle = 0.12
    cs, sn = math.cos(angle), math.sin(angle)
    physical["object_geom_rotation_row_major"] = [cs, 0, sn, 0, 1, 0, -sn, 0, cs]
    # The camera is at z=1 and the box has a signed local-z half extent of 0.035 m.
    depths = np.asarray(
        [
            [(-cs * 0.965 + 0.035) / (sn * (col - 3) / 100 - cs) for col in range(7)]
            for _ in range(7)
        ],
        dtype="<f4",
    )
    point, residual = plane(frame, physical, depths.tobytes())
    assert point == (3, 3)
    assert max(residual) < 1e-7


@pytest.mark.parametrize("plane", [plane_vector, plane_scalar])
@pytest.mark.parametrize("hazard", ["edge", "invalid"])
def test_reject_side_intersection_and_invalid_patch(top_view, plane, hazard):
    frame, physical = top_view
    depth = np.full((7, 7), 0.93, dtype="<f4")
    if hazard == "edge":
        physical["object_half_extent_m"][0] = 0.001
    else:
        depth[3, 3] = 0
    with pytest.raises(ValueError, match="edge|invalid"):
        plane(frame, physical, depth.tobytes())
