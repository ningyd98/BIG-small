import numpy as np
from optical_probe import pixels_by_component, qualification


def test_empty_and_subthreshold_mask_are_distinct():
    empty = np.zeros((5, 5), dtype=bool)
    assert pixels_by_component(empty) == []
    assert qualification([]) == ("EMPTY", "target_missing")
    empty.ravel()[:7] = True
    assert qualification(pixels_by_component(empty)) == ("BELOW_AREA_GATE", "target_missing")
    empty.ravel()[7] = True
    assert qualification(pixels_by_component(empty)) == ("UNIQUE", None)


def test_eight_neighbours_include_diagonals():
    assert pixels_by_component(np.eye(4, dtype=bool)) == [[0, 5, 10, 15]]


def test_two_nine_pixel_islands_are_ambiguous():
    mask = np.zeros((9, 9), dtype=bool)
    mask[1:4, 2:5] = True
    mask[5:8, 2:5] = True
    groups = pixels_by_component(mask)
    assert [len(group) for group in groups] == [9, 9]
    assert qualification(groups) == ("AMBIGUOUS", "color_identity_ambiguous")
