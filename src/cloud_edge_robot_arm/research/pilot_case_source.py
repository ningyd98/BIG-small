"""Publish and re-read settled pilot case coverage without granting research acceptance."""

from __future__ import annotations

import json
import os
import sqlite3
import tempfile
from collections.abc import Mapping
from contextlib import closing
from datetime import datetime
from pathlib import Path
from typing import Any

from cloud_edge_robot_arm.datasets.rgbd.models import canonical_json, content_digest
from cloud_edge_robot_arm.research.cost_ledger import RequestCost
from cloud_edge_robot_arm.research.freeze_evidence import (
    _inside,
    _join_b0_cost_wire,
    _model_evidence_hash,
)
from cloud_edge_robot_arm.research.pilot_audit import read_json
from cloud_edge_robot_arm.research.protocol import file_hash
from cloud_edge_robot_arm.simulation_runtime.models import TERMINAL_STATUSES
from cloud_edge_robot_arm.vision.role_models import RoleModelBundle, RoleProviderSnapshot

CASE_SOURCE = "pilot-case-source.json"
CASE_SOURCE_PENDING = "pilot-case-source.pending.json"
CASE_SOURCE_SCHEMA = "ced.pilot-case-source.v1"
_SCOPE = "SOURCE_COVERAGE_ONLY"
_OWNER = ("job_id", "run_id", "worker_id", "lease_id", "attempt")
_CASE_ORIGINALS = (
    "episode.json",
    "policy.json",
    "commands.json",
    "fault-events.json",
    "physical-evidence.json",
    "physical-outcome.json",
    "raw_episode_v3/allocation-ledger.json",
    "raw_episode_v3/raw-artifacts.json",
)
_OPTIONAL_ORIGINALS = (
    "raw_episode_v3/raw-records.json",
    "raw_episode_v3/raw-envelope.json",
    "preplan-original-physics-v1/registration.json",
    "preplan-original-physics-v1/manifest.json",
    "preplan-original-physics-v1/operations.jsonl",
    "preplan-original-physics-v1/terminal.json",
)


class CaseSourcePending(ValueError):
    """The original writer or cost ledger has yet to close."""


def _write_once(path: Path, receipt: Mapping[str, Any]) -> None:
    raw = (canonical_json(receipt) + "\n").encode()
    with tempfile.NamedTemporaryFile(
        dir=path.parent, prefix=".pilot-case-source.", delete=False
    ) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
            try:
                os.link(temporary, path)
            except FileExistsError:
                if path.is_symlink() or path.read_bytes() != raw:
                    raise ValueError("existing pilot case source cannot be replaced") from None
        finally:
            temporary.unlink()


def _database(directory: Path, name: str) -> sqlite3.Connection:
    path = _inside(directory, name)
    if not path.is_file():
        raise CaseSourcePending("worker database is missing")
    for suffix in ("-wal", "-shm", "-journal"):
        if _inside(directory, name + suffix).exists():
            raise CaseSourcePending("worker database has an open journal")
    return sqlite3.connect(path.as_uri() + "?immutable=1&mode=ro", uri=True)


