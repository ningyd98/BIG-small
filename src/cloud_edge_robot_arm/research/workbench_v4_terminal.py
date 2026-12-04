"""Independent, offline readback of the Workbench capture-only terminal source."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import sqlite3
import stat
import tempfile
from collections.abc import Iterator, Mapping
from contextlib import closing, contextmanager
from dataclasses import asdict, dataclass, replace
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from cloud_edge_robot_arm.experiments.reproducibility import stable_hash
from cloud_edge_robot_arm.repositories.event_autonomy.visual_bootstrap import (
    VisualBootstrapRecord,
)
from cloud_edge_robot_arm.repositories.event_autonomy.visual_capture_only import (
    InitialFrameCaptureRecord,
)
from cloud_edge_robot_arm.repositories.event_autonomy.visual_owner import (
    VisualOwnerPublicationRecord,
    original_from_payload,
)
from cloud_edge_robot_arm.research.raw_episode_v3 import RawEpisodeRecordsV3, _digest, _json, _load
from cloud_edge_robot_arm.simulation_runtime.sqlite_repository import (
    _attempt_from_row,
    _job_from_row,
    _lease_from_row,
)

if TYPE_CHECKING:
    from cloud_edge_robot_arm.research.raw_episode_v4 import RawV4Manifest
    from cloud_edge_robot_arm.vision.owner_registration import (
        VisualOriginalPlan,
        VisualOwnerIdentity,
    )


_RECEIPT = "terminal-binding-receipt.json"
_CAPTURE_WITNESS = "capture-only-witness.json"
_RECEIPT_SCHEMA = "workbench.raw-v4.terminal-binding.v1"
_FIVE_SECONDS_NS = 5_000_000_000
_DB_SUFFIXES = ("", "-wal", "-shm")
_ONLINE_EXIT = ("INITIALIZE", "ATTACH", "RESET", "SEAL", "DETACH", "SHUTDOWN")
_ASSIGNMENT_FIELDS = (
    "job_id",
    "run_id",
    "batch_id",
    "backend",
    "scenario_id",
    "control_mode",
    "seed",
    "manifest_id",
    "reproducibility_hash",
    "draft",
    "manifest",
)


@dataclass(frozen=True)
class WorkbenchV4TerminalInputs:
    """Registration and digests obtained independently from the trusted supervisor."""

    nonce: str
    generation: str
    role_bundle_sha256: str
    job_id: str
    run_id: str
    seed: int
    jobs_db: Path
    events_db: Path
    receipt_path: Path
    receipt_sha256: str
    manifest_sha256: str


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def _regular_stat(path: Path) -> os.stat_result:
    _require(path.resolve() == path.absolute(), "linked Workbench terminal source")
    info = path.stat(follow_symlinks=False)
    _require(stat.S_ISREG(info.st_mode), "regular Workbench terminal source required")
    return info


def _stamp(info: os.stat_result) -> tuple[int, int, int, int, int]:
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _file_sha(path: Path) -> str:
    before = _stamp(_regular_stat(path))
    with path.open("rb") as stream:
        _require(before == _stamp(os.fstat(stream.fileno())), "terminal source changed before read")
        result = hashlib.file_digest(stream, "sha256").hexdigest()
        _require(
            before == _stamp(os.fstat(stream.fileno())) == _stamp(_regular_stat(path)),
            "terminal source changed during read",
        )
    return result


def _family(database: Path) -> dict[str, str]:
    """Inventory all available SQLite files in the stopped writer's file family."""
    names = [suffix for suffix in _DB_SUFFIXES if os.path.lexists(str(database) + suffix)]
    _require(
        names in ([""], ["", "-wal", "-shm"]) and not os.path.lexists(str(database) + "-journal"),
        "incomplete or unsupported SQLite file family",
    )
    return {suffix: _file_sha(Path(str(database) + suffix)) for suffix in names}


def _family_stamps(database: Path, family: Mapping[str, str]) -> dict[str, list[int]]:
    return {suffix: list(_stamp(_regular_stat(Path(str(database) + suffix)))) for suffix in family}


def _copy_family(database: Path, target: Path, family: Mapping[str, str]) -> None:
    for suffix in family:
        shutil.copyfile(str(database) + suffix, str(target) + suffix)
    _require(_family(target) == family, "copied SQLite file family changed")


@contextmanager
def _open_snapshot(
    archive: Path,
    expected_family: Mapping[str, str] | None = None,
) -> Iterator[sqlite3.Connection]:
    """Read a disposable copy with recovery enabled, leaving archived SHM untouched."""
    saved = _family(archive)
    _require(
        expected_family is None or saved == expected_family,
        "preserved SQLite file family differs from receipt",
    )
    with tempfile.TemporaryDirectory(prefix="workbench-v4-cold-") as temporary:
        copy = Path(temporary) / archive.name
        _copy_family(archive, copy, saved)
        with closing(sqlite3.connect(copy.as_uri() + "?mode=ro", uri=True)) as connection:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA trusted_schema=OFF")
            connection.execute("PRAGMA query_only=ON")
            connection.execute("BEGIN")
            _require(
                [tuple(row) for row in connection.execute("PRAGMA quick_check")] == [("ok",)],
                "Workbench terminal SQLite quick_check failed",
            )
            yield connection
        _require(
            all(
                _file_sha(Path(str(copy) + suffix)) == saved[suffix]
                for suffix in ("", "-wal")
                if suffix in saved
            ),
            "query-only SQLite read changed database or WAL bytes",
        )
    _require(_family(archive) == saved, "archived SQLite file family changed during read")


