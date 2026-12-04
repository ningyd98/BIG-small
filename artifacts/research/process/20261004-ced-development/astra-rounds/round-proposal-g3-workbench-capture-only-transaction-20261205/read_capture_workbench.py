"""Cold-read the separately registered fresh and expired native Workbench arms."""

import argparse
import json
import sqlite3
from contextlib import closing
from hashlib import sha256
from math import dist
from pathlib import Path

from cloud_edge_robot_arm.repositories.event_autonomy.visual_capture_only import (
    InitialFrameCaptureRecord,
)
from cloud_edge_robot_arm.repositories.event_autonomy.visual_owner import VisualOwnerPublicationRecord
from cloud_edge_robot_arm.research.raw_episode_v3 import (
    RawEpisodeEnvelopeV3,
    RawEpisodeRecordsV3,
    validate_raw_episode_v3,
)
from cloud_edge_robot_arm.vision.raw_recorder_v3 import _digest
from cloud_edge_robot_arm.vision.operational_windows import _observation_key
from cloud_edge_robot_arm.vision.observations import RGBDObservation


def read(path):
    return json.loads(path.read_bytes())


def check(root, *, stale):
    [episode_file] = root.glob("**/visual_episode/episode.json")
    outcome = read(episode_file)
    history = outcome["verification_records"]
    raw = episode_file.parent.parent / "raw_episode_v3"
    diagnostic = read(root / "diagnostic.json")
    queued = read(root / "queued.json")
    seed = 2026120511 if stale else 2026120510
    witness = read(raw / "worker-source.json")
    assert diagnostic["job_seed"] == queued["job_seed"] == witness["assignment"]["seed"] == seed
    assert queued["manifest_seeds"] == [seed]
    assert witness["reset_metadata"]["scenario"]["seed"] == witness["reset_metadata"]["config"]["seed"] == seed
    init, reset = diagnostic["actual_simulator_initialization"]
    assert init == {"operation": "initialize", "seed": seed}
    assert reset["operation"] == "reset" and reset["seed"] == seed and reset["step"] == 0
    assert reset["episode"] == outcome["episode_id"]
    active_job = queued["job_id"]
    with closing(sqlite3.connect(f"file:{root / 'jobs.sqlite'}?mode=ro", uri=True)) as job_database:
        job_database.execute("PRAGMA query_only=ON")
        assert job_database.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        [job] = job_database.execute(
            "SELECT seed,draft_json,manifest_json,run_id,source_commit FROM simulation_jobs WHERE job_id=?",
            (active_job,),
        ).fetchall()
        assert job[0] == seed and json.loads(job[1])["seeds"] == [seed]
        assert json.loads(job[2])["normalized_config"]["seeds"] == [seed]
        assert (job[3], job[4]) == (queued["run_id"], queued["source_commit"])
        assert job_database.execute(
            "SELECT COUNT(*) FROM simulation_job_attempts WHERE job_id=?", (active_job,)
        ).fetchone() == (1,)
    assert diagnostic["actual_external_requests"] == diagnostic["software_episode_calls"] == 0
    assert diagnostic["transport_fixture_calls"] == outcome["model_calls"] == 1
    assert [row["source_only"] for row in diagnostic["camera_uses"]] == (
        [False, True] if stale else [False]
    )
    [initial] = [
        item["source_publication"] for item in history
        if item["layer"] == "WORKER_ORIGINAL_PLAN_ADOPTED"
    ]
    [clocks] = [item["checks"] for item in history if item["layer"] == "WORKER_PLAN_REPLY_CLOCK"]
    assert len(clocks) == 2 and all(clock["status"] == "VALID" for clock in clocks)
    ages = [next(age for age in clock["ages"] if age["origin"] == "plan_reply_capture") for clock in clocks]
    max_age = max(age["upper_age_ns"] for age in ages)
    assert (5_000_000_000 < max_age <= 10_000_000_000) if stale else max_age <= 5_000_000_000
    assert not outcome["physical_success"] and outcome["executed_actions"] == 0
    [stop] = [item["action"] for item in history if item["layer"] == "SAFE_STOP"]
    assert stop["success"] and stop["details"]["physics_steps"] == 0
    assert stop["state_after"]["estop_engaged"]
    expected_reason = "WORKER_CAPTURE_ONLY_COMPLETED" if stale else "WORKER_CAPTURE_ONLY_ORIGINAL_NOT_EXPIRED"
    assert outcome["terminal_reason"] == expected_reason

    ledger = read(raw / "allocation-ledger.json")
    manifest = read(raw / "raw-artifacts.json")
    assert ledger["source_binding"] == "BOUND" and not ledger["observer_failures"]
    for name, digest in manifest["file_hashes"].items():
        assert sha256((raw / name).read_bytes()).hexdigest() == digest, name
    envelope = RawEpisodeEnvelopeV3.from_json((raw / "raw-envelope.json").read_text())
    records = RawEpisodeRecordsV3.from_json((raw / "raw-records.json").read_text())
    view = validate_raw_episode_v3(envelope, records).to_payload()
    assert view == read(raw / "raw-consistency.json")
    assert view["status"] == "INVALID" and view["reasons"] == ["terminal_snapshot_mismatch"]
    assert len(records.physics) == 120 and not records.actions
    assert [row.command_payload["type"] for row in records.commands] == [
        "hold_current_joints", "emergency_stop",
    ]
    same_step = envelope.terminal_state_payload["physics_step"]
    assert same_step == 120
    assert all(row.command_payload["physics_step"] == same_step for row in records.commands)

    with closing(sqlite3.connect(f"file:{root / 'events.db'}?mode=ro", uri=True)) as database:
        database.execute("PRAGMA query_only=ON")
        assert database.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        rows = database.execute(
            "SELECT payload_json,record_hash FROM visual_initial_frame_captures"
        ).fetchall()
        publications = [
            VisualOwnerPublicationRecord.from_payload(json.loads(row[0]))
            for row in database.execute(
                "SELECT payload_json FROM visual_owner_publications ORDER BY owner_revision"
            )
        ]
        for table in ("visual_verification_routes", "visual_supervision", "command_acks"):
            assert database.execute(f"SELECT COUNT(*) FROM {table}").fetchone() == (0,)
    assert len(publications) == (2 if stale else 1)
    assert publications[0].to_payload() == initial
    assert len(rows) == int(stale)
    observable = {}
    if stale:
        [(payload, expected_hash)] = rows
        receipt = InitialFrameCaptureRecord.model_validate_json(payload)
        [stored] = [
            item["receipt"] for item in history if item["layer"] == "WORKER_INITIAL_FRAME_CAPTURE_ONLY"
        ]
        assert receipt.status == "CAPTURED" and receipt.model_dump(mode="json") == stored
        assert receipt.digest() == expected_hash
        taken = diagnostic["camera_uses"][-1]["taken_before_camera"]
        assert taken["status"] == "TAKEN" and taken["claim_id"] == receipt.origin.claim_id
        taken_payload = receipt.model_dump(mode="json") | {"captured": None, "status": "TAKEN"}
        assert InitialFrameCaptureRecord.model_validate(taken_payload).digest() == taken["record_hash"]
        assert receipt.origin.raw_identity_sha256 == envelope.identity.digest()
        before, after = publications
        assert receipt.produced_publication_hash == after.digest()
        assert receipt.origin.prior_publication_hash == before.digest()
        assert receipt.origin.initial_checkpoint_hash == before.checkpoint.checkpoint_hash
        assert after.checkpoint == before.checkpoint
        available = before.verification_budget.state.remaining_reobservations
        final_available = after.verification_budget.state.remaining_reobservations
        assert after.verification_budget.revision == before.verification_budget.revision + 1
        assert (available - final_available) == 1
        assert before.verification_budget.content_hash == receipt.budget_before_sha256
        assert after.verification_budget.content_hash == receipt.budget_after_sha256
        source = {frame.acquisition_id: frame for frame in records.frames}
        first = source[receipt.origin.original_acquisition_id]
        result = receipt.captured
        fresh = source[result.acquisition_id]
        assert first.input_role == "ONLINE" and fresh.input_role == "SOURCE"
        assert first.joined_physics_observation_hash == fresh.joined_physics_observation_hash
        first_observation = RGBDObservation.model_validate_json(json.dumps(first.to_payload()["observation_payload"]))
        new_observation = RGBDObservation.model_validate_json(json.dumps(fresh.to_payload()["observation_payload"]))
        assert first_observation.frame_id != new_observation.frame_id
        assert first_observation.captured_at < new_observation.captured_at
        assert _observation_key(first_observation) == receipt.origin.original_observation_sha256
        assert _observation_key(new_observation) == result.observation_sha256
        assert new_observation.checksum_sha256 == result.media_sha256
        assert result.capture_upper_ns - result.capture_lower_ns < 5_000_000_000
        assert result.capture_lower_ns <= taken["observed_before_original_capture_boottime_ns"]
        assert taken["observed_before_original_capture_boottime_ns"] < result.capture_upper_ns
        assert len(fresh.pass_state_hashes) == 3 and len(set(fresh.pass_state_hashes)) == 1
        selected = fresh.to_payload()
        source_payload = {key: value for key, value in selected.items() if key not in ("identity", "file_hashes")}
        assert _digest(source_payload) == result.raw_acquisition_sha256
        observable = {
            "budget_before": available,
            "budget_after": final_available,
            "capture_status": receipt.status,
            "receipt_sha256": expected_hash,
            "original_boottime_age_bounds_ns": [receipt.origin.lower_age_ns, receipt.origin.upper_age_ns],
            "capture_bracket_ns": result.capture_upper_ns - result.capture_lower_ns,
            "acquisition_ids": [first.acquisition_id, fresh.acquisition_id],
            "same_physics_state": True,
            "independent_sqlite_taken_before_camera": True,
            "taken_record_sha256": taken["record_hash"],
        }
    terminal = envelope.terminal_state_payload
    obj, region = terminal["object_position_m"][:2], terminal["region_center_m"][:2]
    assert not all(
        abs(x - y) <= radius for x, y, radius in zip(obj, region, terminal["region_half_extent_m"])
    )
    return {
        "seed": seed,
        "run_id": queued["run_id"],
        "queue_and_native_reset_seed_verified": True,
        "plan_adopted": True,
        "plan_reply_max_cloud_age_ns": max_age,
        "camera_capture_count": len(diagnostic["camera_uses"]),
        "raw_hashed_files": len(manifest["file_hashes"]),
        "raw_source_digest": view["source_digest"],
        "raw_consistency": view["status"],
        "raw_consistency_reasons": view["reasons"],
        "stop_commands": 2,
        "no_motion_skills": True,
        "placement_verified": False,
        "final_object_to_region_center_xy_m": dist(obj, region),
        "terminal_reason": expected_reason,
        "reserved_captures": len(rows),
        **observable,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fresh", type=Path)
    parser.add_argument("stale", type=Path)
    args = parser.parse_args()
    result = {"fresh": check(args.fresh, stale=False), "stale": check(args.stale, stale=True)}
    print(json.dumps(result, sort_keys=True))