def _worker_source(
    stage: Path, assignment: Mapping[str, Any], worker: dict, episode: dict | None
) -> tuple[dict, dict]:
    if (
        worker["schema_version"] != "ced.pilot-worker-source.v1"
        or worker["scope"] != "SOURCE_CONSISTENCY_ONLY"
        or worker["pilot_assignment_hash"] != content_digest(assignment)
        or worker["database_directory"] != "worker-runtime/" + worker["run_id"]
        or type(worker["attempt"]) is not int
    ):
        raise ValueError("worker source differs from the case assignment")
    runtime = _inside(stage, worker["database_directory"])
    with closing(_database(runtime, "jobs.sqlite")) as jobs:
        [job] = jobs.execute(
            "SELECT job_id,run_id,worker_id,lease_id,attempt,status,manifest_json "
            "FROM simulation_jobs"
        )
        if job[5] not in TERMINAL_STATUSES:
            raise CaseSourcePending("original owner is still active")
        if job[:5] != tuple(worker[k] for k in _OWNER) or job[5] != worker["status"]:
            raise ValueError("original job belongs to a different worker or attempt")
        manifest = json.loads(job[6])
        if (
            manifest["pilot_assignment"] != assignment
            or manifest["compiled_scene_sha256"] != worker["compiled_scene_sha256"]
            or manifest["timeout_s"] != worker["task_timeout_s"]
        ):
            raise ValueError("original job scene or timeout does not bind this case")
        [attempt] = jobs.execute(
            "SELECT job_id,run_id,worker_id,attempt,started_at,ended_at,result "
            "FROM simulation_job_attempts"
        )
        [lease] = jobs.execute(
            "SELECT job_id,worker_id,lease_id,acquired_at,released_at FROM simulation_job_leases"
        )
        if not attempt[5] or not lease[4]:
            raise CaseSourcePending("original attempt or lease has not closed")
        if (
            attempt[:4] != (job[0], job[1], job[2], job[4])
            or lease[:3] != (job[0], job[2], job[3])
            or attempt[6] != worker["attempt_result"]
            or datetime.fromisoformat(attempt[4])
            != datetime.fromisoformat(worker["task_started_at"])
            or not (
                datetime.fromisoformat(lease[3])
                <= datetime.fromisoformat(attempt[4])
                <= datetime.fromisoformat(attempt[5])
                <= datetime.fromisoformat(lease[4])
            )
        ):
            raise ValueError("original attempt and release chronology differs")
    with closing(_database(runtime, "events.sqlite")) as events:
        bootstraps = list(events.execute("SELECT payload_json FROM visual_bootstraps"))
        adopted = None
        if bootstraps:
            [(payload,)] = bootstraps
            bootstrap = json.loads(payload)
            definition = bootstrap["definition"]
            if (
                any(definition["lease"][key] != worker[key] for key in _OWNER)
                or definition["role_bundle_hash"] != assignment["role_bundle_hash"]
                or definition["source_hashes"] != manifest["source_hashes"]
                or (episode is not None and definition["episode_id"] != episode["episode_id"])
            ):
                raise ValueError("original bootstrap belongs to a different episode or lease")
            adopted = bootstrap["adopted_original_hash"]
        originals = list(events.execute("SELECT original_hash FROM visual_original_plans"))
        publications = events.execute("SELECT count(*) FROM visual_owner_publications").fetchone()[
            0
        ]
        if adopted is not None and (adopted,) not in originals:
            raise ValueError("bootstrap adoption has no corresponding original plan")
    archive = _inside(stage, "source-hashes.json")
    if archive.is_file():
        source_hashes = read_json(archive)
        if any(
            source_hashes.get(name) != digest
            or file_hash(_inside(stage, f"source/{name}")) != digest
            for name, digest in manifest["source_hashes"].items()
        ):
            raise ValueError("archived stage code differs from original worker inventory")
    return (
        {
            **{key: worker[key] for key in _OWNER},
            "status": worker["status"],
            "attempt_result": worker["attempt_result"],
            "database_directory": worker["database_directory"],
            "source_inventory_sha256": content_digest(manifest["source_hashes"]),
            "databases": {
                name: file_hash(_inside(runtime, name)) for name in ("jobs.sqlite", "events.sqlite")
            },
        },
        {
            "bootstrap_present": bool(bootstraps),
            "adopted_hash": adopted,
            "original_plans": len(originals),
            "owner_publications": publications,
        },
    )


def _settled_cost(
    case: Path, stage: Path, row: Mapping[str, Any], assignment: Mapping[str, Any]
) -> tuple[dict, set[str]]:
    costs = read_json(_inside(case, "costs.json"))
    requests = [RequestCost.model_validate(value) for value in costs["requests"]]
    if costs.get("settlement") != "SETTLED" or any(r.status == "IN_FLIGHT" for r in requests):
        raise CaseSourcePending("model costs have not settled")
    if row.get("cost_settlement") != "SETTLED" or row.get("inflight_requests") != 0:
        raise ValueError("final row does not acknowledge the original settled cost")
    wire = read_json(_inside(case, "wire-index.json"))
    sent = [request for request in requests if request.sent_at is not None]
    if requests or wire:
        probe = read_json(_inside(stage, "role-probe/role-probe-report.json"))
        if probe["bundle_hash"] != assignment["role_bundle_hash"]:
            raise ValueError("request costs belong to a different role bundle")
        _join_b0_cost_wire(case, requests, wire, _model_evidence_hash(probe["request_settings"]))
    summary = costs["summary"]
    cloud_requests = sum(request.is_cloud_model for request in sent)
    sent_bytes = sum(request.serialized_sent_bytes for request in sent)
    received_bytes = sum(request.serialized_received_bytes for request in sent)
    if (
        summary != row["costs"]
        or summary["cloud_model_requests"] != row["cloud_requests"]
        or summary["cloud_model_requests"] != cloud_requests
        or summary["model_requests"] != len(sent)
        or row["model_calls"] != len(sent)
        or summary["application_bytes"] != sent_bytes + received_bytes
    ):
        raise ValueError("original request totals differ from the final published row")
    return (
        {
            "model_attempts": len(sent),
            "cloud_attempts": cloud_requests,
            "application_sent_bytes": sent_bytes,
            "application_received_bytes": received_bytes,
            "provider_posts": None,
        },
        {
            entry[key]
            for entry in wire
            for key in ("request_path", "response_path")
            if entry.get(key)
        },
    )


