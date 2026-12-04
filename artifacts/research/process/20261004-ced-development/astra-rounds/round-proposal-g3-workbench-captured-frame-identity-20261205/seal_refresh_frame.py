"""Bind a completed Workbench capture to one minimal RGB-D input for blind diagnosis."""

import argparse
import base64
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from cloud_edge_robot_arm.repositories.event_autonomy.visual_capture_only import (
    InitialFrameCaptureRecord,
)
from cloud_edge_robot_arm.repositories.event_autonomy.visual_owner import VisualOwnerPublicationRecord
from cloud_edge_robot_arm.repositories.event_autonomy.visual_verification import (
    camera_source_descriptor_sha256,
)
from cloud_edge_robot_arm.research.raw_episode_v3 import RawEpisodeEnvelopeV3, RawEpisodeRecordsV3
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from cloud_edge_robot_arm.vision.operational_windows import _observation_key
from cloud_edge_robot_arm.vision.raw_recorder_v3 import _digest

SCHEMA = "research.workbench.fresh-frame-blind.v1"


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def archived_file(raw, hashes, relative):
    path = raw / relative
    if not path.resolve().is_relative_to(raw.resolve()):
        raise ValueError("raw file leaves its sealed archive")
    blob = path.read_bytes()
    if sha(blob) != hashes.get(relative):
        raise ValueError(f"raw file digest differs: {relative}")
    return blob


