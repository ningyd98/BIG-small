"""Exercise the WAIT pending read against independent SQLite connections."""

import argparse
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

from check_link_window import support
from tests.test_visual_bootstrap_repository import (
    advance_capture,
    complete_unusable_plan,
    definition_values,
    frame,
    request_for,
)

from cloud_edge_robot_arm.repositories.event_autonomy.sqlite import SQLiteEventAutonomyRepository
from cloud_edge_robot_arm.repositories.event_autonomy.visual_bootstrap import VisualBootstrapRecord


def pending(record):
    if hasattr(VisualBootstrapRecord, "pending_claim"):
        return record.pending_claim
    return record.to_payload()["pending"]


def compare_records(reader, writer, database):
    data = definition_values()
    key = data["definition"].bootstrap_id
    observed = {}
    selects = []
    reader._conn.set_trace_callback(selects.append)

    def transition(record, action, **changes):
        result = writer.transition_visual_bootstrap_if_current(
            request=request_for(data, record, action, **changes)
        )
        assert result.write_disposition == "NEW_COMMIT"
        return result.record

    def check(label, expected):
        selects.clear()
        cold = reader.get_visual_bootstrap(key)
        hot = reader.get_visual_bootstrap(key)
        assert cold is not hot and cold.to_json() == hot.to_json() == expected.to_json()
        assert pending(cold) == pending(hot) == expected.to_payload()["pending"]
        assert sum("SELECT * FROM visual_bootstraps WHERE" in sql for sql in selects) == 2
        claim = pending(hot)
        observed[label] = {"effect": claim["effect"] if claim else None, "revision": hot.revision}
        return hot

    initial = writer.initialize_visual_bootstrap_if_absent(data["definition"])
    check("initial", initial)
    captured_claim = transition(initial, "RESERVE_INITIAL_CAPTURE")
    check("capture_pending", captured_claim)
    observation = frame()
    captured = transition(
        captured_claim,
        "COMPLETE_CAPTURE",
        claim_id=captured_claim.pending_claim_id,
        observation=observation,
    )
    first_plan = transition(captured, "RESERVE_PLAN")
    older = check("plan_pending", first_plan)
    claim = pending(older)
    try:
        claim["effect"] = "CAPTURE"
    except TypeError:
        pass
    assert pending(older)["effect"] == "PLAN"

    # A detached object whose raw JSON no longer matches its verified snapshot
    # must use its own payload rather than the verified values.
    detached = reader.get_visual_bootstrap(key)
    raw = detached.to_payload()
    raw["pending"] = None
    object.__setattr__(detached, "_json", json.dumps(raw))
    assert pending(detached) is None and pending(older)["effect"] == "PLAN"

    token = "f" * 64
    raw = first_plan.to_payload()
    assert raw["pending"]["claim_id"] != token
    raw["pending"]["claim_id"] = token
    with closing(sqlite3.connect(database, timeout=3)) as alter:
        update = "UPDATE visual_bootstraps SET payload_json=? WHERE bootstrap_id=?"
        alter.execute(update, (json.dumps(raw), key))
        assert pending(reader.get_visual_bootstrap(key)) == pending(older)
        alter.commit()
        for _ in range(2):
            try:
                reader.get_visual_bootstrap(key)
            except ValueError as error:
                assert str(error) == "bootstrap history does not reproduce exact record state"
            else:
                raise AssertionError("reader accepted a changed durable claim")
        with alter:
            alter.execute(update, (first_plan.to_json(), key))
    check("original_restored", first_plan)
    stopped = transition(first_plan, "STOP")
    check("terminal", stopped)
    assert pending(older) == first_plan.to_payload()["pending"]
    assert reader.get_visual_bootstrap(key).to_json() == stopped.to_json()
    observed["controls"] = [
        "current_row_selected_each_time",
        "cached_pending_is_immutable_or_detached",
        "changed_detached_json_uses_current_payload",
        "uncommitted_update_invisible",
        "committed_changed_claim_rejected_twice",
        "terminal_does_not_rewrite_previous_snapshot",
    ]
    return observed


def compare_valid_claim_change(reader, writer):
    data = definition_values()
    starting = writer.initialize_visual_bootstrap_if_absent(data["definition"])
    captured, observation = advance_capture(writer, data, starting, identifier="initial-wait-frame")
    unusable = complete_unusable_plan(writer, data, captured, observation)
    reserve_event, completion_event = [
        event["request"] for event in unusable.to_payload()["history"][-2:]
    ]
    assert reserve_event["kind"] == "RESERVE_PLAN" and completion_event["kind"] == "COMPLETE_PLAN"
    old_claim = completion_event["claim_id"]
    assert old_claim
    key = data["definition"].bootstrap_id
    reader.get_visual_bootstrap(key)
    finished = reader.get_visual_bootstrap(key)
    assert pending(finished) is None
    recaptured, fresh = advance_capture(
        writer, data, unusable, kind="RESERVE_REOBSERVATION", identifier="fresh-wait-frame"
    )
    assert fresh.frame_id != observation.frame_id
    request = request_for(data, recaptured, "RESERVE_PLAN")
    result = writer.transition_visual_bootstrap_if_current(request=request)
    assert result.write_disposition == "NEW_COMMIT"
    reader.get_visual_bootstrap(key)
    current = reader.get_visual_bootstrap(key)
    assert pending(current)["effect"] == "PLAN"
    assert pending(current)["claim_id"] == result.record.pending_claim_id
    assert pending(current)["claim_id"] != old_claim
    assert pending(finished) is None and current.revision > finished.revision
    return {
        "prior_revision": finished.revision,
        "new_revision": current.revision,
        "plan_claim_changed": True,
    }


def run(output):
    sys.addaudithook(support.no_network)
    output.mkdir(mode=0o700)
    cases = output / "claims.sqlite"
    with (
        closing(SQLiteEventAutonomyRepository(cases)) as reader,
        closing(SQLiteEventAutonomyRepository(cases)) as writer,
    ):
        result = compare_records(reader, writer, cases)
    transition = output / "change.sqlite"
    with (
        closing(SQLiteEventAutonomyRepository(transition)) as reader,
        closing(SQLiteEventAutonomyRepository(transition)) as writer,
    ):
        result["new_claim_from_second_connection"] = compare_valid_claim_change(reader, writer)
    with (output / "result.json").open("x") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    run(parser.parse_args().output)
