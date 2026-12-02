"""SQLite legacy bootstrap reads must retain their original source boundaries."""

import json
import sqlite3
from contextlib import closing
from unittest.mock import patch

import pytest

from cloud_edge_robot_arm.repositories.event_autonomy.sqlite import SQLiteEventAutonomyRepository
from cloud_edge_robot_arm.repositories.event_autonomy.visual_bootstrap import VisualBootstrapRecord
from tests.test_visual_bootstrap_repository import advance_capture, definition_values, request_for


@pytest.fixture
def durable_plan_wait(tmp_path):
    database = tmp_path / "events.db"
    with closing(SQLiteEventAutonomyRepository(database)) as repository:
        data = definition_values()
        current = repository.initialize_visual_bootstrap_if_absent(definition=data["definition"])
        captured, _ = advance_capture(repository, data, current)
        reserved = repository.transition_visual_bootstrap_if_current(
            request=request_for(data, captured, "RESERVE_PLAN")
        )
        assert reserved.write_disposition == "NEW_COMMIT" and reserved.record.revision == 3
        yield repository, database, reserved.record


def test_exact_row_still_selects_on_each_read_and_replays_once(durable_plan_wait):
    repository, database, original = durable_plan_wait
    key = original.definition.bootstrap_id
    selects = []
    repository._conn.set_trace_callback(selects.append)
    with patch.object(
        VisualBootstrapRecord, "from_json", wraps=VisualBootstrapRecord.from_json
    ) as decode:
        first = repository.get_visual_bootstrap(key)
        assert type(first) is VisualBootstrapRecord
        input_copy = first.to_payload()
        input_copy["revision"] = 900
        object.__setattr__(first, "_json", "{}")
        second = repository.get_visual_bootstrap(key)
        assert type(second) is VisualBootstrapRecord and first is not second
        assert second.to_json() == original.to_json() and second.digest() == original.digest()
        assert sum("SELECT * FROM visual_bootstraps WHERE" in query for query in selects) == 2
        assert decode.call_count == 1
        with closing(SQLiteEventAutonomyRepository(database)) as other:
            assert other.get_visual_bootstrap(key).to_json() == original.to_json()
        assert decode.call_count == 2


@pytest.mark.parametrize(
    "field", ("job_id", "run_id", "episode_id", "revision", "definition_hash", "record_hash")
)
def test_changed_index_still_rejects_after_valid_read(durable_plan_wait, field):
    repository, database, original = durable_plan_wait
    key = original.definition.bootstrap_id
    assert repository.get_visual_bootstrap(key).digest() == original.digest()
    with closing(sqlite3.connect(database)) as other, other:
        other.execute(f"UPDATE visual_bootstraps SET {field}=? WHERE bootstrap_id=?", (123, key))
    with pytest.raises(ValueError, match="bootstrap indexed source differs"):
        repository.get_visual_bootstrap(key)


def test_same_revision_tamper_and_rollback_keep_real_sqlite_snapshot(durable_plan_wait):
    repository, database, original = durable_plan_wait
    key = original.definition.bootstrap_id
    assert repository.get_visual_bootstrap(key).digest() == original.digest()
    payload = json.loads(original.to_json())
    request = payload["history"][-1]["request"]
    previous_hash = request["expected_record_hash"]
    request["expected_record_hash"] = ("1" if previous_hash[0] == "0" else "0") + previous_hash[1:]
    altered = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    assert len(altered) == len(original.to_json())
    with closing(sqlite3.connect(database)) as other:
        other.execute("UPDATE visual_bootstraps SET payload_json=?", (altered,))
        assert repository.get_visual_bootstrap(key).digest() == original.digest()
        other.rollback()
        assert repository.get_visual_bootstrap(key).digest() == original.digest()
        with other:
            other.execute("UPDATE visual_bootstraps SET payload_json=?", (altered,))
        with patch.object(
            VisualBootstrapRecord, "from_json", wraps=VisualBootstrapRecord.from_json
        ) as decode:
            for _ in range(2):
                with pytest.raises(ValueError, match="bootstrap current source/CAS mismatch"):
                    repository.get_visual_bootstrap(key)
            assert decode.call_count == 2


def test_same_semantics_different_raw_text_and_missing_row(durable_plan_wait):
    repository, database, original = durable_plan_wait
    key = original.definition.bootstrap_id
    assert repository.get_visual_bootstrap(key).digest() == original.digest()
    with closing(sqlite3.connect(database)) as other:
        with other:
            other.execute(
                "UPDATE visual_bootstraps SET payload_json=?", (" " + original.to_json(),)
            )
        with patch.object(
            VisualBootstrapRecord, "from_json", wraps=VisualBootstrapRecord.from_json
        ) as decode:
            result = repository.get_visual_bootstrap(key)
            assert result.to_json() == original.to_json() and decode.call_count == 1
        with other:
            other.execute("DELETE FROM visual_bootstraps WHERE bootstrap_id=?", (key,))
        assert repository.get_visual_bootstrap(key) is None
