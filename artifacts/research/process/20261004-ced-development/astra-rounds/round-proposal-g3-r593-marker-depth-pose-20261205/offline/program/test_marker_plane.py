import math

import numpy as np
import pytest

from marker_plane_blind import ConditionalPlane, UnresolvedPlane, axis_with_yaw, marker_pixels
from marker_plane_blind import summary, top_depth_from_anchor


def sample_design():
    a, b = np.meshgrid(np.linspace(-0.4, 0.4, 8), np.linspace(-0.4, 0.4, 8))
    return np.column_stack((a.ravel(), b.ravel(), np.ones(a.size)))


@pytest.mark.parametrize("coefficients", [[0, 0, 0.8], [0.013, -0.022, 0.8]])
def test_exact_planar_estimate_and_feasible_intervals(coefficients):
    design = sample_design()
    depth = 1 / (design @ coefficients)
    planes = ConditionalPlane(design[::2], depth[::2],
                              np.vstack((design[::2], design[1::2])),
                              np.r_[depth[::2], depth[1::2]], 0.004)
    assert np.allclose(planes.estimate, coefficients)
    for q in ([0, 0, 1], [-0.7, 1.0, 1]):
        low, high = planes.interval(np.array(q))
        assert low < np.dot(q, coefficients) < high


def test_incompatible_holdout_cannot_fit():
    design = sample_design()
    depth = np.repeat(1.25, len(design))
    depth[32:] += 0.02
    with pytest.raises(UnresolvedPlane, match="empty_or_unbounded"):
        ConditionalPlane(design[:32], depth[:32], design, depth, 0.001)


def test_degenerate_marker_support():
    design = sample_design()
    design[:, 0] = 0
    with pytest.raises(UnresolvedPlane, match="degenerate"):
        ConditionalPlane(design[:32], np.ones(32), design, np.ones(64), 0.001)


def test_roi_split_and_invalidation_preserve_sample_count():
    corners = np.array([[2, 2], [16, 2], [16, 16], [2, 16]])
    depth = np.ones((20, 20))
    valid = np.ones_like(depth, dtype=bool)
    depth[5, 5] = np.nan
    valid[6, 6] = False
    fit, hold, size, invalid = marker_pixels(corners, depth, valid)
    assert size == 121 and invalid == 2
    assert fit.sum() + hold.sum() == size - invalid
    assert not (fit & hold).any()


def test_plane_shift_and_yaw_with_eccentric_mount():
    center_ray = np.array([0.07, -0.06, 1.0])
    ray = np.array([0.02, 0.05, 1.0])
    normal = np.array([0.013, -0.011, -1.0])
    normal /= np.linalg.norm(normal)
    shift = -0.00005
    expected = (1.25 * np.dot(normal, center_ray) + shift) / np.dot(normal, ray)
    assert np.allclose(top_depth_from_anchor(ray, center_ray, (1.25, 1.25), normal, 0, shift), expected)
    yaw = 0.11
    axes = axis_with_yaw(-normal, yaw)
    assert np.allclose(axes.T @ axes, np.eye(3))
    assert math.atan2(axes[1, 0], axes[0, 0]) == pytest.approx(yaw)
    assert abs((axes @ [0.0, 0.1, 0.03505])[2] - 0.03505) > 0.0005


def test_depth_summary_keeps_invalid_as_unresolved():
    actual = np.array([1.230, 1.25, float("nan"), 1.27])
    bounds = np.broadcast_to([1.247, 1.253], (4, 2))
    result = summary(bounds, actual, np.isfinite(actual), 0.004)
    assert result["definite_foreground"] == [0]
    assert result["definite_background"] == [3]
    assert result["separated_possible"] == [[0, 2], [0, 2]]


def test_different_registered_id_stays_unknown(monkeypatch):
    from dataclasses import replace
    from pathlib import Path
    import marker_plane_blind as replay
    from support_geometry import load

    import os
    archive = Path(os.environ["R593_MARKER_BLIND_TEST_INPUT"])
    old = load(archive / "manifest.json")["cases"][0]
    bounds = load(Path(os.environ["R593_MARKER_BOUNDS_TEST_INPUT"]))
    original = replay.detect_pose_marker

    def wrong_id(observation, registration):
        return original(observation, replace(registration, marker_id=registration.marker_id + 1))

    monkeypatch.setattr(replay, "detect_pose_marker", wrong_id)
    outcome = replay.evaluate(old, archive, bounds, 0.006)
    assert outcome["verdict"] == "UNKNOWN"
    assert outcome["detector_reason"] == "foreign_or_ambiguous_marker"
