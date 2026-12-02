"""Exercise software-only sampling at the real native gate boundaries."""

import hashlib
import json
from contextlib import nullcontext
from datetime import UTC, datetime, timedelta
from importlib import import_module
from types import SimpleNamespace

import pytest

from cloud_edge_robot_arm.auto_mode.runtime_events import DecisionAction
from cloud_edge_robot_arm.simulation.mujoco.episode_evaluator import (
    CompletionCriteria,
    evaluate_evidence,
)
from cloud_edge_robot_arm.vision import execution
from tests.test_native_action_submit import sample


def recorder(limit=8):
    module = import_module("cloud_edge_robot_arm.vision.native_commit_evidence")
    return module.NativeCommitRecorder(max_records=limit)


def episode():
    online, contract, step = sample()
    run = execution._VisualEpisode.__new__(execution._VisualEpisode)
    run.policy = SimpleNamespace(
        device_pipeline="OPENCV",
        role_binding=SimpleNamespace(bundle=SimpleNamespace(digest=lambda: "role-bundle")),
    )
    run.observation = online.observation
    run.robot = SimpleNamespace(get_state=lambda: online.robot_state)
    run.tracker = SimpleNamespace(facts=lambda *_: online.visual_facts)
    run.backend = SimpleNamespace(total_physics_steps=17, _episode_id=online.observation.episode_id)
    run.validate_role_boundary = lambda: None
    run.check_active = lambda: None
    run.records = []
    run.route = lambda *_, **__: DecisionAction.STOP
    return run, contract, step


def sealed(sink, temp_path):
    path = temp_path / "commit.json"
    sink.seal(path)
    return json.loads(path.read_bytes())


@pytest.mark.parametrize("seconds", [4.99, 5.01])
def test_visual_entry_captures_the_exact_gate_arguments_without_replacing_the_gate(
    monkeypatch, tmp_path, seconds
):
    from cloud_edge_robot_arm.edge.evidence import validator

    run, contract, step = episode()
    now = run.observation.captured_at + timedelta(seconds=seconds)
    clock = []
    real_validate = validator.validate_evidence
    validated = []

    def validate(action, actual_now, context, calibration, *, online_evidence):
        validated.append((actual_now, context, calibration, action, online_evidence))
        return real_validate(
            action, actual_now, context, calibration, online_evidence=online_evidence
        )

    class Clock:
        @staticmethod
        def now(tz):
            assert tz is UTC
            clock.append(now)
            return now

    def construct(*args, commit_evidence_sink=None):
        run._commit_evidence_sink = commit_evidence_sink
        run.run_online = lambda: run.execute(contract, step)
        run.actions = run.count = run.calls = 0
        return run

    monkeypatch.setattr(validator, "validate_evidence", validate)
    monkeypatch.setattr(execution, "datetime", Clock)
    monkeypatch.setattr(execution, "_VisualEpisode", construct)
    monkeypatch.setattr(execution, "sample_physical_observation", lambda *_: None)
    empty_physical = evaluate_evidence(
        [], CompletionCriteria(object_id="object", target_region_id="target_region")
    )
    monkeypatch.setattr(execution, "evaluate_episode", lambda *_args, **_kw: empty_physical)
    monkeypatch.setattr(execution, "combine_outcome", lambda *_args, **result: result)
    run.policy.output_dir = None
    run.backend.current_physics_observation = lambda: object()
    run.backend.observe_physics_steps = lambda _: nullcontext()
    run.robot._backend = run.backend
    run.robot.safe_stop = lambda: SimpleNamespace(model_dump=lambda **_: {"stop": True})
    run.executor = SimpleNamespace(execute_attempt=lambda **_: pytest.fail("unexpected dispatch"))
    sink = recorder()
    outcome = execution.run_visual_episode(
        SimpleNamespace(cost_ledger=None), run.robot, None, run.policy, commit_evidence_sink=sink
    )
    assert clock == [now] and len(validated) == 1
    assert outcome["executed_actions"] == 0
    assert outcome["terminal_reason"].startswith("ACTION_EVIDENCE")
    assert any(row["layer"] == "SAFE_STOP" for row in run.records)
    packet = sealed(sink, tmp_path)
    assert packet["available"] and len(packet["records"]) == 1
    record = packet["records"][0]["record"]
    actual_now, context, calibration, action, online = validated[0]
    assert record["sampled_at"] == actual_now.isoformat()
    assert record["monotonic_before_ns"] <= record["monotonic_after_ns"]
    assert (record["boundary"], record["phase"], record["step"]["step_id"]) == (
        "PRE_SAFETY",
        "NATIVE_ACTION",
        step.step_id,
    )
    assert record["physics_step"] == 17
    assert record["context_hash"] == context and record["calibration_version"] == calibration
    assert record["action"]["expected_duration_s"] == action.expected_duration_s
    assert record["action"]["ordinary_ttl_s"] == 5.0
    assert record["online"]["observation"]["checksum_sha256"] == online.observation.checksum_sha256
    assert record["result"]["status"] == ("UNKNOWN" if seconds < 5 else "INVALID")


