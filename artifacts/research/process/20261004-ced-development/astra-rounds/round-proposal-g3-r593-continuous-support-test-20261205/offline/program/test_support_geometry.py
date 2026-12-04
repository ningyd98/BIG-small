"""Examples with an analytic pinhole box and explicit foreground ambiguity."""

import numpy as np
import pytest

from support_geometry import evaluate_pixels, footprint_area, projected_box, ray_box, rays


def test_parallel_ray_and_positive_orientation():
    directions = np.array([[0, 0, 1], [1, 0, 0], [0, 0, -1]], dtype=float)
    hit, start, stop = ray_box(
        np.zeros(3), directions, np.array([0, 0, 3]), np.eye(3), np.array([1, 1, 1])
    )
    assert hit.tolist() == [True, False, False]
    assert (start[0], stop[0]) == (2, 4)


def test_square_area_with_half_pixel_coordinates():
    box = np.array([[1.25, 2.25], [2.75, 2.25], [2.75, 3.75], [1.25, 3.75]])
    area = footprint_area(box, 6, 6)
    assert area[3, 2] == 1
    assert area[2, 1] == pytest.approx(0.25 * 0.25)
    assert area.sum() == pytest.approx(1.5**2)
    shifted = footprint_area(box + [1, -1], 6, 6)
    assert np.array_equal(area[1:, :-1], shifted[:-1, 1:])


def test_projected_box_front_provides_complete_convex_silhouette():
    hull = projected_box(
        np.array([0, 0, 3]), np.eye(3), np.array([1, 1, 1]), np.eye(4), (12, 12, 15, 15)
    )
    assert {tuple(point) for point in hull} == {(9, 9), (21, 9), (21, 21), (9, 21)}
    assert footprint_area(hull, 31, 31).sum() == pytest.approx(144)


def example(*, foreground=False, invalid=False, wide=False, boundary=False):
    shape = (31, 31)
    calibration = (12, 12, 15, 15)
    camera = np.eye(4)
    center, half, rotation = np.array([0, 0, 3]), np.ones(3), np.eye(3)
    hit, expected, _ = ray_box(
        camera[:3, 3], rays(*shape, calibration, camera), center, rotation, half
    )
    depth = np.where(hit, expected, 8.0)
    valid = np.ones(shape, dtype=bool)
    if foreground:
        depth[15, 15] = 1.8
    if boundary:
        depth[15, 21] = 1.8
    if invalid:
        valid[15, 15] = False
    return evaluate_pixels(
        height=shape[0],
        width=shape[1],
        intrinsics=calibration,
        camera=camera,
        center=center,
        rotation=rotation,
        half=half,
        depth=depth,
        valid=valid,
        translation_error_m=1.2 if wide else 0.025,
        rotation_error_rad=0.02,
        depth_error_m=0.01,
        foreground_separation_m=0.2,
    )


def test_clear_nominal_core_does_not_eliminate_edge_occlusion():
    result = example()
    assert result["core_has_two_axis_support"]
    assert result["core_pixels"] == result["nominal_depth_supported_core_pixels"]
    assert not result["conditional_clear_contradicted"]
    assert result["separated_foreground_possible_core_pixels"] == 0
    assert not result["boundary_occlusion_excluded"]


def test_separated_foreground_rejects_clear_and_invalid_depth_stays_unresolved():
    negative = example(foreground=True)
    assert negative["foreground_pixel_uv"] == [[15, 15]]
    assert negative["conditional_clear_contradicted"]
    absent = example(invalid=True)
    assert absent["bad_depth_core_pixels"] == 1 and not absent["conditional_clear_contradicted"]


def test_expanding_uncertainty_does_not_create_core_support():
    wide = example(wide=True)
    assert wide["core_pixels"] == 0 and not wide["core_has_two_axis_support"]
    assert wide["possible_pixels"] > example()["possible_pixels"]

def test_single_pixel_fringe_is_never_certified_by_clear_interior():
    reference, edge = example(), example(boundary=True)
    assert reference["core_pixels"] == edge["core_pixels"]
    assert edge["possible_boundary_pixels"] > 0
    assert edge["foreground_core_pixels"] == 0
    assert not edge["boundary_occlusion_excluded"]