def _preregistration(inputs: WorkbenchV4TerminalInputs) -> dict[str, Any]:
    _require(
        type(inputs.nonce) is str and re.fullmatch(r"[0-9a-f]{32}", inputs.nonce) is not None,
        "Workbench v4 receipt identity requires the independent nonce",
    )
    _require(
        all(
            type(item) is str and re.fullmatch(r"[0-9a-f]{64}", item) is not None
            for item in (inputs.generation, inputs.role_bundle_sha256, inputs.manifest_sha256)
        )
        and type(inputs.seed) is int,
        "Workbench v4 receipt identity requires pinned generation, role, manifest and seed",
    )
    return {
        "nonce": inputs.nonce,
        "generation_sha256": inputs.generation,
        "role_bundle_sha256": inputs.role_bundle_sha256,
        "job_id": inputs.job_id,
        "run_id": inputs.run_id,
        "seed": inputs.seed,
        "manifest_sha256": inputs.manifest_sha256,
    }


def _receipt_identity(inputs: WorkbenchV4TerminalInputs, manifest: RawV4Manifest) -> dict[str, Any]:
    prereg = _preregistration(inputs)
    identity, registration = manifest.identity, manifest.registration
    owner = identity.owner_identity
    _require(
        identity.source_kind == "ONLINE_CED"
        and registration.matches(identity)
        and registration.generation_sha256 == inputs.generation
        and identity.role_bundle_hash == inputs.role_bundle_sha256
        and identity.assignment_id == inputs.run_id == owner.run_id
        and owner.job_id == inputs.job_id,
        "Workbench v4 receipt identity differs from preregistration or raw registration",
    )
    return {
        "schema_version": _RECEIPT_SCHEMA,
        **prereg,
        "assignment_sha256": identity.assignment_hash,
        "attempt_id": identity.attempt_id,
        "episode_id": identity.episode_id,
        "owner": owner.to_payload(),
    }


