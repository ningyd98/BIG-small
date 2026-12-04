"""Original physics for a narrowly scoped, stopped development pilot.

This graph is separate from the adopted-plan recorder. Its receipt is never a
formal stage result or a source of online action authority.
"""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from collections.abc import Mapping
from contextlib import closing
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from time import monotonic_ns
from typing import Any

from cloud_edge_robot_arm.datasets.rgbd.models import content_digest
from cloud_edge_robot_arm.research.protocol_evidence import _observation
from cloud_edge_robot_arm.research.raw_episode_v3 import _snapshot
from cloud_edge_robot_arm.simulation.mujoco.episode_evaluator import (
    CompletionCriteria,
    evaluate_evidence,
    sample_physical_observation,
)
from cloud_edge_robot_arm.vision.worker_owner import (
    pin_worker_source_inventory,
    read_visual_worker_lease,
)

DIRECTORY = "preplan-original-physics-v1"
SCHEMA = "ced.pilot-preplan-original-physics.v1"
SCOPE = "OBSERVED_PREPLAN_SOURCE_ONLY"
SOURCE_PATH = "src/cloud_edge_robot_arm/research/pilot_preplan_originals.py"
MAX_BOUNDARIES = 32768
MAX_ARTIFACT_BYTES = 96 * 1024 * 1024
_DATABASES = ("jobs.sqlite", "events.sqlite")
_STREAMS = ("registration.json", "operations.jsonl", "terminal.json")
_CASE_FILES = (
    "pilot-worker-source.json",
    "episode.json",
    "commands.json",
    "physical-outcome.json",
    "fault-events.json",
    "raw_episode_v3/allocation-ledger.json",
    "raw_episode_v3/raw-artifacts.json",
)


