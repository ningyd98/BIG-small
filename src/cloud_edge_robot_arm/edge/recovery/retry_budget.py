"""RetryBudgetService — repository-driven, CAS-safe retry budget management.

Replaces the in-memory RetryBudgetManager with persistent CAS semantics.
Effective limit = min(current_step.retry_limit, skill_policy.limit,
                      task_remaining_limit, safety_policy.limit)
重试预算服务。

预算使用 repository/CAS 语义，综合步骤限制、技能策略、任务剩余额度和安全策略，防止无限重试。

"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

from cloud_edge_robot_arm.contracts.models import RecoveryBudget, TaskContract
from cloud_edge_robot_arm.repositories.event_autonomy.protocol import (
    EventAutonomyRepository,
)

if TYPE_CHECKING:
    from cloud_edge_robot_arm.edge.recovery.lifecycle import (
        RecoveryAuthorizationEvidence,
        RecoveryAuthorizationResult,
    )


class RetryBudgetService:
    """Manages retry budgets with repository-backed CAS consumption.

    Atomic consumption prevents:
    - Double-consumption from concurrent retries
    - Budget forgery on restart (persisted in repository)
    - Exceeding any applicable limit (step, skill, task, safety)
    """

    def __init__(
        self,
        *,
        repository: EventAutonomyRepository,
        safety_max_retry_limit: int = 10,
    ) -> None:
        self._repo = repository
        self._safety_max = safety_max_retry_limit
        self._contracts: dict[str, TaskContract] = {}

    def initialize(self, task_id: str, contract: TaskContract) -> RecoveryBudget:
        """Create a task pool once; a restart must retain spent quotas and deadline."""
        if task_id != contract.task_id:
            raise ValueError("retry budget task differs from its contract")
        contract = TaskContract.model_validate(contract.model_dump())
        self._contracts[task_id] = contract.model_copy(deep=True)
        step_limits = [s.retry_limit for s in contract.steps]
        per_skill = contract.failure_policy.local_retry_limit
        task_total = min(per_skill, self._safety_max)
        effective = task_total
        now = datetime.now(UTC)
        deadline = None
        if contract.command_ttl_ms is not None:
            deadline = now + timedelta(milliseconds=contract.command_ttl_ms)
        budget = RecoveryBudget(
            budget_id=f"budget-{task_id}",
            task_id=task_id,
            per_step_retry_limit=max(step_limits) if step_limits else 0,
            per_skill_retry_limit=per_skill,
            task_total_retry_limit=task_total,
            retry_count_used=0,
            task_retry_count=0,
            step_retry_counts={},
            skill_retry_counts={},
            event_retry_counts={},
            retry_cooldown_ms=500,
            retry_deadline=deadline,
            retry_backoff_policy="exponential",
            effective_retry_limit=effective,
            remaining_retries=effective,
            scene_version=contract.scene_version,
            created_at=now,
            updated_at=now,
        )
        return self._repo.initialize_retry_budget_if_absent(budget)

    def can_attempt(
        self,
        task_id: str,
        step_id: str = "",
        skill: str = "",
        event_id: str = "",
    ) -> tuple[bool, str]:
        """Check if a retry is allowed for the given task/step/skill/event."""
        budget = self._repo.get_retry_budget(task_id)
        if budget is None:
            return False, "NO_BUDGET_INITIALIZED"
        if event_id and budget.event_retry_counts.get(event_id, 0) > 0:
            return False, "EVENT_RETRY_ALREADY_CONSUMED"
        effective_limit = self._effective_limit(task_id, step_id, skill, budget)
        step_used = budget.step_retry_counts.get(step_id, 0) if step_id else 0
        skill_used = budget.skill_retry_counts.get(skill, 0) if skill else 0
        task_remaining = max(0, budget.task_total_retry_limit - budget.task_retry_count)
        step_remaining = max(0, effective_limit - step_used)
        skill_remaining = max(0, budget.per_skill_retry_limit - skill_used)
        effective_remaining = min(
            task_remaining,
            step_remaining,
            skill_remaining,
            budget.remaining_retries,
        )
        if effective_remaining <= 0:
            return False, "RETRY_BUDGET_EXHAUSTED"
        if budget.retry_deadline is not None and datetime.now(UTC) >= budget.retry_deadline:
            return False, "RETRY_DEADLINE_EXCEEDED"
        return True, "OK"

    def consume_if_available(
        self,
        task_id: str,
        step_id: str,
        skill: str,
        event_id: str = "",
    ) -> tuple[bool, RecoveryBudget | None]:
        """Atomically consume one retry via CAS in the repository.

        Only succeeds if the caller's expected retry_count matches the
        persisted value, preventing double-consumption.
        """
        budget = self._repo.get_retry_budget(task_id)
        if budget is None:
            return False, None
        allowed, _ = self.can_attempt(task_id, step_id, skill, event_id)
        if not allowed:
            return False, budget
        return self._repo.consume_retry_if_available(
            task_id=task_id,
            step_id=step_id,
            skill=skill,
            expected_count=budget.retry_count_used,
            event_id=event_id,
        )

    def consume(self, task_id: str, step_id: str = "", skill: str = "") -> RecoveryBudget | None:
        """Backward-compatible single retry consume helper."""
        consumed, budget = self.consume_if_available(task_id, step_id, skill)
        if not consumed:
            return None
        return budget

    def consume_for_recovery(
        self,
        authorization: RecoveryAuthorizationEvidence,
    ) -> RecoveryAuthorizationResult:
        """Consume retry and authorize once in the existing durable transaction.

        This is distinct from legacy retry consumption and creates no dispatch
        permission on duplicate, stale or missing source records. Repository CAS
        rechecks the actual task/step/evidence after these detached reads.
        """
        from cloud_edge_robot_arm.edge.recovery.lifecycle import (
            RecoveryAuthorizationEvidence,
            RecoveryAuthorizationResult,
        )

        if not isinstance(authorization, RecoveryAuthorizationEvidence):
            return RecoveryAuthorizationResult(
                False,
                None,
                None,
                None,
                ("typed_recovery_authorization_unavailable",),
            )
        recovery = self._repo.get_recovery(authorization.recovery_id)
        if recovery is None:
            return RecoveryAuthorizationResult(
                False,
                None,
                None,
                None,
                ("recovery_record_unavailable",),
            )
        pool = self._repo.get_verification_budget(recovery.task_id)
        retry = self._repo.get_retry_budget(recovery.task_id)
        if pool is None or retry is None:
            return RecoveryAuthorizationResult(
                False,
                recovery,
                retry,
                pool,
                ("existing_recovery_budget_unavailable",),
            )
        return self._repo.consume_retry_and_authorize_recovery_if_current(
            recovery_id=recovery.recovery_id,
            expected_recovery_revision=recovery.revision,
            expected_verification_budget_revision=pool.revision,
            expected_retry_count=retry.retry_count_used,
            step_id=recovery.step_id,
            skill=recovery.skill,
            authorization=authorization,
        )

    def record_result(
        self,
        task_id: str,
        step_id: str,
        skill: str,
        *,
        success: bool,
        error_code: str = "",
        duration_ms: int = 0,
    ) -> None:
        """Record retry result metadata for audit and recovery traceability."""
        self._repo.record_audit_event(
            task_id,
            "LOCAL_RETRY_RESULT",
            {
                "step_id": step_id,
                "skill": skill,
                "success": success,
                "error_code": error_code,
                "duration_ms": duration_ms,
            },
        )

    def get_budget(self, task_id: str) -> RecoveryBudget | None:
        """Get the current retry budget for a task from the repository."""
        return self._repo.get_retry_budget(task_id)

    def reset(self) -> None:
        """No-op — repository manages lifecycle."""
        return

    def _effective_limit(
        self,
        task_id: str,
        step_id: str,
        skill: str,
        budget: RecoveryBudget,
    ) -> int:
        contract = self._contracts.get(task_id)
        current_step_limit = budget.per_step_retry_limit
        if contract is not None and step_id:
            for step in contract.steps:
                if step.step_id == step_id:
                    current_step_limit = step.retry_limit
                    break
        skill_policy_limit = budget.per_skill_retry_limit
        if contract is not None and skill:
            skill_policy_limit = contract.failure_policy.local_retry_limit
        return min(
            current_step_limit,
            skill_policy_limit,
            budget.task_total_retry_limit,
            self._safety_max,
        )