def seal_workbench_v4_terminal_snapshot(
    *,
    nonce: str,
    generation: str,
    role_bundle_sha256: str,
    job_id: str,
    run_id: str,
    seed: int,
    jobs_db: Path,
    events_db: Path,
    raw_manifest_path: Path,
    capture_witness_path: Path,
    snapshot_directory: Path,
) -> WorkbenchV4TerminalInputs:
    """Seal after confirmed writer exit. Keep the returned digest outside the archive."""
    from cloud_edge_robot_arm.research.raw_episode_v4 import RawV4Manifest

    roots = (jobs_db, events_db, raw_manifest_path, capture_witness_path)
    _require(
        len({(_regular_stat(path).st_dev, _regular_stat(path).st_ino) for path in roots}) == 4,
        "Workbench terminal evidence must use distinct files",
    )
    raw_bytes = raw_manifest_path.read_bytes()
    manifest = RawV4Manifest.from_json(raw_bytes.decode())
    witness_hash = _file_sha(capture_witness_path)
    _require(
        hashlib.sha256(raw_bytes).hexdigest() == _file_sha(raw_manifest_path),
        "raw manifest changed while sealing terminal receipt",
    )

    snapshot_directory.mkdir(mode=0o700)
    archived_jobs = snapshot_directory / "jobs.sqlite"
    archived_events = snapshot_directory / "events.sqlite"
    inputs = WorkbenchV4TerminalInputs(
        nonce,
        generation,
        role_bundle_sha256,
        job_id,
        run_id,
        seed,
        archived_jobs,
        archived_events,
        snapshot_directory / _RECEIPT,
        "",
        hashlib.sha256(raw_bytes).hexdigest(),
    )
    receipt = _receipt_identity(inputs, manifest)
    before = {"jobs": _family(jobs_db), "events": _family(events_db)}
    before_stamps = {
        "jobs": _family_stamps(jobs_db, before["jobs"]),
        "events": _family_stamps(events_db, before["events"]),
    }
    _copy_family(jobs_db, archived_jobs, before["jobs"])
    _copy_family(events_db, archived_events, before["events"])
    saved_witness = snapshot_directory / _CAPTURE_WITNESS
    shutil.copyfile(capture_witness_path, saved_witness)
    for database in (archived_jobs, archived_events):
        with _open_snapshot(database):
            pass
    after = {"jobs": _family(jobs_db), "events": _family(events_db)}
    after_stamps = {
        "jobs": _family_stamps(jobs_db, after["jobs"]),
        "events": _family_stamps(events_db, after["events"]),
    }
    _require(
        before == after
        and before_stamps == after_stamps
        and witness_hash == _file_sha(capture_witness_path) == _file_sha(saved_witness)
        and inputs.manifest_sha256 == _file_sha(raw_manifest_path),
        "stopped terminal sources changed across snapshot",
    )
    receipt.update(
        sqlite_source_before=before,
        sqlite_source_after=after,
        sqlite_source_file_state_before=before_stamps,
        sqlite_source_file_state_after=after_stamps,
        sqlite_snapshots={"jobs": _family(archived_jobs), "events": _family(archived_events)},
        capture_witness_sha256=witness_hash,
    )
    data = (_json(receipt) + "\n").encode()
    with tempfile.NamedTemporaryFile(
        dir=snapshot_directory, prefix=".binding-", delete=False
    ) as stream:
        pending = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
            # Publish once, without replacing another supervisor's receipt.
            os.link(pending, inputs.receipt_path)
        finally:
            pending.unlink()
    descriptor = os.open(snapshot_directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    return replace(inputs, receipt_sha256=hashlib.sha256(data).hexdigest())


def _read_receipt(
    inputs: WorkbenchV4TerminalInputs,
    manifest: RawV4Manifest,
) -> tuple[dict[str, Any], dict[str, Any]]:
    paths = (inputs.jobs_db, inputs.events_db, inputs.receipt_path)
    _require(
        len({path.parent for path in paths}) == 1
        and tuple(path.name for path in paths) == ("jobs.sqlite", "events.sqlite", _RECEIPT),
        "distinct canonical Workbench terminal snapshot paths required",
    )
    _regular_stat(inputs.receipt_path)
    data = inputs.receipt_path.read_bytes()
    _require(
        hashlib.sha256(data).hexdigest() == inputs.receipt_sha256,
        "independent Workbench terminal receipt digest differs",
    )
    receipt = _load(data.decode())
    expected = _receipt_identity(inputs, manifest)
    _require(
        type(receipt) is dict
        and set(receipt)
        == set(expected)
        | {
            "sqlite_source_before",
            "sqlite_source_after",
            "sqlite_snapshots",
            "sqlite_source_file_state_before",
            "sqlite_source_file_state_after",
            "capture_witness_sha256",
        }
        and all(receipt[key] == value for key, value in expected.items()),
        "Workbench v4 terminal receipt identity differs",
    )
    snapshots = {"jobs": _family(inputs.jobs_db), "events": _family(inputs.events_db)}
    _require(
        snapshots
        == receipt["sqlite_source_before"]
        == receipt["sqlite_source_after"]
        == receipt["sqlite_snapshots"],
        "Workbench terminal SQLite file family differs from receipt",
    )
    states = receipt["sqlite_source_file_state_before"]
    _require(
        states == receipt["sqlite_source_file_state_after"]
        and set(states) == set(snapshots)
        and all(
            set(states[database]) == set(snapshots[database])
            and all(
                type(stamp) is list and len(stamp) == 5 and all(type(n) is int for n in stamp)
                for stamp in states[database].values()
            )
            for database in snapshots
        ),
        "stopped Workbench terminal file state differs across the snapshot",
    )
    saved_witness = inputs.receipt_path.parent / _CAPTURE_WITNESS
    _regular_stat(saved_witness)
    witness = saved_witness.read_bytes()
    _require(
        hashlib.sha256(witness).hexdigest() == receipt["capture_witness_sha256"],
        "Workbench terminal capture witness digest differs",
    )
    return receipt, _load(witness.decode())


def _only(rows: list[sqlite3.Row], reason: str) -> sqlite3.Row:
    _require(len(rows) == 1, reason)
    return rows[0]


def _jobs(
    connection: sqlite3.Connection,
    inputs: WorkbenchV4TerminalInputs,
    manifest: RawV4Manifest,
    worker_source: Mapping[str, Any],
) -> tuple[datetime, datetime, dict[str, list[dict[str, Any]]]]:
    identity = manifest.identity
    owner = identity.owner_identity
    job = _job_from_row(
        _only(
            connection.execute("SELECT * FROM simulation_jobs").fetchall(),
            "terminal snapshot must contain exactly one Workbench job",
        )
    )
    source_manifest = job.manifest
    normalized = source_manifest["normalized_config"]
    normalized_draft = dict(job.draft)
    for name in ("scenarios", "control_modes", "seeds"):
        normalized_draft[name] = sorted(job.draft[name])
    override = job.draft["parameter_overrides"]
    requested_override = {
        "raw_graph_version": "RAW_EPISODE_V4",
        "raw_graph_nonce": inputs.nonce,
        "initial_frame_refresh_policy": "CAPTURE_ONLY_V1",
        "plan_reply_age_policy": "ORIGINAL_FRAME_10S_V1",
    }
    _require(
        (job.job_id, job.run_id, job.seed) == (inputs.job_id, inputs.run_id, inputs.seed)
        and (job.backend, job.scenario_id, job.control_mode)
        == ("MUJOCO", "S01_NORMAL_STATIC", "PCSC")
        and job.batch_id == ""
        and normalized == normalized_draft
        and normalized["backend"] == job.backend
        and normalized["scenarios"] == [job.scenario_id]
        and normalized["control_modes"] == [job.control_mode]
        and normalized["seeds"] == [inputs.seed]
        and (normalized["input_mode"], normalized["execution_scope"], normalized["run_type"])
        == ("RGBD", "VISION_CLOSED_LOOP", "SINGLE")
        and all(override.get(name) == value for name, value in requested_override.items())
        and override.get("advance_physics_during_wait", False) is False,
        "terminal job assignment or Workbench v4 nonce differs from preregistration",
    )
    generation_basis = {
        "source_commit": job.source_commit,
        "source_tree_hash": job.source_tree_hash,
    }
    _require(
        re.fullmatch(r"[0-9a-f]{40}", job.source_commit) is not None
        and re.fullmatch(r"[0-9a-f]{64}", job.source_tree_hash) is not None
        and all(source_manifest[key] == value for key, value in generation_basis.items())
        and stable_hash(generation_basis) == inputs.generation
        and source_manifest["run_count"] == 1
        and job.manifest_id
        == source_manifest["manifest_id"]
        == "manifest-" + job.reproducibility_hash[:12]
        and job.reproducibility_hash
        == source_manifest["reproducibility_hash"]
        == stable_hash({"normalized_config": normalized, **generation_basis}),
        "terminal job reproducibility hash or source generation differs",
    )

    attempt = _attempt_from_row(
        _only(
            connection.execute("SELECT * FROM simulation_job_attempts").fetchall(),
            "terminal snapshot requires exactly one Workbench attempt",
        )
    )
    lease = _lease_from_row(
        _only(
            connection.execute("SELECT * FROM simulation_job_leases").fetchall(),
            "terminal snapshot requires exactly one Workbench lease",
        )
    )
    _require(
        job.status == attempt.result == "FAILED"
        and job.completed_at is not None
        and job.started_at is not None
        and job.max_attempts == job.attempt == attempt.attempt == owner.attempt == 1
        and not job.cancel_requested
        and attempt.job_id == lease.job_id == owner.job_id
        and attempt.run_id == owner.run_id
        and job.worker_id == lease.worker_id == attempt.worker_id == owner.worker_id
        and job.lease_id == lease.lease_id == owner.lease_id
        and job.lease_expires_at == lease.expires_at
        and attempt.ended_at is not None
        and lease.released_at is not None
        and lease.acquired_at
        <= attempt.started_at
        <= job.started_at
        <= min(attempt.ended_at, job.completed_at)
        <= max(attempt.ended_at, job.completed_at)
        <= lease.released_at
        < lease.expires_at
        and lease.acquired_at <= lease.heartbeat_at <= lease.released_at
        and owner.owner_epoch
        == _digest([job.job_id, job.run_id, job.worker_id, lease.lease_id, 1]),
        "terminal job, closed attempt, or released lease is not the registered Workbench owner",
    )
    assert attempt.ended_at is not None
    open_attempt = {
        "attempt": asdict(
            replace(attempt, ended_at=None, result="RUNNING", error="", artifact_paths={})
        ),
        "lease_id": lease.lease_id,
        "lease_acquired_at": lease.acquired_at.isoformat(),
    }
    assignment = {name: getattr(job, name) for name in _ASSIGNMENT_FIELDS}
    _require(
        identity.attempt_id == "attempt-" + _digest(open_attempt)
        and identity.assignment_hash == _digest(assignment)
        and worker_source["scope"] == "SOURCE_CONSISTENCY_ONLY"
        and worker_source["assignment_hash_basis"] == "simulation_job_assignment.v1"
        and worker_source["attempt_id_basis"]
        == "sha256.unique_open_simulation_attempt_and_lease.v1"
        and worker_source["cross_repository_atomicity"] is False
        and _digest(worker_source["attempt_source"]) == _digest(open_attempt)
        and _digest(worker_source["assignment"]) == identity.assignment_hash
        and _digest(worker_source["identity"]) == identity.digest()
        and _digest(worker_source["reset_metadata"]) == _digest(manifest.reset_source)
        and manifest.reset_source["scenario"]["seed"] == inputs.seed
        and manifest.reset_source["scenario"]["scenario_id"] == job.scenario_id,
        "worker source differs from independently reconstructed assignment, attempt or reset",
    )
    return lease.acquired_at, attempt.ended_at, _job_history(connection, owner)


def _job_history(
    connection: sqlite3.Connection, owner: VisualOwnerIdentity
) -> dict[str, list[dict[str, Any]]]:
    rows = connection.execute("SELECT * FROM simulation_job_events ORDER BY sequence").fetchall()
    transitions = []
    evidence: dict[str, list[dict[str, Any]]] = {}
    for sequence, row in enumerate(rows, start=1):
        _require(
            (row["job_id"], row["run_id"], row["sequence"])
            == (owner.job_id, owner.run_id, sequence),
            "terminal job history belongs to another Workbench job or is incomplete",
        )
        payload = _load(row["payload_json"])
        if row["next_status"]:
            transitions.append((row["previous_status"], row["next_status"]))
            if row["next_status"] not in {"CREATED", "QUEUED"}:
                _require(
                    (payload.get("worker_id"), payload.get("lease_id"))
                    == (owner.worker_id, owner.lease_id),
                    "terminal job history changed lease owner",
                )
        if row["event_type"] == "rgbd_episode_evidence":
            _require(row["source"] == "rgbd_visual", "foreign terminal RGB-D event source")
            evidence.setdefault(payload["layer"], []).append(payload)
    _require(
        transitions
        == [
            ("", "CREATED"),
            ("CREATED", "QUEUED"),
            ("QUEUED", "LEASED"),
            ("LEASED", "STARTING"),
            ("STARTING", "RUNNING"),
            ("RUNNING", "FINALIZING"),
            ("FINALIZING", "FAILED"),
        ],
        "terminal job history does not reconstruct one open-to-terminal Workbench attempt",
    )
    return evidence


def _evidence(events: Mapping[str, list[dict[str, Any]]], layer: str) -> dict[str, Any]:
    rows = events.get(layer, [])
    _require(len(rows) == 1, f"expected one {layer} terminal Workbench event")
    return rows[0]


def _events(
    connection: sqlite3.Connection,
    job_events: Mapping[str, list[dict[str, Any]]],
    manifest: RawV4Manifest,
    acquired: datetime,
    ended: datetime,
) -> tuple[
    VisualBootstrapRecord,
    VisualOriginalPlan,
    list[VisualOwnerPublicationRecord],
    InitialFrameCaptureRecord | None,
]:
    from cloud_edge_robot_arm.edge.recovery.lifecycle import VerificationBudgetRecord
    from cloud_edge_robot_arm.repositories.event_autonomy.visual_bootstrap import _lease
    from cloud_edge_robot_arm.vision.messages import WORKBENCH_REGISTERED_SKILLS

    identity = manifest.identity
    owner = identity.owner_identity
    bootstrap_row = _only(
        connection.execute("SELECT * FROM visual_bootstraps").fetchall(),
        "terminal events require exactly one Workbench bootstrap",
    )
    bootstrap = VisualBootstrapRecord.from_json(bootstrap_row["payload_json"])
    definition = bootstrap.definition
    _require(
        (bootstrap_row["job_id"], bootstrap_row["run_id"], bootstrap_row["episode_id"])
        == (owner.job_id, owner.run_id, identity.episode_id)
        and bootstrap_row["bootstrap_id"] == definition.bootstrap_id
        and bootstrap_row["record_hash"] == bootstrap.digest()
        and bootstrap_row["definition_hash"] == definition.digest()
        and bootstrap_row["revision"] == bootstrap.revision
        and definition.episode_id == identity.episode_id
        and definition.role_bundle_hash == identity.role_bundle_hash
        and definition.model_snapshot_hash == identity.model_snapshot_hash
        and definition.source_hashes == identity.source_hashes
        and bootstrap.terminal_reason == "original_adopted"
        and bootstrap.planning_source_usable
        and bootstrap.pending_claim_id is None,
        "terminal bootstrap identity, role, or adoption differs",
    )
    history = bootstrap.to_payload()["history"]
    _require(
        [row["request"]["kind"] if "request" in row else "PROMOTION" for row in history]
        == [
            "RESERVE_INITIAL_CAPTURE",
            "COMPLETE_CAPTURE",
            "RESERVE_PLAN",
            "COMPLETE_PLAN",
            "PROMOTION",
        ],
        "terminal bootstrap does not show one original capture, one PLAN and one adoption",
    )
    lease_history = [(definition.lease, definition.registered_at)]
    for entry in history:
        request = entry.get("request", entry.get("promotion"))
        lease_history.append(
            (_lease(request["current_lease"]), datetime.fromisoformat(entry["committed_at"]))
        )
    for lease, committed in lease_history:
        _require(
            lease.acquired_at == acquired
            and acquired <= lease.observed_at <= committed <= ended
            and lease.identity(
                episode_id=identity.episode_id,
                task_id=owner.task_id,
                plan_id=owner.plan_id,
                robot_id=owner.robot_id,
            )
            == owner,
            "bootstrap lease history differs from the terminal Workbench owner",
        )

    original_row = _only(
        connection.execute("SELECT * FROM visual_original_plans").fetchall(),
        "terminal events require exactly one adopted original PLAN",
    )
    original = original_from_payload(_load(original_row["payload_json"]))
    _require(
        original.identity == owner
        and original_row["task_id"] == owner.task_id
        and original_row["original_hash"]
        == original.digest()
        == bootstrap.to_payload()["adopted_original_hash"]
        and original_row["plan_version"] == original.contract.plan_version == 1
        and original.role_bundle_hash == identity.role_bundle_hash
        and original.source_hashes == identity.source_hashes
        and original.proposal_hash == bootstrap.proposal_hash
        and tuple(step.skill.value for step in original.contract.steps)
        == WORKBENCH_REGISTERED_SKILLS,
        "adopted original PLAN differs from the registered terminal source",
    )
    published = connection.execute(
        "SELECT * FROM visual_owner_publications ORDER BY owner_revision"
    ).fetchall()
    _require(len(published) in {1, 2}, "unexpected Workbench owner publication count")
    publications = []
    for index, row in enumerate(published, 1):
        item = VisualOwnerPublicationRecord.from_payload(_load(row["payload_json"]))
        checkpoint = item.checkpoint
        _require(
            item.identity == owner
            and row["task_id"] == owner.task_id
            and row["owner_epoch"] == owner.owner_epoch
            and row["owner_revision"] == item.owner_revision == index
            and row["state_generation"] == item.state_generation == index - 1
            and row["publication_hash"] == item.digest()
            and item.original_plan_hash == original.digest()
            and item.grounding is None
            and checkpoint.execution_state == "STARTED"
            and checkpoint.pending_step_ids == [step.step_id for step in original.contract.steps]
            and not (
                checkpoint.completed_step_ids
                or checkpoint.step_attempts
                or checkpoint.last_successful_step_id
                or checkpoint.failed_step_id
            )
            and not (item.retry_budget.task_retry_count or item.retry_budget.retry_count_used),
            "owner publication differs from the idle adopted Workbench checkpoint",
        )
        publications.append(item)
    initial, final = publications[0], publications[-1]
    adoption = _evidence(job_events, "WORKER_ORIGINAL_PLAN_ADOPTED")
    _require(
        adoption["execution_admitted"] is False
        and _digest(adoption["contract"]) == _digest(original.to_payload()["contract"])
        and _digest(adoption["source_publication"]) == _digest(initial.to_payload()),
        "jobs adoption evidence differs from event database original",
    )
    checkpoint_row = _only(
        connection.execute("SELECT * FROM execution_checkpoints").fetchall(),
        "terminal events require only the initial idle checkpoint",
    )
    _require(
        final.checkpoint == initial.checkpoint
        and checkpoint_row["task_id"] == owner.task_id
        and checkpoint_row["checkpoint_hash"] == initial.checkpoint.checkpoint_hash
        and _digest(_load(checkpoint_row["payload_json"]))
        == _digest(initial.to_payload()["checkpoint"]),
        "capture-only Workbench checkpoint changed",
    )
    for table in (
        "command_acks",
        "visual_supervision",
        "visual_verification_routes",
        "visual_local_publications_v1",
        "recovery_attempts",
    ):
        _require(
            connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0,
            "terminal event snapshot contains ordinary execution evidence",
        )
    budget_row = _only(
        connection.execute("SELECT * FROM verification_budgets").fetchall(),
        "terminal Workbench requires exactly one verification budget",
    )
    budget = VerificationBudgetRecord.from_payload(_load(budget_row["payload_json"]))
    _require(
        budget.task_id == budget_row["task_id"] == owner.task_id
        and budget.revision == budget_row["revision"] == len(publications) - 1
        and budget.content_hash == budget_row["content_hash"]
        and budget == final.verification_budget
        and bootstrap.verification_state == initial.verification_budget.state
        and budget.state.verification_rounds == 0
        and budget.state.remaining_retries == 0,
        "terminal Workbench verification budget differs from adoption and publication",
    )
    tickets = connection.execute("SELECT * FROM visual_initial_frame_captures").fetchall()
    if not tickets:
        _require(
            len(publications) == 1 and not job_events.get("WORKER_INITIAL_FRAME_CAPTURE_ONLY"),
            "missing capture ticket after a Workbench capture budget debit",
        )
        return bootstrap, original, publications, None

    row = _only(tickets, "terminal Workbench requires one capture ticket")
    ticket = InitialFrameCaptureRecord.model_validate_json(row["payload_json"])
    capture = _evidence(job_events, "WORKER_INITIAL_FRAME_CAPTURE_ONLY")
    _require(
        len(publications) == 2
        and ticket.status == row["status"] == "CAPTURED"
        and ticket.origin.task_id == row["task_id"] == owner.task_id
        and ticket.origin.claim_id == row["claim_id"]
        and ticket.digest() == row["record_hash"]
        and ticket.origin.bootstrap_id == definition.bootstrap_id
        and ticket.origin.original_plan_hash == original.digest()
        and ticket.origin.initial_checkpoint_hash == initial.checkpoint.checkpoint_hash
        and ticket.origin.prior_publication_hash == initial.digest()
        and ticket.produced_publication_hash == final.digest()
        and ticket.origin.raw_identity_sha256 == identity.digest()
        and ticket.budget_before_sha256 == initial.verification_budget.content_hash
        and ticket.budget_after_sha256 == budget.content_hash
        and budget.state
        == replace(
            initial.verification_budget.state,
            remaining_reobservations=initial.verification_budget.state.remaining_reobservations - 1,
        )
        and _digest(capture["receipt"]) == _digest(ticket.model_dump(mode="json")),
        "terminal capture ticket, budget debit, or publication differs",
    )
    return bootstrap, original, publications, ticket


def _capture_path(
    records: RawEpisodeRecordsV3,
    manifest: RawV4Manifest,
    bootstrap: VisualBootstrapRecord,
    ticket: InitialFrameCaptureRecord | None,
    witness: Mapping[str, Any],
    job_events: Mapping[str, list[dict[str, Any]]],
    seed: int,
) -> str:
    _require(
        not (records.actions or records.joins)
        and not any(
            job_events.get(name)
            for name in (
                "ACTION_STARTED",
                "SKILL_RETURN",
                "PARTIAL_SKILL_RETURN",
                "WORKER_CANONICAL_VERIFICATION",
                "WORKER_DISPATCH_NATIVE_RECHECK",
            )
        ),
        "ordinary Workbench actions or execution joins were observed",
    )
    stop = _evidence(job_events, "SAFE_STOP")
    exit_witness = witness["owner_exit"]
    _require(
        tuple(exit_witness["lifecycle"]) == _ONLINE_EXIT
        and manifest.source_lifecycle == _ONLINE_EXIT[:4]
        and type(exit_witness["attempted_faults"])
        is type(exit_witness["provenance_violations"])
        is int
        and exit_witness["attempted_faults"] == exit_witness["provenance_violations"] == 0,
        "terminal witness lacks a clean Workbench reset, seal, detach and shutdown lifecycle",
    )
    _require(
        manifest.variant == "SAFE_STOP_LATCH"
        and manifest.stop_return is not None
        and _digest(stop["action"]) == _digest(manifest.stop_return.result),
        "terminal Workbench safety return differs from the sealed raw stop",
    )
    original = bootstrap.observation
    if original is None:
        raise ValueError("terminal Workbench original observation missing")
    original_evidence = _evidence(job_events, "OBSERVATION")
    _require(
        all(
            original_evidence[name] == getattr(original, name)
            for name in ("episode_id", "observation_id", "frame_id", "checksum_sha256")
        )
        and original_evidence["ground_truth_used_for_control"] is False,
        "jobs initial observation differs from the bootstrap or uses ground truth",
    )
    model_return = _evidence(job_events, "MODEL_RETURN")
    draft = bootstrap.draft
    _require(
        draft is not None
        and model_return["call_index"] == 1
        and model_return["request_observation_id"] == original.observation_id
        and model_return["raw_text"] == draft.raw_text
        and model_return["parse_error"] == draft.parse_error
        and _digest(model_return["evidence"]) == _digest(draft.observation_evidence),
        "jobs PLAN return differs from adopted bootstrap original",
    )
    clock = _evidence(job_events, "WORKER_PLAN_REPLY_CLOCK")
    _require(
        clock["call_index"] == 1
        and [item["phase"] for item in clock["checks"]] == ["WORKER_COMPLETE", "SQLITE_COMMIT"],
        "terminal Workbench PLAN age stages differ",
    )
    for check in clock["checks"]:
        age = [item for item in check["ages"] if item["origin"] == "plan_reply_capture"]
        _require(
            check["clock"] == "CLOCK_BOOTTIME"
            and check["status"] == "VALID"
            and len(age) == 1
            and 0 <= age[0]["lower_age_ns"] <= age[0]["upper_age_ns"] <= 10_000_000_000,
            "terminal Workbench PLAN original frame was outside its age window",
        )

    cameras = witness["camera_evidence"]
    _require(
        witness["seed"] == seed
        and type(cameras) is list
        and len(cameras) == (2 if ticket else 1)
        and all(
            type(item["physics_step"]) is int and item["physics_step"] == 120 for item in cameras
        ),
        "terminal capture witness does not show the stationary Workbench camera path",
    )
    first = cameras[0]
    original_payload = original.model_dump(mode="json")
    frame = [item for item in records.frames if item.input_role == "ONLINE"]
    _require(
        first["source_only"] is False
        and first["taken"] is None
        and first["frame_id"] == original.frame_id
        and first["frame_sha256"] == original.checksum_sha256
        and len(frame) == 1
        and _digest(frame[0].observation_payload) == _digest(original_payload),
        "terminal capture witness original frame differs from the sealed ONLINE frame",
    )

    if ticket is None:
        age = witness["fresh_original_age"]
        _require(
            witness["terminal_reason"] == "WORKER_CAPTURE_ONLY_ORIGINAL_NOT_EXPIRED"
            and age["stale"] is False
            and age["observation_sha256"] == _digest(original_payload)
            and type(age["capture_window_id"]) is str
            and bool(age["capture_window_id"])
            and type(age["lower_age_ns"]) is type(age["upper_age_ns"]) is int
            and 0 <= age["lower_age_ns"] <= age["upper_age_ns"] <= _FIVE_SECONDS_NS,
            "no-ticket Workbench capture lacks independent fresh original-frame evidence",
        )
        return "ORIGINAL_FRESH_NO_TICKET"

    taken = cameras[1]["taken"]
    reconstructed_taken = InitialFrameCaptureRecord.model_validate(
        ticket.model_dump(mode="json") | {"status": "TAKEN", "captured": None}
    )
    captured = ticket.captured
    assert captured is not None  # Required by the typed CAPTURED record.
    second = cameras[1]
    result_frame = [
        item for item in records.frames if item.acquisition_id == captured.acquisition_id
    ]
    _require(
        len(result_frame) == 1
        and result_frame[0].input_role == "SOURCE"
        and result_frame[0].observation_payload is not None,
        "terminal capture result does not identify a sealed SOURCE frame",
    )
    source_frame = result_frame[0]
    source_payload = source_frame.observation_payload
    assert source_payload is not None
    from cloud_edge_robot_arm.repositories.event_autonomy.visual_verification import (
        camera_source_descriptor_sha256,
    )
    from cloud_edge_robot_arm.vision.observations import RGBDObservation

    source_observation = RGBDObservation.model_validate(source_payload)
    intervals = {item.interval_id: item for item in records.intervals}
    boundaries = (intervals[frame[0].interval_id], intervals[source_frame.interval_id])
    _require(
        all(
            item.disposition == "COMPLETE" and item.start_step == item.end_step == 120
            for item in boundaries
        )
        and source_frame.joined_physics_observation_hash is not None
        and source_frame.joined_physics_observation_hash == frame[0].joined_physics_observation_hash
        and len(source_frame.pass_state_hashes) == 3
        and len(set(source_frame.pass_state_hashes)) == 1
        and source_observation.captured_at > original.captured_at
        and captured.camera_source_sha256 == camera_source_descriptor_sha256(source_observation)
        and 0 < captured.capture_upper_ns - captured.capture_lower_ns < _FIVE_SECONDS_NS,
        "terminal capture result is not a fresh frame at the stationary acquisition boundary",
    )
    _require(
        witness["terminal_reason"] == "WORKER_CAPTURE_ONLY_COMPLETED"
        and second["source_only"] is True
        and second["frame_id"] == captured.frame_id == source_payload["frame_id"]
        and second["frame_sha256"] == captured.media_sha256 == source_payload["checksum_sha256"]
        and captured.observation_sha256 == _digest(source_payload)
        and captured.raw_acquisition_sha256
        == _digest(
            {
                key: value
                for key, value in source_frame.to_payload().items()
                if key not in {"identity", "file_hashes"}
            }
        )
        and frame[0].acquisition_id == ticket.origin.original_acquisition_id
        and original.frame_id == ticket.origin.original_frame_id
        and _digest(original_payload) == ticket.origin.original_observation_sha256
        and ticket.origin.camera_source_sha256 == bootstrap.to_payload()["camera_descriptor_hash"]
        and taken["claim_id"] == ticket.origin.claim_id
        and taken["record_hash"] == reconstructed_taken.digest()
        and type(taken["boottime_ns"]) is int
        and captured.capture_lower_ns <= taken["boottime_ns"] < captured.capture_upper_ns,
        "terminal capture ticket differs from the observed TAKEN state or sealed acquisitions",
    )
    return "CAPTURED_WITH_OBSERVED_TAKEN"


def verify_workbench_v4_terminal(
    inputs: WorkbenchV4TerminalInputs,
    manifest: RawV4Manifest,
    worker_source: Mapping[str, Any],
    *,
    records: RawEpisodeRecordsV3,
) -> dict[str, Any]:
    """Join a sealed graph to separate terminal databases and the independent witness."""
    try:
        _require(
            type(inputs) is WorkbenchV4TerminalInputs,
            "typed Workbench terminal preregistration required",
        )
        receipt, witness = _read_receipt(inputs, manifest)
        snapshots = receipt["sqlite_snapshots"]
        with _open_snapshot(inputs.jobs_db, snapshots["jobs"]) as jobs:
            acquired, ended, job_events = _jobs(jobs, inputs, manifest, worker_source)
        with _open_snapshot(inputs.events_db, snapshots["events"]) as events:
            bootstrap, original, publications, ticket = _events(
                events,
                job_events,
                manifest,
                acquired,
                ended,
            )
        outcome = _capture_path(
            records, manifest, bootstrap, ticket, witness, job_events, inputs.seed
        )
    except (AttributeError, IndexError, KeyError, OSError, TypeError, sqlite3.Error) as error:
        raise ValueError(f"invalid Workbench terminal source ({type(error).__name__})") from error
    return {
        "scope": "ONLINE_CED_WORKBENCH_CAPTURE_ONLY_TERMINAL_SOURCE",
        "receipt_sha256": inputs.receipt_sha256,
        "job_status": "FAILED",
        "attempt_id": manifest.identity.attempt_id,
        "attempt_closed_at": ended.isoformat(),
        "lease_acquired_at": acquired.isoformat(),
        "lease_released": True,
        "cross_repository_atomicity": False,
        "original_plan_sha256": original.digest(),
        "owner_publications": len(publications),
        "ordinary_skill_count": 0,
        "capture_outcome": outcome,
    }