def test_worker_gate_captures_effective_original_requirements(monkeypatch, tmp_path):
    from cloud_edge_robot_arm.edge.evidence import validator

    run, contract, step = episode()
    sink = recorder()
    run._commit_evidence_sink = sink
    binding = SimpleNamespace(binding_hash="grounded", to_payload=lambda: {"binding": "same"})
    run._worker_grounding = binding
    prior = SimpleNamespace(
        expected_duration_s=1.625,
        allowed_error_m=0.027,
        sensor_requirements=("rgbd",),
        preconditions=(),
        postconditions=(),
    )
    run.worker_runtime = SimpleNamespace(
        _local_mode=False,
        source=SimpleNamespace(job_id="fixture-job", run_id="fixture-run"),
        original=SimpleNamespace(
            role_bundle_hash=hashlib.sha256(b"software fixture").hexdigest(),
            requirements={step.step_id: prior},
        ),
        publication=SimpleNamespace(
            to_payload=lambda: {"grounding": binding.to_payload()},
            checkpoint=SimpleNamespace(checkpoint_hash="checkpoint"),
        ),
    )
    validated = []

    def verify(action, now, context, calibration, *, online_evidence):
        from cloud_edge_robot_arm.edge.evidence.models import EvidenceVerdict

        validated.append((action, now))
        return EvidenceVerdict("VALID", ())

    monkeypatch.setattr(validator, "validate_evidence", verify)
    run.worker_dispatch_guard(contract, step, boundary="PRE_SKILL")
    packet = sealed(sink, tmp_path)
    assert packet["available"]
    record = packet["records"][0]["record"]
    action, clock = validated[0]
    assert record["sampled_at"] == clock.isoformat()
    assert record["phase"] == "WORKER_DISPATCH_RECHECK"
    assert record["boundary"] == "PRE_SKILL"
    assert record["action"]["expected_duration_s"] == action.expected_duration_s == 1.625
    assert record["action"]["allowed_error_m"] == 0.027
    assert record["worker"] == {
        "checkpoint_hash": "checkpoint",
        "grounding_hash": "grounded",
        "job_id": "fixture-job",
        "run_id": "fixture-run",
    }


def test_disabled_sink_does_not_read_another_clock(monkeypatch):
    run, contract, step = episode()
    calls = []

    class Clock:
        @staticmethod
        def now(tz):
            calls.append(tz)
            return datetime.now(tz)

    monkeypatch.setattr(execution, "datetime", Clock)

    def extra_clock():
        pytest.fail("disabled sink queried a monotonic clock")

    monkeypatch.setattr(execution.time, "monotonic_ns", extra_clock)
    with pytest.raises(execution._EpisodeStopped, match="ACTION_EVIDENCE"):
        run.require_native_action_evidence(contract, step, boundary="PRE_SAFETY")
    assert calls == [UTC]


def test_bounded_seal_does_not_replace_existing_file(tmp_path):
    run, contract, step = episode()
    sink = recorder(limit=1)
    run._commit_evidence_sink = sink
    for boundary in ("PRE_SAFETY", "PRE_SKILL"):
        with pytest.raises(execution._EpisodeStopped, match="ACTION_EVIDENCE"):
            run.require_native_action_evidence(contract, step, boundary=boundary)
    packet = sealed(sink, tmp_path)
    assert packet["available"] is False and packet["failure"] == "record_limit"
    assert len(packet["records"]) == 1
    row = packet["records"][0]
    assert row["sha256"] == packet["head_sha256"]
    body = {name: value for name, value in row.items() if name != "sha256"}
    canonical = json.dumps(body, allow_nan=False, sort_keys=True, separators=(",", ":")).encode()
    assert hashlib.sha256(canonical).hexdigest() == row["sha256"]
    target = tmp_path / "commit.json"
    prior = target.read_bytes()
    with pytest.raises(FileExistsError):
        sink.seal(target)
    assert target.read_bytes() == prior
    assert list(tmp_path.iterdir()) == [target]
