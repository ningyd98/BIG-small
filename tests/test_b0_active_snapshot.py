"""Keep the ordinary worker's full live-source check while avoiding repeated state reads."""

import sqlite3
import threading
import time
from contextlib import closing
from dataclasses import replace
from datetime import UTC, datetime

import pytest

from cloud_edge_robot_arm.contracts.models import RobotState
from cloud_edge_robot_arm.edge.recovery.verification_router import VerificationBudget
from cloud_edge_robot_arm.repositories.event_autonomy.sqlite import SQLiteEventAutonomyRepository
from cloud_edge_robot_arm.repositories.event_autonomy.visual_bootstrap import (
    VisualBootstrapRecord,
    VisualBootstrapTransitionInput,
)
from cloud_edge_robot_arm.vision.role_models import configuration_hash
from tests.test_visual_worker_runtime import capture, plan, runtime
from tests.test_visual_worker_runtime import runtime_source as shared_runtime_source

CONNECTED = RobotState(connected=True)
runtime_source = shared_runtime_source


def test_active_check_reads_two_validated_bootstrap_snapshots(runtime_source, monkeypatch):
    owner = runtime(runtime_source)
    capture(owner, initial=True)
    owner.reserve_plan(CONNECTED)
    original_bootstrap = owner.source.event_repository.get_visual_bootstrap
    original_lease = owner._read_lease
    original_validate = owner._validate_role_sources
    reads = []

    def bootstrap(identifier):
        record = original_bootstrap(identifier)
        reads.append(("bootstrap", record.revision))
        return record

    def lease():
        value = original_lease()
        reads.append(("lease", value.attempt))
        return value

    def validate(*args, **kwargs):
        original_validate(*args, **kwargs)
        reads.append(("roles", None))

    monkeypatch.setattr(owner.source.event_repository, "get_visual_bootstrap", bootstrap)
    monkeypatch.setattr(owner, "_read_lease", lease)
    monkeypatch.setattr(owner, "_validate_role_sources", validate)
    owner.check_active(CONNECTED)
    assert [name for name, _ in reads] == ["lease", "bootstrap", "roles", "bootstrap"]
    assert reads[1][1] == reads[-1][1]


def run_with_concurrent_change(owner, monkeypatch, publish, check):
    acquire = threading.Event()
    complete = threading.Event()
    errors = []
    validate = owner._validate_role_sources

    def writer():
        try:
            assert acquire.wait(5)
            publish()
        except BaseException as error:
            errors.append(error)
        finally:
            complete.set()

    def notify_roles(*args, **kwargs):
        validate(*args, **kwargs)
        acquire.set()
        assert complete.wait(5)
        if errors:
            raise errors[0]

    thread = threading.Thread(target=writer)
    monkeypatch.setattr(owner, "_validate_role_sources", notify_roles)
    thread.start()
    try:
        check()
    finally:
        acquire.set()
        thread.join(5)
        assert not thread.is_alive()
    assert not errors


@pytest.mark.parametrize("kind", ["STOP", "RESERVE_REOBSERVATION"])
def test_active_check_rejects_terminal_state_committed_during_roles(
    runtime_source, monkeypatch, kind
):
    events = runtime_source["events"]
    if not isinstance(events, SQLiteEventAutonomyRepository):
        pytest.skip("the published update must use a distinct SQLite connection")
    owner = runtime(runtime_source)
    observation = capture(owner, initial=True)
    reason = "bootstrap_stopped"
    if kind == "RESERVE_REOBSERVATION":
        for number in (1, 2):
            plan(owner, observation, usable=False)
            observation = capture(owner, identifier=f"budget-control-{number}")
        plan(owner, observation, usable=False)
        assert owner.bootstrap.verification_state.remaining_reobservations == 0
        reason = "reobservation_exhausted"
    else:
        owner.reserve_plan(CONNECTED)
    record = owner.bootstrap
    lease = owner._read_lease()
    request = VisualBootstrapTransitionInput(
        record=record,
        kind=kind,
        event_key="source-check-concurrent-stop",
        current_lease=lease,
        robot_state=CONNECTED,
    )

    def publish():
        other = SQLiteEventAutonomyRepository(events.path)
        try:
            stopped = other.transition_visual_bootstrap_if_current(request=request)
            assert stopped and stopped.record.terminal_reason == reason
        finally:
            other.close()

    def check():
        with pytest.raises(RuntimeError, match="durable visual worker already stopped"):
            owner.check_active(CONNECTED)

    run_with_concurrent_change(owner, monkeypatch, publish, check)