def _check(condition: Any, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _original(root: Path, name: str) -> Path:
    path = root / name
    _check(
        root.absolute() == root.resolve()
        and path.absolute() == path.resolve()
        and path.resolve().is_relative_to(root.resolve())
        and path.is_file(),
        f"missing or indirect original: {name}",
    )
    return path


def _file_receipt(path: Path) -> dict[str, Any]:
    size = path.stat().st_size
    _check(size <= MAX_ARTIFACT_BYTES, "preplan original exceeds size budget")
    with path.open("rb") as stream:
        return {"bytes": size, "sha256": hashlib.file_digest(stream, "sha256").hexdigest()}


def _read(root: Path, name: str) -> Any:
    path = _original(root, name)
    _check(path.stat().st_size <= MAX_ARTIFACT_BYTES, "preplan original exceeds size budget")
    return json.loads(path.read_bytes())


def _publish(path: Path, document: Any) -> None:
    temporary = path.with_name("." + path.name + ".pending")
    with temporary.open("x") as handle:
        json.dump(document, handle, sort_keys=True, allow_nan=False)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.link(temporary, path)
    temporary.unlink()


def eligible_preplan_assignment(assignment: Mapping[str, Any]) -> bool:
    return (
        str(assignment.get("assignment_id", "")).startswith("dev-")
        and str(assignment.get("stratum_id", "")).startswith("STATIC_RTT")
        and assignment.get("stage") == "development"
    )


class PilotPreplanOriginals:
    def __init__(self, directory: Path, source: Any, assignment: Mapping[str, Any], config: dict):
        self.directory = directory / DIRECTORY
        self.directory.mkdir(mode=0o700)
        _publish(
            self.directory / "partial.json", {"schema_version": SCHEMA, "status": "INCOMPLETE"}
        )
        lease = read_visual_worker_lease(
            source.job_repository,
            job_id=source.job_id,
            run_id=source.run_id,
            worker_id=source.worker_id,
            lease_id=source.lease_id,
        )
        job = source.job_repository.get_job(source.job_id)
        _check(job.manifest["pilot_assignment"] == assignment, "preplan job assignment differs")
        self.registration = {
            "schema_version": SCHEMA,
            "scope": SCOPE,
            "boot": lease.to_payload(),
            "assignment": dict(assignment),
            "assignment_sha256": content_digest(assignment),
            "compiled_scene_sha256": job.manifest["compiled_scene_sha256"],
            "source_hashes": dict(source.source_hashes),
            "config": config,
        }
        _publish(self.directory / "registration.json", self.registration)
        self.rows: list[dict[str, Any]] = []
        self.overflow = False
        self.staged = False

    def record_failure(self, error: Exception) -> None:
        try:
            _publish(
                self.directory / "unsealed-error.json",
                {"status": "INCOMPLETE", "type": type(error).__name__, "reason": str(error)[:360]},
            )
        except (ValueError, OSError):
            pass

    def observe(self, event: Any, payload: Any, purpose: str | None, frame: str | None) -> None:
        if len(self.rows) >= MAX_BOUNDARIES:
            self.overflow = True
            return
        self.rows.append(
            {
                "seq": len(self.rows) + 1,
                "operation_id": event.operation_id,
                "kind": event.kind,
                "phase": event.phase,
                "episode_id": event.episode_id,
                "step": event.physics_step,
                "sim_time_s": event.sim_time_s,
                "monotonic_ns": monotonic_ns(),
                "purpose": purpose,
                "frame": frame,
                "error_type": event.error_type,
                "payload": payload,
            }
        )

    @property
    def stop_observed(self) -> bool:
        return (
            not self.overflow
            and bool(self.rows)
            and self.rows[-1]["kind"] == "COMMAND"
            and self.rows[-1]["phase"] == "END"
            and any(row["kind"] == "RESET" and row["phase"] == "END" for row in self.rows)
        )

    def stage(
        self,
        terminal: dict[str, Any],
        outcome: Any,
        owner_lease: dict[str, Any],
        actual_compiled_asset: str,
        observer_failures: tuple[Any, ...],
    ) -> None:
        if (
            not self.stop_observed
            or outcome.success
            or outcome.executed_actions
            or observer_failures
            or self.registration["compiled_scene_sha256"] != actual_compiled_asset
        ):
            return
        with (self.directory / "operations.jsonl").open("x") as stream:
            for row in self.rows:
                stream.write(json.dumps(row, sort_keys=True, allow_nan=False) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        _publish(
            self.directory / "terminal.json",
            {
                "state": terminal,
                "owner_lease": owner_lease,
                "episode_id": outcome.episode_id,
                "terminal_reason": outcome.terminal_reason,
            },
        )
        self.staged = True

    def seal(self, runtime: Path, source_root: Path) -> None:
        if not self.staged:
            return
        case = self.directory.parent
        result = _recompute(case, runtime, source_root)
        manifest = {
            "schema_version": SCHEMA,
            "scope": SCOPE,
            "status": "COMPLETE",
            "research_acceptance": "NOT_ACCEPTED",
            "files": {name: _file_receipt(_original(self.directory, name)) for name in _STREAMS},
            "case_files": {name: _file_receipt(_original(case, name)) for name in _CASE_FILES},
            "sqlite": _database_receipts(runtime),
            "result": result,
        }
        _publish(self.directory / "manifest.json", manifest)


def _database_receipts(runtime: Path) -> dict[str, Any]:
    for name in _DATABASES:
        _check(
            not any(
                (runtime / (name + suffix)).exists() for suffix in ("-wal", "-shm", "-journal")
            ),
            "preplan SQLite originals are not closed",
        )
    return {name: _file_receipt(_original(runtime, name)) for name in _DATABASES}


def _sqlite(runtime: Path, name: str) -> sqlite3.Connection:
    return sqlite3.connect(_original(runtime, name).as_uri() + "?immutable=1&mode=ro", uri=True)


def _verify_owner(runtime: Path, reg: dict, terminal: dict, worker: dict) -> None:
    _database_receipts(runtime)
    boot = reg["boot"]
    keys = ("job_id", "run_id", "worker_id", "lease_id", "attempt")
    _check(
        all(boot[k] == terminal["owner_lease"][k] == worker[k] for k in keys)
        and reg["assignment_sha256"] == worker["pilot_assignment_hash"]
        and reg["compiled_scene_sha256"] == worker["compiled_scene_sha256"]
        and worker["status"] == worker["attempt_result"] == "FAILED",
        "terminal publication differs from original preplan job ownership",
    )
    with closing(_sqlite(runtime, "jobs.sqlite")) as db:
        _check(db.execute("PRAGMA integrity_check").fetchone() == ("ok",), "jobs database invalid")
        [(job_id, run, worker_id, lease_id, attempt, status, raw)] = db.execute(
            "SELECT job_id,run_id,worker_id,lease_id,attempt,status,manifest_json "
            "FROM simulation_jobs"
        )
        _check(
            (job_id, run, worker_id, lease_id, attempt) == tuple(boot[k] for k in keys)
            and status == "FAILED",
            "actual preplan job is foreign or not closed",
        )
        manifest = json.loads(raw)
        _check(
            manifest["pilot_assignment"] == reg["assignment"]
            and manifest["compiled_scene_sha256"] == reg["compiled_scene_sha256"]
            and manifest["source_hashes"] == reg["source_hashes"],
            "job manifest assignment/model/source differs",
        )
        [(a_job, a_run, a_index, a_worker, started, ended, result)] = db.execute(
            "SELECT job_id,run_id,attempt,worker_id,started_at,ended_at,result "
            "FROM simulation_job_attempts"
        )
        [(l_job, l_worker, l_id, acquired, expires, released)] = db.execute(
            "SELECT job_id,worker_id,lease_id,acquired_at,expires_at,released_at "
            "FROM simulation_job_leases"
        )
        _check(
            (a_job, a_run, a_index, a_worker) == (job_id, run, attempt, worker_id)
            and (l_job, l_worker, l_id) == (job_id, worker_id, lease_id)
            and bool(ended)
            and bool(released)
            and result == "FAILED"
            and datetime.fromisoformat(started) == datetime.fromisoformat(worker["task_started_at"])
            and datetime.fromisoformat(acquired)
            <= datetime.fromisoformat(started)
            <= datetime.fromisoformat(boot["observed_at"])
            <= datetime.fromisoformat(terminal["owner_lease"]["observed_at"])
            <= datetime.fromisoformat(ended)
            <= datetime.fromisoformat(released)
            < datetime.fromisoformat(expires),
            "actual preplan attempt/lease lifecycle differs",
        )
    with closing(_sqlite(runtime, "events.sqlite")) as db:
        _check(
            db.execute("PRAGMA integrity_check").fetchone() == ("ok",), "events database invalid"
        )
        [(raw,)] = db.execute("SELECT payload_json FROM visual_bootstraps")
        bootstrap = json.loads(raw)
        definition = bootstrap["definition"]
        _check(
            definition["episode_id"] == terminal["episode_id"]
            and definition["role_bundle_hash"] == reg["assignment"]["role_bundle_hash"]
            and [record["request"]["kind"] for record in bootstrap["history"]]
            == ["RESERVE_INITIAL_CAPTURE", "COMPLETE_CAPTURE", "RESERVE_PLAN"]
            and bootstrap["adopted_original_hash"] is None
            and bootstrap["planning_source_usable"] is False,
            "no-plan bootstrap boundary is unavailable",
        )
        for name in ("visual_original_plans", "visual_owner_publications", "command_acks"):
            _check(
                db.execute(f"SELECT count(*) FROM {name}").fetchone() == (0,),
                "actual owner recorded an adoption or ordinary dispatch",
            )


def _state(payload: dict, episode: str, step: int, dt: float) -> None:
    _snapshot(payload)
    _check(
        payload["episode_id"] == episode
        and payload["physics_step"] == step
        and abs(payload["sim_time_s"] - step * dt) <= 1e-9,
        "physical state does not match original step",
    )


def _verify_raw_allocation(case: Path, rows: list[dict]) -> None:
    root = case / "raw_episode_v3"
    ledger = _read(root, "allocation-ledger.json")
    artifacts = _read(root, "raw-artifacts.json")
    _check(
        ledger["actual_observed_reset"] is True
        and ledger["source_binding"] == "UNBOUND"
        and ledger["observer_failures"] == ledger["allocated_action_span_ids"] == []
        and artifacts["source_consistency"] == "INCOMPLETE"
        and ledger["backend_operation_allocations"] * 2 == len(rows),
        "ordinary v3 allocation scope or coverage differs",
    )
    fields = ("operation_id", "kind", "phase", "episode_id", "error_type")
    operations = ledger["backend_operation_ledger"]
    _check(len(operations) == len(rows), "ordinary v3 boundary count differs")
    for row, operation in zip(rows, operations, strict=True):
        _check(
            all(row[key] == operation[key] for key in fields)
            and row["step"] == operation["physics_step"],
            "preplan boundary differs from ordinary v3 allocation",
        )
    hashes = artifacts["file_hashes"]
    _check(
        hashes["allocation-ledger.json"]
        == _file_receipt(root / "allocation-ledger.json")["sha256"],
        "ordinary v3 ledger receipt differs",
    )
    for name, digest in hashes.items():
        _check(
            _file_receipt(_original(root, name))["sha256"] == digest, "v3 source frame bytes differ"
        )
    captured = set()
    for row in rows:
        if row["kind"] != "CAPTURE" or row["phase"] != "END":
            continue
        frame = row["frame"]
        _check(
            frame in ledger["allocated_acquisition_ids"] and frame not in captured,
            "preplan capture allocation differs",
        )
        captured.add(frame)
        name = f"frames/{frame}/source-frame.json"
        _check(
            name in hashes
            and row["payload"]["pass_state_hashes"] == _read(root, name)["pass_state_hashes"],
            "preplan capture source differs",
        )


def _replay(rows: list[dict], reg: dict, terminal: dict, case: Path) -> dict[str, Any]:
    _check(bool(rows) and len(rows) <= MAX_BOUNDARIES, "operation coverage unavailable")
    stack: list[dict] = []
    starts: set[int] = set()
    observations: list[dict] = []
    controls: dict[int, dict] = {}
    commands: list[dict] = []
    command_states: list[dict] = []
    captures = 0
    reset_capture = False
    episode = terminal["episode_id"]
    dt = None
    tick = -1
    for index, row in enumerate(rows, start=1):
        _check(
            row["seq"] == index
            and type(row["monotonic_ns"]) is int
            and row["monotonic_ns"] >= tick
            and row["error_type"] is None,
            "operation sequence/clock/error differs",
        )
        tick = row["monotonic_ns"]
        kind = row["kind"]
        op = row["operation_id"]
        initial = index == 1 and kind == "RESET" and row["phase"] == "BEGIN"
        _check(
            row["episode_id"] == (None if initial else episode)
            and (kind != "RESET" or initial or row["phase"] == "END"),
            "foreign episode or repeated reset",
        )
        if row["phase"] == "BEGIN":
            _check(
                type(op) is int and op not in starts and op == len(starts) + 1,
                "operation allocation differs",
            )
            if kind == "PHYSICS":
                previous = rows[index - 2]
                _check(
                    previous["kind"] == "CONTROL"
                    and previous["phase"] == "END"
                    and previous["step"] == row["step"],
                    "integration control is not adjacent",
                )
            starts.add(op)
            stack.append(row)
            continue
        _check(
            row["phase"] == "END"
            and stack
            and stack[-1]["operation_id"] == op
            and stack[-1]["kind"] == kind
            and stack[-1]["purpose"] == row["purpose"]
            and row["step"] - stack[-1]["step"] == (kind == "PHYSICS"),
            "operation BEGIN/END pairing differs",
        )
        stack.pop()
        payload = row["payload"]
        if kind == "CAPTURE":
            captures += 1
            if stack and stack[-1]["kind"] == "RESET":
                _check(row["step"] == 0 and not reset_capture, "nested reset capture differs")
                reset_capture = True
        elif kind == "RESET":
            _check(
                reset_capture and not observations and row["step"] == 0, "actual reset unavailable"
            )
            reset_metadata = payload["reset_metadata"]
            _check(
                reset_metadata["asset_hash"] == reg["compiled_scene_sha256"]
                and reset_metadata["config"] == reg["config"]
                and reset_metadata["scenario"]["scenario_id"] == reg["assignment"]["group_id"]
                and reset_metadata["scenario"]["seed"] == reg["assignment"]["physics_seed"],
                "recorded reset config/model/scene differs from registered owner",
            )
            dt = payload["physics_dt_s"]
            _check(
                0 < dt <= 0.005
                and dt == reg["config"]["physics_dt_s"]
                and payload["actuator_delay_steps"] == 0,
                "reset clock/controller changed",
            )
            observations.append(payload["physics_state"])
            _state(observations[0], episode, 0, dt)
        elif kind == "CONTROL":
            control = payload["control_state"]
            _snapshot(control, control=True)
            step = control["physics_step"]
            _check(
                dt is not None
                and control["episode_id"] == episode
                and step == len(observations)
                and step not in controls
                and abs(control["sim_time_s"] - (step - 1) * dt) <= 1e-9,
                "control step is missing, repeated, or shifted",
            )
            controls[step] = control
        elif kind == "PHYSICS":
            step = len(observations)
            _check(
                dt is not None
                and not commands
                and step in controls
                and step == row["step"]
                and row["purpose"] == ("SETTLE" if step <= 120 else "WAIT"),
                "integration lacks adjacent control or occurs outside settle/wait",
            )
            state = payload["physics_state"]
            _state(state, episode, step, dt)
            _check(
                payload["previous_state_sha256"] == content_digest(observations[-1]),
                "integration predecessor state differs",
            )
            observations.append(state)
        elif kind == "COMMAND":
            [command] = payload["command_records"]
            step = len(observations) - 1
            _check(
                dt is not None
                and command["accepted"] is True
                and command["command_seq"] == len(commands) + 1
                and command["physics_step"] == step == row["step"]
                and command["episode_id"] == episode
                and row["purpose"] == "TERMINATION",
                "non-protection dispatch in the stopped preplan scope",
            )
            commands.append(command)
            state = payload["physics_state"]
            _state(state, episode, step, dt)
            command_states.append(state)
        else:
            raise ValueError("unknown preplan backend operation")
    step = len(observations) - 1
    unused = sorted(set(controls) - set(range(1, step + 1)))
    _check(
        not stack
        and step >= 120
        and unused in ([], [step + 1])
        and captures >= 2
        and [command["type"] for command in commands] == ["hold_current_joints", "emergency_stop"]
        and not observations[-1]["estop_engaged"]
        and not command_states[0]["estop_engaged"]
        and command_states[1]["estop_engaged"]
        and command_states[1] == terminal["state"]
        and commands == _read(case, "commands.json")
        and _read(case, "fault-events.json") == [],
        "terminal latch, original operations or fault evidence differs",
    )
    criteria = CompletionCriteria("object", "target_region")
    samples = [
        sample_physical_observation(_observation(state), criteria) for state in observations[120:]
    ]
    outcome = evaluate_evidence(samples, criteria, evaluation_start_step=120)
    _check(
        content_digest(asdict(outcome)) == content_digest(_read(case, "physical-outcome.json")),
        "detached physical result does not reproduce",
    )
    episode_result = _read(case, "episode.json")
    [stop] = [
        record["action"]
        for record in episode_result["verification_records"]
        if record["layer"] == "SAFE_STOP"
    ]
    _check(
        episode_result["episode_id"] == episode
        and episode_result["status"] == "FAILED"
        and episode_result["terminal_reason"] == terminal["terminal_reason"]
        and not episode_result["online_reported_complete"]
        and episode_result["executed_actions"] == 0
        and stop["success"] is True
        and stop["details"]["physics_steps"] == 0,
        "ordinary outcome or recorded protected stop differs",
    )
    return {
        "episode_id": episode,
        "terminal_reason": terminal["terminal_reason"],
        "physical_steps": step,
        "used_controls": step,
        "unused_control_steps": unused,
        "captures": captures,
        "protective_commands": 2,
        "executed_skills": 0,
        "physical_success": outcome.success,
        "placed_stable_s": outcome.placed_stable_s,
        "source_scope": SCOPE,
    }


def _recompute(case: Path, runtime: Path, source_root: Path) -> dict[str, Any]:
    root = case / DIRECTORY
    reg = _read(root, "registration.json")
    terminal = _read(root, "terminal.json")
    _check(
        reg["schema_version"] == SCHEMA
        and reg["scope"] == SCOPE
        and eligible_preplan_assignment(reg["assignment"])
        and reg["assignment_sha256"] == content_digest(reg["assignment"]),
        "preplan registration mismatch",
    )
    from cloud_edge_robot_arm.research.pilot_worker import PILOT_WORKER_SOURCE_PATHS

    pin_worker_source_inventory(
        source_root, reg["source_hashes"], required_paths=PILOT_WORKER_SOURCE_PATHS
    )
    _verify_owner(runtime, reg, terminal, _read(case, "pilot-worker-source.json"))
    path = _original(root, "operations.jsonl")
    _check(path.stat().st_size <= MAX_ARTIFACT_BYTES, "preplan original exceeds size budget")
    rows = [json.loads(line) for line in path.read_bytes().splitlines()]
    _verify_raw_allocation(case, rows)
    return _replay(rows, reg, terminal, case)


def verify_preplan_originals(case: Path, runtime_copy: Path, source_root: Path) -> dict[str, Any]:
    """Cold read of a previously closed case and the exact copied database family."""
    root = case / DIRECTORY
    manifest = _read(root, "manifest.json")
    _check(
        manifest["schema_version"] == SCHEMA
        and manifest["scope"] == SCOPE
        and manifest["status"] == "COMPLETE"
        and manifest["research_acceptance"] == "NOT_ACCEPTED"
        and set(manifest["files"]) == set(_STREAMS)
        and set(manifest["case_files"]) == set(_CASE_FILES),
        "preplan manifest scope/inventory differs",
    )
    for parent, inventory in ((root, manifest["files"]), (case, manifest["case_files"])):
        for name, expected in inventory.items():
            _check(
                _file_receipt(_original(parent, name)) == expected, "original file receipt differs"
            )
    _check(_database_receipts(runtime_copy) == manifest["sqlite"], "owner database receipts differ")
    result = _recompute(case, runtime_copy, source_root)
    _check(result == manifest["result"], "preplan result differs from independent read")
    return manifest
