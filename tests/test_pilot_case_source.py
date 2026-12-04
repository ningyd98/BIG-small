"""The post-settlement publication uses real software-owner SQLite originals."""

import json
from dataclasses import asdict

import pytest

from tests.test_pilot_visual_worker import pipeline

pytest_plugins = ("tests.test_pilot_visual_worker",)


def test_settled_pilot_case_has_independently_readable_source_coverage(
    monkeypatch, tmp_path, assignments
):
    from scripts.run_rgbd_pilot import publish_ced_pilot_results

    from cloud_edge_robot_arm.research.cost_ledger import CostLedger
    from cloud_edge_robot_arm.research.pilot import PilotReport, prepare_pilot_case
    from cloud_edge_robot_arm.research.pilot_case_source import inspect_case_source

    module, kwargs, _, _, _ = pipeline(monkeypatch, tmp_path, assignments)
    assignment = kwargs["assignment"]
    stage = tmp_path / "stage"
    directory = stage / "cases" / assignment["assignment_id"]
    directory.rmdir()
    assert prepare_pilot_case(stage, assignment) == directory
    assert json.loads((directory / "assignment.json").read_bytes()) == assignment
    result = module.run_pilot_visual_worker(**kwargs)
    row = {
        **asdict(result.outcome),
        "assignment_id": assignment["assignment_id"],
        "scope": "REAL_RUNTIME",
        "worker_source": dict(result.worker_source),
        "wall_duration_s": 1.0,
    }
    (directory / "wire-index.json").write_text("[]\n")
    report = PilotReport(assigned=1, records=[row])
    assert publish_ced_pilot_results(stage, report, [(CostLedger(), directory)]) == 0
    final_row = json.loads((stage / "results.json").read_bytes())[0]
    saved = inspect_case_source(directory, assignment, final_row)
    assert json.loads((directory / "case-result.json").read_bytes()) == final_row
    assert isinstance(row["verification_records"], tuple)
    assert isinstance(final_row["verification_records"], list)
    assert saved["status"] == "PARTIAL"
    assert saved["research_acceptance"] == "NOT_ACCEPTED"
    assert saved["worker"]["job_id"] == result.worker_source["job_id"]
    assert saved["cost"]["model_attempts"] == 0
    assert "episode.json" in saved["missing"]
    modified = final_row | {"wall_duration_s": 2.0}
    (directory / "case-result.json").write_text(json.dumps(modified))
    with pytest.raises(ValueError, match="final row differs"):
        inspect_case_source(directory, assignment, final_row)
