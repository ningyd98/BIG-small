"""Integration checks for the separate pilot preplan evidence lifetime."""

import json
from types import SimpleNamespace

import pytest

from cloud_edge_robot_arm.research.pilot_preplan_originals import _verify_raw_allocation
from tests.test_pilot_visual_worker import pipeline
from tests.test_visual_raw_recorder_v3 import recorder_fixture

pytest_plugins = ("tests.test_pilot_visual_worker",)


def test_real_pilot_attempt_records_incomplete_preplan_evidence_without_fake_physics(
    monkeypatch, tmp_path, assignments
):
    static = next(row for row in assignments if row["stratum_id"].startswith("STATIC"))
    module, kwargs, calls, _, current_job = pipeline(monkeypatch, tmp_path, [static])
    kwargs["assignment"]["assignment_id"] = "dev-preplan-fixture::B0@5"
    kwargs["assignment"]["stage"] = "development"
    result = module.run_pilot_visual_worker(**kwargs)
    expected = kwargs["directory"] / "preplan-original-physics-v1"
    assert expected.is_dir()
    registration = json.loads((expected / "registration.json").read_bytes())
    jobs, job = current_job()
    assert registration["boot"]["job_id"] == job.job_id
    assert registration["boot"]["attempt"] == 1
    assert jobs.list_leases(job.run_id)[0].released_at is not None
    assert result.outcome.status == "FAILED"
    assert calls.count("reset") == calls.count("shutdown") == 1
    assert not (expected / "manifest.json").exists()
    assert json.loads((expected / "partial.json").read_bytes())["status"] == "INCOMPLETE"


@pytest.mark.parametrize("raises", [False, True])
def test_adopted_executor_preserves_stacks_with_sidecar(monkeypatch, tmp_path, raises):
    sidecar = SimpleNamespace(observe=lambda *args: None)
    recorder, _, capture, executor, identity, original = recorder_fixture(
        tmp_path, preplan_originals=sidecar
    )
    result = SimpleNamespace(action_result=None, error_code=None)
    calls = []

    def execute(**kwargs):
        calls.append(kwargs)
        assert recorder._preplan_purposes == ["WAIT"]
        assert len(recorder._action_stack) == 1 and len(recorder._purpose_stack) == 2
        if raises:
            raise RuntimeError("software action raised")
        return result

    monkeypatch.setattr(executor, "execute_attempt", execute)
    contract = original.contract
    args = {"contract": contract, "step": contract.steps[0], "attempt": 1}
    with capture, recorder:
        recorder.bind_source(identity, original)
        with recorder.purpose("WAIT"):
            if raises:
                with pytest.raises(RuntimeError, match="software action raised"):
                    recorder.execute_attempt(**args)
            else:
                assert recorder.execute_attempt(**args) is result
            assert recorder._action_stack == [] and recorder._preplan_purposes == ["WAIT"]
            assert len(recorder._purpose_stack) == 1
        assert recorder._preplan_purposes == recorder._purpose_stack == []
        assert len(recorder.allocated_action_span_ids) == 1
    assert calls == [args]


def test_preplan_readback_refuses_allocated_action_span(tmp_path):
    raw = tmp_path / "raw_episode_v3"
    raw.mkdir()
    (raw / "allocation-ledger.json").write_text(
        json.dumps(
            {
                "actual_observed_reset": True,
                "source_binding": "UNBOUND",
                "observer_failures": [],
                "allocated_action_span_ids": ["action-span-1"],
            }
        )
    )
    (raw / "raw-artifacts.json").write_text("{}")
    with pytest.raises(ValueError, match="v3 allocation scope"):
        _verify_raw_allocation(tmp_path, [])
