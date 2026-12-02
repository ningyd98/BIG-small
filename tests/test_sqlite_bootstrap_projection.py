"""Bounded field projections on verified, detached legacy SQLite snapshots."""

import json
from contextlib import closing
from unittest.mock import patch

import pytest

from cloud_edge_robot_arm.repositories.event_autonomy import visual_bootstrap
from cloud_edge_robot_arm.repositories.event_autonomy.sqlite import SQLiteEventAutonomyRepository
from tests import test_sqlite_bootstrap_exact_row
from tests.test_visual_bootstrap_repository import request_for

durable_plan_wait = test_sqlite_bootstrap_exact_row.durable_plan_wait


def test_hot_fields_do_not_decode_the_frame_record_and_still_select_current_row(durable_plan_wait):
    repository, _, original = durable_plan_wait
    key = original.definition.bootstrap_id
    expected = original.definition.digest(), original.verification_state, original.pending_claim_id
    statements = []
    repository._conn.set_trace_callback(statements.append)
    repository.get_visual_bootstrap(key)
    hot = repository.get_visual_bootstrap(key)
    assert type(hot) is visual_bootstrap.VisualBootstrapRecord

    load_sizes = []
    original_load = visual_bootstrap._load

    def observe(raw):
        load_sizes.append(len(raw))
        return original_load(raw)

    with patch.object(visual_bootstrap, "_load", observe):
        assert (hot.definition.digest(), hot.verification_state, hot.pending_claim_id) == expected
        actual_revision = hot.revision
        assert hot.terminal_reason is None
    assert actual_revision == original.revision
    assert sum("SELECT * FROM visual_bootstraps WHERE" in sql for sql in statements) == 2
    assert all(size < len(hot.to_json()) for size in load_sizes), load_sizes


def test_verified_projection_is_detached_and_bound_to_the_original_json(durable_plan_wait):
    repository, _, original = durable_plan_wait
    key = original.definition.bootstrap_id
    repository.get_visual_bootstrap(key)
    affected = repository.get_visual_bootstrap(key)
    changed_state = affected.verification_state
    changed_state.remaining_reobservations = 0
    changed_state.previous_conditions["unrelated"] = ("FAIL", None)
    object.__setattr__(affected.definition, "episode_id", "unrelated")
    assert affected.verification_state == original.verification_state
    assert affected.definition == original.definition
    with pytest.raises(AttributeError):
        object.__setattr__(affected._read_projection, "revision", 999)

    replaced_body = affected.to_payload()
    replaced_body["revision"] = 999
    object.__setattr__(affected, "_json", json.dumps(replaced_body))
    assert affected.revision == 999
    object.__setattr__(affected, "_json", "{}")
    with pytest.raises(KeyError, match="definition"):
        _ = affected.definition
    clean = repository.get_visual_bootstrap(key)
    assert clean.revision == original.revision and clean.definition == original.definition
    assert clean.verification_state == original.verification_state


def test_real_write_replaces_hot_fields_without_merging_snapshots(durable_plan_wait):
    repository, database, original = durable_plan_wait
    key = original.definition.bootstrap_id
    repository.get_visual_bootstrap(key)
    before = repository.get_visual_bootstrap(key)
    with closing(SQLiteEventAutonomyRepository(database)) as other:
        stopped = other.transition_visual_bootstrap_if_current(
            request=request_for({"lease": original.definition.lease}, original, "STOP")
        )
    assert stopped.write_disposition == "NEW_COMMIT"
    repository.get_visual_bootstrap(key)
    after = repository.get_visual_bootstrap(key)
    assert before.pending_claim_id == original.pending_claim_id and before.terminal_reason is None
    assert after.pending_claim_id is None and after.terminal_reason == "bootstrap_stopped"
    assert after.verification_state.exhausted_reason == "bootstrap_stopped"
    assert after.to_json() == stopped.record.to_json() and after.revision == original.revision + 1