def capture_source(archive):
    events = archive / "events.db"
    alternate = archive / "simulation/events.sqlite"
    if not events.exists() and alternate.exists():
        events = alternate
    with closing(sqlite3.connect(events.as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        rows = db.execute(
            "SELECT task_id,claim_id,status,payload_json,record_hash FROM visual_initial_frame_captures"
        ).fetchall()
        if len(rows) != 1 or rows[0][2] != "CAPTURED":
            raise ValueError("expected one completed capture-only ticket")
        task_id, claim_id, _, payload, record_hash = rows[0]
        record = InitialFrameCaptureRecord.model_validate_json(payload)
        if (
            record.digest() != record_hash
            or record.status != "CAPTURED"
            or task_id != record.origin.task_id
            or claim_id != record.origin.claim_id
        ):
            raise ValueError("ticket row identity or digest differs")
        owners = [
            VisualOwnerPublicationRecord.from_payload(json.loads(row[0]))
            for row in db.execute(
                "SELECT payload_json FROM visual_owner_publications WHERE task_id=? "
                "ORDER BY owner_revision", (task_id,)
            )
        ]
    if len(owners) != 2:
        raise ValueError("initial capture ticket lacks its two owner revisions")
    before, after = owners
    if (
        before.owner_revision != 1
        or after.owner_revision != 2
        or before.identity != after.identity
        or before.original_plan_hash != record.origin.original_plan_hash
        or before.checkpoint != after.checkpoint
        or before.checkpoint.checkpoint_hash != record.origin.initial_checkpoint_hash
        or before.digest() != record.origin.prior_publication_hash
        or after.digest() != record.produced_publication_hash
        or before.verification_budget.content_hash != record.budget_before_sha256
        or after.verification_budget.content_hash != record.budget_after_sha256
        or after.verification_budget.revision != before.verification_budget.revision + 1
        or before.verification_budget.state.remaining_reobservations
        != after.verification_budget.state.remaining_reobservations + 1
    ):
        raise ValueError("capture ticket and original owner/budget revisions differ")
    return record, after.identity


def registered_job(archive, identity):
    database = archive / "jobs.sqlite"
    alternate = archive / "simulation/jobs.sqlite"
    if not database.exists() and alternate.exists():
        database = alternate
    with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        [job] = db.execute(
            "SELECT run_id,backend,scenario_id,draft_json,manifest_json,attempt FROM simulation_jobs WHERE job_id=?",
            (identity.job_id,),
        ).fetchall()
        [worker] = db.execute(
            "SELECT worker_id FROM simulation_job_attempts WHERE job_id=? AND run_id=? AND attempt=?",
            (identity.job_id, identity.run_id, identity.attempt),
        ).fetchone()
        [lease_worker] = db.execute(
            "SELECT worker_id FROM simulation_job_leases WHERE lease_id=? AND job_id=?",
            (identity.lease_id, identity.job_id),
        ).fetchone()
    draft, manifest = json.loads(job[3]), json.loads(job[4])
    policies = draft["parameter_overrides"]
    if (
        job[:3] != (identity.run_id, "MUJOCO", "S01_NORMAL_STATIC")
        or job[5] != identity.attempt
        or worker != identity.worker_id
        or lease_worker != identity.worker_id
        or policies != manifest["normalized_config"]["parameter_overrides"]
        or policies.get("initial_frame_refresh_policy") != "CAPTURE_ONLY_V1"
    ):
        raise ValueError("registered job/attempt/lease or capture-only policy differs")
    return draft["user_instruction"]


def seal(archive, output):
    archive = archive.resolve()
    ticket, identity = capture_source(archive)
    instruction = registered_job(archive, identity)
    [raw] = archive.glob(f"**/{identity.run_id}/rgbd-attempts/{identity.lease_id}/raw_episode_v3")
    hashes = read(raw / "raw-artifacts.json")["file_hashes"]
    if read(raw / "allocation-ledger.json")["source_binding"] != "BOUND":
        raise ValueError("source recorder was never bound to the actual worker")
    archived_file(raw, hashes, "allocation-ledger.json")
    envelope = RawEpisodeEnvelopeV3.from_json(archived_file(raw, hashes, "raw-envelope.json").decode())
    raw_records = RawEpisodeRecordsV3.from_json(archived_file(raw, hashes, "raw-records.json").decode())
    if (
        envelope.identity.owner_identity != identity
        or envelope.identity.digest() != ticket.origin.raw_identity_sha256
        or raw_records.actions
    ):
        raise ValueError("bound camera records or ordinary action scope differ")
    result = ticket.captured
    assert result is not None
    by_id = {frame.acquisition_id: frame for frame in raw_records.frames}
    [first, fresh] = [by_id[key] for key in (ticket.origin.original_acquisition_id, result.acquisition_id)]
    if (
        first.input_role != "ONLINE"
        or fresh.input_role != "SOURCE"
        or first.joined_physics_observation_hash != fresh.joined_physics_observation_hash
        or len(fresh.pass_state_hashes) != 3
        or len(set(fresh.pass_state_hashes)) != 1
        or not 0 <= result.capture_upper_ns - result.capture_lower_ns < 5_000_000_000
    ):
        raise ValueError("new acquisition identity or actual capture bracket differs")
    old_observation = RGBDObservation.model_validate(first.to_payload()["observation_payload"])
    frame = fresh.to_payload()
    observation = RGBDObservation.model_validate(frame["observation_payload"])
    acquisition = {k: v for k, v in frame.items() if k not in {"identity", "file_hashes"}}
    if (
        _digest(acquisition) != result.raw_acquisition_sha256
        or _observation_key(old_observation) != ticket.origin.original_observation_sha256
        or _observation_key(observation) != result.observation_sha256
        or observation.checksum_sha256 != result.media_sha256
        or observation.frame_id != result.frame_id
        or observation.frame_id == old_observation.frame_id
        or observation.captured_at <= old_observation.captured_at
        or camera_source_descriptor_sha256(observation) != result.camera_source_sha256
    ):
        raise ValueError("ticket sensor or frame digest differs")
    for name, media in (
        ("rgb.png", base64.b64decode(observation.rgb_png_base64, validate=True)),
        ("depth.f32", base64.b64decode(observation.depth_float32_base64, validate=True)),
        ("mask.u8", observation.valid_mask_bytes()),
    ):
        relative = f"frames/{fresh.acquisition_id}/{name}"
        if archived_file(raw, hashes, relative) != media or frame["file_hashes"].get(relative) != sha(media):
            raise ValueError("observed media and retained RGB-D source differ")
    package = {
        "schema": SCHEMA,
        "instruction": instruction,
        "acquisition_id": fresh.acquisition_id,
        "observation": observation.model_dump(mode="json"),
    }
    content = (json.dumps(package, sort_keys=True, allow_nan=False) + "\n").encode()
    with output.open("xb") as target:
        target.write(content)
    return {
        "sha256": sha(content), "acquisition": fresh.acquisition_id, "source_digest": result.raw_acquisition_sha256,
        "ticket_record_sha256": ticket.digest(), "capture_window_id": result.capture_window_id,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    print(json.dumps(seal(args.archive, args.output), sort_keys=True))
