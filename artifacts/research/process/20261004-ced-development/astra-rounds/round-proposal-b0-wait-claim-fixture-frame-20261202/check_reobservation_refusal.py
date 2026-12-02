"""Verify the exact refusal of a duplicate-frame reobservation on SQLite."""

import argparse
import json
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

from tests.test_visual_bootstrap_repository import (
    advance_capture,
    complete_unusable_plan,
    definition_values,
    frame,
    request_for,
)

from cloud_edge_robot_arm.repositories.event_autonomy.sqlite import SQLiteEventAutonomyRepository
from cloud_edge_robot_arm.repositories.event_autonomy.visual_bootstrap import (
    _camera_hash,
    derive_bootstrap,
)


def run(output):
    output.mkdir(mode=0o700)
    database = output / "claims.sqlite"
    with (
        closing(SQLiteEventAutonomyRepository(database)) as reader,
        closing(SQLiteEventAutonomyRepository(database)) as writer,
    ):
        data = definition_values()
        first = writer.initialize_visual_bootstrap_if_absent(data["definition"])
        captured, observation = advance_capture(writer, data, first)
        unusable = complete_unusable_plan(writer, data, captured, observation)
        reserved = writer.transition_visual_bootstrap_if_current(
            request=request_for(data, unusable, "RESERVE_REOBSERVATION")
        )
        assert reserved.write_disposition == "NEW_COMMIT"
        key = first.definition.bootstrap_id
        before = reader.get_visual_bootstrap(key)
        claim = before.to_payload()["pending"]
        duplicate = frame(identifier=observation.frame_id)
        assert duplicate.frame_id == observation.frame_id
        assert duplicate.captured_at > observation.captured_at
        assert duplicate.captured_at >= datetime.fromisoformat(claim["claimed_at"])
        assert duplicate.episode_id == observation.episode_id
        assert claim["effect"] == "CAPTURE"
        request = request_for(
            data, before, "COMPLETE_CAPTURE", claim_id=claim["claim_id"], observation=duplicate
        )
        assert (
            _camera_hash(request.to_payload()["observation"])
            == before.to_payload()["camera_descriptor_hash"]
        )
        refusal = "new capture/frame/calibration camera source required"
        try:
            derive_bootstrap(before, request, now=datetime.now(UTC))
        except ValueError as error:
            assert str(error) == refusal
        else:
            raise AssertionError("direct derivation accepted a duplicate frame")
        assert writer.transition_visual_bootstrap_if_current(request=request) is None
        after = reader.get_visual_bootstrap(key)
        assert after is not before
        assert after.to_json() == before.to_json() == reserved.record.to_json()
        assert after.revision == before.revision and after.pending_claim_id == claim["claim_id"]
    receipt = {
        "direct_refusal": refusal,
        "sqlite_result": None,
        "reserved_pending_revision": before.revision,
        "independent_read_after_refusal_matches_before": True,
    }
    with (output / "result.json").open("x") as stream:
        json.dump(receipt, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    run(parser.parse_args().output)