def _recompute(case: Path, assignment: Mapping[str, Any], row: Mapping[str, Any]) -> dict:
    stage = case.absolute().parent.parent
    if (
        case.absolute() != _inside(stage, "cases/" + assignment["assignment_id"])
        or row["assignment_id"] != assignment["assignment_id"]
        or row["scope"] != "REAL_RUNTIME"
        or read_json(_inside(case, "assignment.json")) != assignment
        or read_json(_inside(case, "case-result.json")) != row
    ):
        raise ValueError("published pilot case identity or final row differs")
    worker = read_json(_inside(case, "pilot-worker-source.json"))
    if row.get("worker_source") != worker:
        raise ValueError("row publishes a different worker source")
    episode_path = _inside(case, "episode.json")
    episode = read_json(episode_path) if episode_path.is_file() else None
    if episode is not None and (
        episode["episode_id"] != row["episode_id"]
        or episode["terminal_reason"] != row["terminal_reason"]
    ):
        raise ValueError("original episode terminal identity differs from published row")
    policy_path = _inside(case, "policy.json")
    if policy_path.is_file():
        policy = read_json(policy_path)
        role = policy["role_binding"]["bundle"]
        bundle = RoleModelBundle(
            RoleProviderSnapshot(**role["cloud_snapshot"]),
            role["edge_provider_id"],
            role["edge_provider_hash"],
            role["device_pipeline_hash"],
        )
        if bundle.digest() != assignment["role_bundle_hash"]:
            raise ValueError("original policy role bundle differs from the assignment")
    owner, adoption = _worker_source(stage, assignment, worker, episode)
    cost, wire = _settled_cost(case, stage, row, assignment)
    required = (
        "assignment.json",
        "case-result.json",
        "pilot-worker-source.json",
        "wire-index.json",
        "costs.json",
    )
    files = {name: file_hash(_inside(case, name)) for name in (*required, *sorted(wire))}
    missing = []
    for name in (*_CASE_ORIGINALS, *_OPTIONAL_ORIGINALS):
        path = _inside(case, name)
        if path.is_file():
            files[name] = file_hash(path)
        elif name in _CASE_ORIGINALS:
            missing.append(name)
    raw = _inside(case, "raw_episode_v3/raw-artifacts.json")
    if raw.is_file():
        for leaf, expected in read_json(raw)["file_hashes"].items():
            name = "raw_episode_v3/" + leaf
            actual = file_hash(_inside(case, name))
            if actual != expected:
                raise ValueError("original recorder artifact differs from its recorded digest")
            files[name] = actual
    archive = _inside(stage, "source-hashes.json")
    if not archive.is_file():
        missing.append("stage:source-hashes.json")
    return {
        "schema_version": CASE_SOURCE_SCHEMA,
        "scope": _SCOPE,
        "status": "PARTIAL" if missing else "RECORDED",
        "research_acceptance": "NOT_ACCEPTED",
        "assignment_sha256": content_digest(assignment),
        "role_bundle_hash": assignment["role_bundle_hash"],
        "episode_id": episode["episode_id"] if episode is not None else None,
        "terminal_reason": episode["terminal_reason"] if episode is not None else None,
        "worker": owner,
        "recorded_adoption": adoption,
        "cost": cost,
        "files": files,
        "missing": missing,
    }


def publish_case_source(case: Path, assignment: Mapping[str, Any], row: Mapping[str, Any]) -> None:
    """Seal exact original coverage after result/ledger finalization, or leave a pending record."""
    try:
        receipt = _recompute(case, assignment, row)
    except (CaseSourcePending, FileNotFoundError):
        _write_once(
            _inside(case, CASE_SOURCE_PENDING),
            {
                "schema_version": CASE_SOURCE_SCHEMA,
                "scope": _SCOPE,
                "status": "PENDING",
                "reason": "original files or settled cost are unavailable",
                "assignment_sha256": content_digest(assignment),
                "research_acceptance": "NOT_ACCEPTED",
            },
        )
        return
    _write_once(_inside(case, CASE_SOURCE), receipt)


def inspect_case_source(case: Path, assignment: Mapping[str, Any], row: Mapping[str, Any]) -> dict:
    """Re-read the original case and closed database family independently of publication."""
    receipt = read_json(_inside(case, CASE_SOURCE))
    if receipt["schema_version"] != CASE_SOURCE_SCHEMA:
        raise ValueError("unsupported pilot case source schema")
    try:
        observed = _recompute(case, assignment, row)
    except sqlite3.DatabaseError as error:
        raise ValueError("original pilot owner database is unreadable") from error
    if receipt != observed:
        raise ValueError("published pilot case source differs from the closed originals")
    return receipt
