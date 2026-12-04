from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


def test_component_identity_checks_the_entire_frame():
    np = pytest.importorskip("numpy")
    import frame_identity

    rgb = np.zeros((26, 32, 3), dtype=np.uint8)
    rgb[5:14, 3:9] = (220, 3, 9)
    rgb[13:23, 19:28] = (4, 185, 22)
    depth = np.ones(rgb.shape[:2], dtype="<f4")
    valid = np.ones(rgb.shape[:2], dtype=bool)
    instruction = "Move the red block to the green region."
    result = frame_identity.identify(instruction, rgb, depth, valid)
    assert result["status"] == "VISIBLE_COLOR_PAIR"
    assert result["target"]["pixels"] == 54
    assert result["destination"]["pixels"] == 90
    assert result["pose_status"] == "UNKNOWN"

    rgb[5:9, 16:20] = (220, 3, 9)
    assert frame_identity.identify(instruction, rgb, depth, valid)["reason"] == (
        "TARGET_COLOR_NOT_UNIQUE"
    )


def test_incomplete_depth_and_unregistered_language_fail_closed():
    np = pytest.importorskip("numpy")
    import frame_identity

    rgb = np.zeros((18, 24, 3), dtype=np.uint8)
    rgb[4:10, 3:9] = (220, 3, 9)
    rgb[11:16, 13:19] = (4, 185, 22)
    depth = np.ones(rgb.shape[:2], dtype="<f4")
    valid = np.ones(rgb.shape[:2], dtype=bool)
    valid[5, 5] = False
    assert frame_identity.identify("Move the red block to the green region.", rgb, depth, valid)[
        "reason"
    ] == "TARGET_DEPTH_INCOMPLETE"
    assert frame_identity.identify("Pick anything", rgb, depth, valid)["reason"] == (
        "UNREGISTERED_INSTRUCTION"
    )


def test_green_line_has_no_placement_region_interior():
    np = pytest.importorskip("numpy")
    import frame_identity

    rgb = np.zeros((26, 32, 3), dtype=np.uint8)
    rgb[5:14, 3:9] = (220, 3, 9)
    rgb[13:23, 19] = (4, 185, 22)
    depth = np.ones(rgb.shape[:2], dtype="<f4")
    valid = np.ones(rgb.shape[:2], dtype=bool)
    result = frame_identity.identify("Move the red block to the green region.", rgb, depth, valid)
    assert result["reason"] == "DESTINATION_RECTANGULAR_INTERIOR_UNAVAILABLE"
