"""Phase 8.1 PCSC/ETEAC 集成回归测试，覆盖安全边界、证据契约和关键失败路径。"""

from __future__ import annotations

from pathlib import Path

from cloud_edge_robot_arm.auto_mode.models import AutoModeTransitionRequest
from cloud_edge_robot_arm.auto_mode.transition_service import ModeTransitionService
from cloud_edge_robot_arm.contracts import ControlMode
from cloud_edge_robot_arm.experiments.models import (
    CachePolicy,
    ExperimentConfig,
    ExperimentMode,
    FaultProfile,
    NetworkProfileName,
    TaskProfile,
)
from cloud_edge_robot_arm.experiments.runtime_harness import RuntimeExperimentHarness
from cloud_edge_robot_arm.simulation.clock import VirtualClock


def _config(tmp_path: Path, *, mode: ExperimentMode = ExperimentMode.ETEAC) -> ExperimentConfig:
    return ExperimentConfig(
        experiment_id="phase81-harness",
        scenario_id="S01_NORMAL_STATIC",
        mode=mode,
        seed=0,
        repetitions=1,
        network_profile=NetworkProfileName.NORMAL,
        fault_profile=FaultProfile(name="normal"),
        task_profile=TaskProfile(name="pick_place"),
        cache_policy=CachePolicy.CACHE_ENABLED,
        risk_policy_version="risk-v1",
        supervision_period_ms=1_000,
        timeout_ms=30_000,
        artifact_dir=tmp_path,
    )


def test_runtime_harness_executes_contract_through_real_services(tmp_path: Path) -> None:
    clock = VirtualClock(max_time_ms=30_000)
    harness = RuntimeExperimentHarness(config=_config(tmp_path), clock=clock)
    contract = harness.create_contract()

    result = harness.submit_contract(contract)

    assert result.success is True
    assert harness.observer.contract_validator_calls >= 1
    assert harness.observer.task_executor_calls == 1
    assert harness.observer.safety_precheck_calls >= len(contract.steps)
    assert harness.observer.robot_action_calls >= len(contract.steps)
    assert harness.completion_summary() is not None
    assert harness.completed_step_ids() == [step.step_id for step in contract.steps]
    assert harness.current_mode == ControlMode.EVENT_TRIGGERED_EDGE_AUTONOMY


def test_experiment_transition_identity_survives_restart_and_excludes_artifact_path(
    tmp_path: Path,
) -> None:
    source_mode = ControlMode.PERIODIC_CLOUD_SUPERVISION
    target_mode = ControlMode.EVENT_TRIGGERED_EDGE_AUTONOMY
    first = RuntimeExperimentHarness(
        config=_config(tmp_path / "first", mode=ExperimentMode.AUTO),
        clock=VirtualClock(max_time_ms=30_000),
    )
    second = RuntimeExperimentHarness(
        config=_config(tmp_path / "second", mode=ExperimentMode.AUTO),
        clock=VirtualClock(max_time_ms=30_000),
    )
    try:
        task_id = first.create_contract().task_id
        assert second.create_contract().task_id == task_id
        request = AutoModeTransitionRequest(
            task_id=task_id,
            from_mode=source_mode,
            to_mode=target_mode,
            expected_mode_version=1,
            idempotency_key="fixed-logical-identity",
            decision_id="first-decision",
            reason="experiment boundary",
        )
        transition = first.transition_service.prepare(request)
        assert second.transition_service.prepare(request).transition_id == transition.transition_id
        first.restart_runtime()
        assert first.transition_service.prepare(request) == transition

        other_request = request.model_copy(
            update={"idempotency_key": "other-logical-identity", "decision_id": "other-decision"}
        )
        assert (
            first.transition_service.prepare(other_request).transition_id
            != transition.transition_id
        )

        legacy_request = request.model_copy(update={"idempotency_key": "legacy-identity"})
        legacy_service = ModeTransitionService(
            repository=first.auto_repo, clock=first.clock_adapter.now
        )
        legacy_transition = legacy_service.prepare(legacy_request)
        first.restart_runtime()
        assert first.transition_service.prepare(legacy_request) == legacy_transition
        assert (
            second.transition_service.prepare(legacy_request).transition_id
            != legacy_transition.transition_id
        )
    finally:
        first.close()
        second.close()