def test_active_check_reads_adoption_committed_during_role_validation(runtime_source, monkeypatch):
    events = runtime_source["events"]
    if not isinstance(events, SQLiteEventAutonomyRepository):
        pytest.skip("the published update must use a distinct SQLite connection")
    owner = runtime(runtime_source)
    observation = capture(owner, initial=True)
    plan(owner, observation)
    published_hashes = []
    actual_reads = []
    read_source = events.get_visual_supervision_source_publication

    def trace_reads(task_id):
        result = read_source(task_id)
        actual_reads.append(result.digest())
        return result

    monkeypatch.setattr(events, "get_visual_supervision_source_publication", trace_reads)

    def publish():
        other = SQLiteEventAutonomyRepository(events.path)
        try:
            second = runtime(
                runtime_source | {"source": replace(owner.source, event_repository=other)}
            )
            _, publication = second.adopt_plan(CONNECTED)
            published_hashes.append(publication.digest())
        finally:
            other.close()

    def check():
        owner.check_active(CONNECTED)
        assert actual_reads and actual_reads[-1] == published_hashes[0]
        assert owner.is_adopted

    run_with_concurrent_change(owner, monkeypatch, publish, check)


@pytest.mark.parametrize("change", ["drop", "corrupt", "different_definition"])
def test_active_check_revalidates_full_snapshot_after_roles(runtime_source, monkeypatch, change):
    events = runtime_source["events"]
    if not isinstance(events, SQLiteEventAutonomyRepository):
        pytest.skip("the corruption fixture uses a distinct SQLite connection")
    owner = runtime(runtime_source)
    definition = owner.bootstrap.definition
    identifier = definition.bootstrap_id

    def publish():
        with closing(sqlite3.connect(events.path)) as other, other:
            if change == "drop":
                other.execute("DELETE FROM visual_bootstraps WHERE bootstrap_id=?", (identifier,))
            elif change == "corrupt":
                other.execute(
                    "UPDATE visual_bootstraps SET payload_json='{}' WHERE bootstrap_id=?",
                    (identifier,),
                )
            else:
                other_definition = replace(
                    definition, user_instruction="foreign software instruction"
                )
                valid_foreign = VisualBootstrapRecord.start(other_definition)
                other.execute(
                    "UPDATE visual_bootstraps SET definition_hash=?, record_hash=?, "
                    "payload_json=? WHERE bootstrap_id=?",
                    (
                        other_definition.digest(),
                        valid_foreign.digest(),
                        valid_foreign.to_json(),
                        identifier,
                    ),
                )

    def check():
        with pytest.raises((ValueError, RuntimeError)):
            owner.check_active(CONNECTED)

    run_with_concurrent_change(owner, monkeypatch, publish, check)


def test_active_check_still_rejects_a_verification_deadline_during_roles(
    runtime_source, monkeypatch
):
    original_binding = runtime_source["binding"]
    policy = original_binding.evidence()["edge_policy"]
    policy["verification_budget"]["deadline_s"] = 0.7
    short_budget = VerificationBudget(**policy["verification_budget"])
    edge = replace(original_binding.edge_snapshot, request_config_hash=configuration_hash(policy))
    bundle = replace(original_binding.bundle, edge_provider_hash=edge.digest())
    binding = replace(original_binding, bundle=bundle, edge_snapshot=edge, edge_policy=policy)
    owner = runtime(runtime_source, role_binding=binding, verification_limits=short_budget)
    deadline = owner.bootstrap.verification_state.deadline_at
    validate = owner._validate_role_sources
    assert datetime.now(UTC) < deadline

    def cross_deadline(*args, **kwargs):
        validate(*args, **kwargs)
        remaining = (deadline - datetime.now(UTC)).total_seconds()
        time.sleep(max(0.0, remaining) + 0.01)

    monkeypatch.setattr(owner, "_validate_role_sources", cross_deadline)
    with pytest.raises(RuntimeError, match="deadline exhausted"):
        owner.check_active(CONNECTED)
