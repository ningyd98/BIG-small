"""The four-placement study remains a separately reported historical source."""

import json
import subprocess
import sys

from cloud_edge_robot_arm.research.acceptance import evaluate_goals
from tests.test_research_assignments import frozen


def test_unbound_nominal_pair_cannot_pass():
    values = evaluate_goals(
        {
            "scope": "SOFTWARE_ONLY",
            "nominal": {"localization_p90_m": 0.002, "static_success_rate": 1},
        },
        frozen([]),
        software_only=True,
    )
    assert next(row for row in values if row.goal_id == "G1").status == "INSUFFICIENT_EVIDENCE"


def test_normal_cli_reports_missing_historical_source_separately(tmp_path):
    output = tmp_path / "report"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/analyze_rgbd_research.py",
            "--runs",
            str(tmp_path / "runs"),
            "--protocol",
            str(tmp_path / "protocol"),
            "--output",
            str(output),
            "--g1-fixed-placement-source",
            str(tmp_path / "source"),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 3
    report = json.loads(result.stdout)
    section = report["historical_g1_fixed_placements"]
    assert section["status"] == "SOURCE_INSUFFICIENT"
    assert section["allocated_per_arm"] == {"original": 4, "dual": 4}
    assert section["assessed_per_arm"] is None
    assert report["formal_accepted"] is False and report["reasons"]
    assert (
        json.loads((output / "metrics.json").read_text())["historical_g1_fixed_placements"]
        == section
    )


def test_fixed_pairs_reject_replacement_or_cross_arm():
    import pytest

    from cloud_edge_robot_arm.research.g1_fixed_placements import SLOTS, checked_slots

    rows = [dict(id=s, group=s.split("-")[0], arm=s.split("-")[1]) for s in sorted(SLOTS)]
    assert set(checked_slots(rows)) == SLOTS
    for changed in (rows[:-1], rows[:-1] + rows[:1], [{**rows[0], "arm": "other"}, *rows[1:]]):
        with pytest.raises(ValueError):
            checked_slots(changed)


def test_registered_blind_eligibility_and_coverage():
    import pytest

    from cloud_edge_robot_arm.research.g1_fixed_placements import localization

    valid = dict(
        usable=True,
        selected_id=7,
        observed_ids=[7],
        usable_ids=[7],
        per_id={"7": {}},
        top_error_mm=2,
    )
    rejected = dict(usable=False, reason="known_marker_not_observed")
    report = localization([valid, rejected], {7})
    assert (report["valid_coverage"], report["p90_m"], report["rejections"]) == (
        0.5,
        0.002,
        {rejected["reason"]: 1},
    )
    assert localization([rejected], {7})["p90_m"] is None
    for source in (
        {**valid, "selected_id": 8},
        {**valid, "usable_ids": []},
        {**valid, "top_error_mm": float("nan")},
    ):
        with pytest.raises(ValueError):
            localization([source], {7})


def test_changed_score_and_source_path_refused(tmp_path):
    import pytest

    from cloud_edge_robot_arm.research.g1_fixed_placements import compare_outcome, member, pinned

    outcome = dict.fromkeys(
        (
            "episode",
            "online_success",
            "physical_success",
            "joint_success",
            "registered_windows",
            "independent_physical_outcome",
            "stop",
            "first_unaccepted_feedback",
            "verified_posts",
        ),
        False,
    )
    for name in ("online_success", "physical_success", "joint_success", "registered_windows"):
        with pytest.raises(ValueError):
            compare_outcome(outcome, {**outcome, name: True})
    (tmp_path / "seal.json").write_text("{}")
    with pytest.raises(ValueError):
        pinned(tmp_path, "seal.json", "0" * 64)
    with pytest.raises(ValueError):
        member(tmp_path, "../other/seal.json")


def test_report_destination_preserves_archive(tmp_path):
    import pytest

    from cloud_edge_robot_arm.research.acceptance import analyze_research_runs

    destination = tmp_path / "trials"
    with pytest.raises(ValueError, match="outside the historical source"):
        analyze_research_runs(tmp_path, tmp_path, destination, g1_fixed_placement_source=tmp_path)
    assert not destination.exists()


def test_blind_join_keeps_rejections_and_refuses_crossed_steps():
    import pytest
    from scripts.graduation.g1_dual_batch_score import pixel_errors

    state = {
        "object_geom_position_m": [0, 0, 0],
        "object_half_extent_m": [1, 1, 1],
        "object_geom_rotation_row_major": [1, 0, 0, 0, 1, 0, 0, 0, 1],
    }
    source = dict(frame_id="f", file_sha256="a", checksum_sha256="b", physics_step=0)
    rejected = {
        **source,
        "usable": False,
        "reason": "known_marker_not_observed",
        "time": 0,
        "per_id": {},
    }
    assert pixel_errors([rejected], [source], [state])["f"]["top_error_mm"] is None
    for pixels in ([], [{**rejected, "physics_step": 1}], [{**rejected, "frame_id": "duplicate"}]):
        with pytest.raises(ValueError):
            pixel_errors(pixels, [source], [state])
