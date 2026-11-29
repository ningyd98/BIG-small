"""Independent, read-only checks of the recovery wall receipt's file envelope."""

from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

from cloud_edge_robot_arm.datasets.rgbd.models import canonical_json, safe_component


def _object(pairs: list[tuple[str, Any]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _finite(text: str) -> float:
    value = float(text)
    if not math.isfinite(value):
        raise ValueError("nonfinite JSON number")
    return value


def _json(data: bytes) -> Any:
    return json.loads(
        data.decode("utf-8"), object_pairs_hook=_object, parse_constant=_finite, parse_float=_finite
    )


def _parse(data: bytes) -> dict:
    value = _json(data)
    if not isinstance(value, dict):
        raise ValueError("expected a JSON object")
    return value


def _plain(path: Path) -> None:
    if (
        not path.is_absolute()
        or ".." in path.parts
        or any(part.is_symlink() for part in (path, *path.parents))
    ):
        raise ValueError(f"expected an absolute nonsymlink path: {path}")


def _file(path: Path) -> bytes:
    _plain(path)
    if not path.is_file():
        raise ValueError(f"missing or nonregular receipt input: {path.name}")
    return path.read_bytes()


def _same(value: Any, expected: Any, label: str) -> None:
    # JSON type identity matters for attempt and counter fields (true != 1).
    if canonical_json(value) != canonical_json(expected):
        raise ValueError(f"{label} differs")


def verify_recovery_wall_receipt(output: Path, plan: dict) -> dict:
    """Verify against the caller's independently obtained preflight allocation.

    This layer authenticates file relationships relative to that trusted plan.
    It does not qualify an episode or infer an elapsed time from a summary.
    """
    report = {
        "envelope_verified": False,
        "journal_records": 0,
        "wall_timing": "NOT_VERIFIED",
        "physical_proof": "NOT_VERIFIED",
        "development_eligible": False,
        "formal_wall_accepted": False,
        "g4_measured": False,
        "reason": None,
    }
    try:
        output = output.absolute()
        _plain(output)
        assignment = safe_component(plan["row"]["assignment_id"])
        attempt, protocol = plan["attempt"], plan["protocol_hash"]
        if (
            type(attempt) is not int
            or not 1 <= attempt <= 5
            or not re.fullmatch("[a-f0-9]{64}", protocol)
        ):
            raise ValueError("invalid expected attempt or protocol hash")
        directory = Path(plan["allocation_directory"])
        if "input_directory" in plan:
            inputs = Path(plan["input_directory"])
            _plain(inputs)
            if directory != inputs / "allocations":
                raise ValueError("allocation directory differs from frozen inputs")
        ledger = directory / f"{assignment}-attempt-{attempt}.json"
        expected = {
            "assignment_id": assignment,
            "attempt": attempt,
            "protocol_hash": protocol,
            "output": str(output),
        }
        allocation_bytes = _file(ledger)
        _same(_parse(allocation_bytes), {**expected, "state": "ALLOCATED"}, "canonical allocation")
        binding = {
            **expected,
            "allocation_path": str(ledger),
            "sha256": hashlib.sha256(allocation_bytes).hexdigest(),
        }

        journal_path = output / "raw-wall-checks.jsonl"
        _plain(journal_path)
        if not journal_path.is_file():
            raise ValueError("wall journal missing or nonregular")
        digest = hashlib.sha256()
        records = []
        startup = begin = end = finish = terminal_check = episode = None
        with journal_path.open("rb") as stream:
            for number, line in enumerate(stream, 1):
                digest.update(line)
                if not line.endswith(b"\n"):
                    raise ValueError(f"unterminated journal row {number}")
                row = _parse(line)
                _same(row["record_seq"], number, "journal ordinal")
                kind, payload = row["kind"], row["payload"]
                if not isinstance(payload, dict) or finish is not None:
                    raise ValueError("invalid payload or records beyond FINISH")
                if number == 1:
                    if kind != "OWNER_START":
                        raise ValueError("missing OWNER_START")
                    _same(payload["allocation"], binding, "owner allocation")
                    startup = payload
                elif kind == "FAULT_BEGIN" and begin is None:
                    begin = payload
                elif kind == "FAULT_END" and begin is not None and end is None:
                    end = payload
                elif kind == "CHECK":
                    if payload["kind"] == "TERMINAL":
                        if terminal_check is not None:
                            raise ValueError("duplicate terminal check")
                        terminal_check = payload
                elif kind == "FINISH":
                    finish = payload
                elif kind not in {
                    "BACKEND_BIND_FAILED",
                    "FAULT_BEGIN_FAILED",
                    "FAULT_END_FAILED",
                    "CHECK_FAILED",
                    "EXECUTION_FAILED",
                    "INCOMPLETE",
                    "JOURNAL_FAILED",
                }:
                    raise ValueError(f"unexpected journal record {kind} at {number}")
                if kind in {"FAULT_BEGIN", "FAULT_END", "CHECK"}:
                    identity = payload["episode_id"]
                    if (
                        not isinstance(identity, str)
                        or not identity
                        or (episode is not None and identity != episode)
                    ):
                        raise ValueError(f"episode identity changed at {number}")
                    episode = identity
                records.append((kind, payload))
                report["journal_records"] = number

        if startup is None or begin is None or finish is None:
            raise ValueError("missing startup, fault BEGIN or final FINISH")
        start_bytes = _file(output / "wall-start.json")
        _same(_parse(start_bytes), {**startup, "fault_begin": begin}, "durable BEGIN")
        terminal = _parse(_file(output / "wall-terminal.json"))
        _same(terminal["schema_version"], "r07.recovery-wall.terminal.v1", "terminal schema")
        _same(terminal["journal_sha256"], digest.hexdigest(), "journal SHA256")
        _same(terminal["start_sha256"], hashlib.sha256(start_bytes).hexdigest(), "start SHA256")
        _same({key: terminal[key] for key in startup}, startup, "terminal owner")
        _same(terminal["fault_begin"], begin, "terminal BEGIN")
        _same(terminal["fault_end"], end, "terminal END")
        _same(terminal["terminal"], terminal_check, "terminal observation")
        _same(finish, {"terminal": terminal_check, "failure": terminal["failure"]}, "final FINISH")
        report["envelope_verified"] = True
        report.update(_check_timing(output, plan, records, terminal))
    except (ValueError, OSError, KeyError, TypeError, OverflowError, RecursionError) as exc:
        report["reason"] = f"{type(exc).__name__}: {exc}"
    return report


def _uint(value: Any, label: str) -> int:
    if type(value) is not int or value < 0:
        raise ValueError(f"invalid nonnegative integer: {label}")
    return value


def _jsonl(path: Path):
    _plain(path)
    if not path.is_file():
        raise ValueError(f"missing or nonregular input: {path.name}")
    with path.open("rb") as stream:
        for line in stream:
            if not line.endswith(b"\n"):
                raise ValueError(f"incomplete row in {path.name}")
            yield _parse(line)


def _clock_origin(startup: dict, plan: dict) -> str:
    _same(startup["scope"], "r07.recovery-wall.development.v1", "clock scope")
    _same(startup["clock_api"], "time.clock_gettime_ns(time.CLOCK_BOOTTIME)", "clock API")
    _same(startup["clock_id"], 7, "clock id")
    _same(startup["clock_semantics"], "LINUX_BOOTTIME_INCLUDES_SUSPEND", "clock semantics")
    _same(startup["formal_accepted"], False, "formal flag")
    identity = startup["identity"]
    if (
        not _uint(identity["pid"], "pid")
        or not isinstance(identity["process_start_ticks"], str)
        or not re.fullmatch(r"[0-9]+", identity["process_start_ticks"])
    ):
        raise ValueError("invalid process identity")
    for key in ("boot_id", "time_namespace", "app_nonce"):
        if not isinstance(identity[key], str) or not identity[key]:
            raise ValueError("incomplete clock identity")
    if (
        not isinstance(identity["time_namespace_offsets"], str)
        or not identity["time_namespace_offsets"]
        or not isinstance(startup["renderer_lease_nonce"], str)
        or not re.fullmatch(r"[0-9a-f]{64}", startup["renderer_lease_nonce"])
    ):
        raise ValueError("missing clock namespace or lease")
    if startup["cpu_scripted"] is True:
        _same(startup["actual_authority"], False, "CPU authority")
        _same(
            startup["platform_evidence"],
            {"CPU_ONLY": True, "actual_platform_probe": False},
            "CPU platform",
        )
        return "FIXTURE_CLOCK_CONSISTENT"
    _same(startup["cpu_scripted"], False, "CPU flag")
    _same(startup["actual_authority"], True, "recorded authority")
    if not re.fullmatch("[0-9a-f]{64}", identity["app_nonce"]):
        raise ValueError("invalid actual process nonce")
    if "input_directory" not in plan:
        raise ValueError("missing frozen input directory for recorded clock")
    platform = startup["platform_evidence"]
    pinned = "1f7dd09001b4b288a81ccdf44adb2682ffeecd8276c82ea59dc525c5888cf7f6"
    local = (
        Path(__file__).resolve().parents[3]
        / "artifacts/research/process/20261004-ced-development/astra-repair-execution"
        / "R07/producer/recovery-wall/implementation/task1/platform-evidence/report.json"
    )
    _same(
        platform,
        {"path": str(local), "sha256": pinned, "suspend_restart_hostpause_actual": "NOT_TESTED"},
        "registered platform evidence",
    )
    _same(hashlib.sha256(_file(local)).hexdigest(), pinned, "local platform evidence")
    return "RECORDED_CLOCK_CONSISTENT"


def _check_timing(output: Path, plan: dict, records: list, terminal: dict) -> dict:
    startup = records[0][1]
    # A failed attempt may have a valid envelope and even a measurable terminal.
    if any(
        kind not in {"OWNER_START", "CHECK", "FAULT_BEGIN", "FAULT_END", "FINISH"}
        for kind, _ in records
    ):
        raise ValueError("failed or incomplete source record in wall journal")
    for key, expected in (
        ("status", "PASS"),
        ("wall_pass", True),
        ("failure", None),
        ("formal_wall_accepted", False),
        ("g4_measured", False),
    ):
        _same(terminal[key], expected, key)
    origin = _clock_origin(startup, plan)
    begin, end = terminal["fault_begin"], terminal["fault_end"]
    episode = begin["episode_id"]
    if not isinstance(end, dict):
        raise ValueError("missing synchronous injection END")
    prior = _uint(startup["startup_counter_ns"], "startup")
    fault_start = _uint(begin["lower_ns"], "fault lower")
    deadline = fault_start + 60_000_000_000
    _same(begin["deadline_ns"], deadline, "fault deadline")
    _same(terminal["deadline_ns"], deadline, "terminal fault deadline")
    op_start = None
    after_begin = False
    timeline = []
    for kind, row in records[1:-1]:
        tag = row["kind"] if kind == "CHECK" else kind
        if kind == "FAULT_BEGIN":
            positions = [("BEGIN_LOWER", "lower_ns")]
            after_begin = True
        elif kind == "FAULT_END":
            positions = [("END_UPPER", "upper_ns")]
        else:
            position = "TERMINAL" if tag == "TERMINAL" else "CHECK"
            positions = [(position + "_LOWER", "lower_ns"), (position + "_UPPER", "upper_ns")]
        for (position, field), observation in zip(
            positions, row["counter_observations"], strict=True
        ):
            _same(observation["position"], position, "counter position")
            _same(observation["validated"], True, "validated counter")
            value = _uint(observation["raw_value"], "counter")
            previous = _uint(observation["previous_accepted_ns"], "previous counter")
            if not prior <= previous <= value:
                raise ValueError("counter history is not monotonic")
            if kind != "FAULT_END" and previous != prior:
                raise ValueError("unaccounted counter read outside alarm tightening")
            _same(row[field], value, "recorded clock bound")
            lower = _uint(observation["operation_start_ns"], "operation start")
            if op_start is None:
                op_start = lower
            _same(lower, op_start, "operation start")
            _same(
                observation["operation_deadline_ns"],
                lower + 1_800_000_000_000,
                "operation deadline",
            )
            if not lower <= startup["startup_counter_ns"] <= value < lower + 1_800_000_000_000:
                raise ValueError("counter outside operation deadline")
            if after_begin and value >= deadline:
                raise ValueError("counter reached fault deadline")
            prior = value
        if kind == "CHECK" and after_begin:
            _same(row["age_upper_ns"], prior - fault_start, "recorded upper age")
        elif "age_upper_ns" in row:
            raise ValueError("unexpected fault age before first timed check")
        for field, source in (
            ("episode_source", "owned_live_backend._episode_id"),
            ("step_source", "owned_live_backend.total_physics_steps"),
            ("sim_time_source", "owned_live_backend.get_sim_time()"),
        ):
            _same(row[field], source, field)
        step = _uint(row["step"], "physics step")
        sim = row["sim_time_s"]
        if type(sim) not in (float, int) or sim < 0:
            raise ValueError("invalid simulation time")
        timeline.append((tag, step, sim))

    faults = _json(_file(output / "raw-fault-events.json"))
    prefix = begin["source_prefix"]
    if (
        not isinstance(faults, list)
        or not isinstance(prefix, list)
        or len(faults) != len(prefix) + 2
    ):
        raise ValueError("fault source length differs")
    _same(begin["event_source"], "owned_backend.fault_records", "BEGIN source")
    _same(end["event_source"], begin["event_source"], "END source")
    _same(begin["source_length"], len(prefix), "BEGIN ordinal")
    _same(end["event_ordinal"], len(prefix), "END ordinal")
    _same(faults[: len(prefix)], prefix, "fault prefix")
    _same(end["source_records"], faults[:-1], "fault END source")
    event, finished = faults[-2:]
    _same(end["event"], event, "synchronous fault event")
    _same(event["event"], "TARGET_MOTION_STARTED", "injected event")
    mechanism = (
        "CPU fixture only; not actual fault evidence"
        if origin == "FIXTURE_CLOCK_CONSISTENT"
        else "external horizontal force with velocity feedback; no pose writes"
    )
    _same(event["mechanism"], mechanism, "fault mechanism")
    _same(plan["fault"]["fault_type"], "TARGET_MOTION", "planned fault")
    if set(plan["fault"]["parameters"]) != {"speed_m_s", "direction_y", "duration_s"}:
        raise ValueError("incomplete registered target motion parameters")
    if any(r["event"] in {"TARGET_MOTION_STARTED", "TARGET_MOTION_FINISHED"} for r in prefix):
        raise ValueError("target motion event repeated in the fault prefix")
    for key, value in plan["fault"]["parameters"].items():
        _same(event[key], value, "registered fault parameter")
    _same(finished["event"], "TARGET_MOTION_FINISHED", "fault movement completion")
    if finished["reason"] not in {"scheduled_end", "finger_contact"}:
        raise ValueError("unknown fault completion reason")
    for field in (
        "step",
        "sim_time_s",
        "episode_id",
        "episode_source",
        "step_source",
        "sim_time_source",
    ):
        _same(begin[field], end[field], "synchronous fault state")
        _same(end["end_source_state"][field], end[field], "synchronous END state")

    states = []
    for k, row in enumerate(_jsonl(output / "raw-observations.jsonl")):
        _same(row["physics_step"], k, "physical ordinal")
        _same(row["episode_id"], episode, "physical episode")
        sim = row["sim_time_s"]
        if type(sim) not in (float, int) or sim < 0 or (states and sim <= states[-1]):
            raise ValueError("physical clock order differs")
        states.append(sim)
    if not states or states[0] != 0:
        raise ValueError("missing reset clock origin")

    def state_at(step):
        if not 0 <= _uint(step, "physical index") < len(states):
            raise ValueError("missing physical state")
        return states[step]

    for k, row in zip(range(1, len(states)), _jsonl(output / "raw-actuators.jsonl"), strict=True):
        _same(row["physics_step"], k, "actuator PRE ordinal")
        _same(row["episode_id"], episode, "actuator episode")
        _same(row["sim_time_s"], states[k - 1], "actuator PRE time")
    first = _uint(event["physics_step"], "injection step")
    last = _uint(finished["physics_step"], "finished step")
    _same(first, plan["settle_steps"], "fault injection schedule")
    _same(begin["step"], first, "fault BEGIN step")
    _same(event["sim_time_s"], state_at(first), "fault injection time")
    _same(finished["sim_time_s"], state_at(last), "fault movement finish time")
    physical = _parse(_file(output / "physical-terminal.json"))
    recovery = _uint(physical["recovery_start_step"], "teacher start")
    if not first < last <= recovery <= last + 1:
        raise ValueError("teacher start does not follow measured fault")
    _same(physical["raw_states"], len(states), "state count")
    _same(physical["actuator_rows"], len(states) - 1, "control count")
    _same(physical["failure"], None, "physical terminal failure")
    actions = _json(_file(output / "action-events.json"))
    if not isinstance(actions, list):
        raise ValueError("expected action-event list")
    _same(physical["actions"], len(actions), "action count")

    def schedule():
        k = 0

        def advances(stop):
            nonlocal k
            state_at(stop)
            if stop < k:
                raise ValueError("action end precedes its start")
            while k < stop:
                yield ("ACTUATOR_PRE", k, states[k])
                k += 1
                yield ("PHYSICS_POST", k, states[k])

        yield ("PHYSICS_POST", k, state_at(k))
        yield from advances(first)
        yield ("FAULT_BEGIN", k, states[k])
        yield ("FAULT_END", k, states[k])
        yield from advances(recovery)
        yield ("PHYSICS_POST", k, states[k])
        yield ("BEFORE_CAPTURE", k, states[k])
        yield ("AFTER_CAPTURE", k, states[k])
        for index, action in enumerate(actions):
            _same(action["episode_id"], episode, "action episode")
            _same(action["start_step"], k, "action start")
            yield ("BEFORE_ACTION", k, states[k])
            yield from advances(action["end_step"])
            yield ("AFTER_ACTION", k, states[k])
            if k == action["start_step"]:
                if index != len(actions) - 1:
                    raise ValueError("teacher continued after a zero-step action")
                break
            yield ("BEFORE_CAPTURE", k, states[k])
            yield ("AFTER_CAPTURE", k, states[k])
        _same(k, len(states) - 1, "physical terminal step")
        yield ("TERMINAL", k, states[k])

    for actual, expected in zip(timeline, schedule(), strict=True):
        if actual != expected:
            raise ValueError(f"checkpoint {actual} differs from expected {expected}")
    return {
        "wall_timing": origin,
        "fault_to_terminal_upper_ns": prior - fault_start,
        "fault_deadline_ns": deadline,
        "operation_deadline_ns": op_start + 1_800_000_000_000,
        "operation_end_ns": None,
    }
