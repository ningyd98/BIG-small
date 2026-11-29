"""Read sealed CPU receipts without granting recovery eligibility."""

import hashlib
import json

import pytest

from tests.test_protocol_generation_sources import (
    api,
    recovery_wall_begin,
    recovery_wall_end,
    recovery_wall_finish,
    recovery_wall_fixture,
)


@pytest.fixture
def receipt(tmp_path):
    owner, backend, _, plan, output = recovery_wall_fixture(tmp_path)
    recovery_wall_begin(owner, backend)
    backend.events.append(backend.event())
    recovery_wall_end(owner, backend)
    recovery_wall_finish(owner, backend)
    return plan, output


@pytest.mark.parametrize(
    "change",
    [
        "original",
        "wrong_attempt",
        "boolean_attempt",
        "wrong_protocol",
        "foreign_output",
        "foreign_ledger",
        "foreign_inputs",
        "allocation_digest",
        "symlink",
        "traversal",
        "missing_terminal",
        "duplicate_key",
        "nonfinite",
        "overflow",
        "boolean_ordinal",
        "gap",
        "repeated_end",
        "truncated_line",
        "non_object",
        "digest",
        "unknown_record",
        "different_episode",
    ],
)
def test_wall_readback_envelope(receipt, tmp_path, change):
    plan, output = receipt
    terminal = output / "wall-terminal.json"
    journal = output / "raw-wall-checks.jsonl"
    seal = json.loads(terminal.read_bytes())
    rows = [json.loads(line) for line in journal.read_bytes().splitlines()]
    verify = api().verify_recovery_wall_receipt
    if change == "wrong_attempt":
        plan["attempt"] = 2
    elif change == "boolean_attempt":
        plan["attempt"] = True
    elif change == "wrong_protocol":
        plan["protocol_hash"] = "c" * 64
    elif change == "foreign_output":
        import shutil

        output = tmp_path / "copy"
        shutil.copytree(terminal.parent, output)
    elif change == "foreign_inputs":
        plan["input_directory"] = str(tmp_path / "other-protocol")
    elif change == "foreign_ledger":
        import shutil

        copied = tmp_path / "other-ledger"
        shutil.copytree(plan["allocation_directory"], copied)
        plan["allocation_directory"] = str(copied)
    elif change == "allocation_digest":
        seal["allocation"]["sha256"] = "0" * 64
    elif change == "symlink":
        alias = tmp_path / "alias"
        alias.symlink_to(output, target_is_directory=True)
        output = alias
    elif change == "traversal":
        plan["row"]["assignment_id"] = "../recovery-0002"
    elif change == "missing_terminal":
        terminal.unlink()
    elif change in {"duplicate_key", "nonfinite", "overflow"}:
        extra = {
            "duplicate_key": b'"status":"PASS",',
            "nonfinite": b'"v":NaN,',
            "overflow": b'"v":1e999,',
        }[change]
        terminal.write_bytes(b"{" + extra + terminal.read_bytes()[1:])
    elif change == "digest":
        seal["journal_sha256"] = "f" * 64
    elif change != "original":
        if change == "boolean_ordinal":
            rows[0]["record_seq"] = True
        elif change == "gap":
            rows.pop(1)
        elif change == "repeated_end":
            rows.append(dict(rows[-1], record_seq=len(rows) + 1))
        elif change == "non_object":
            rows[1] = []
        elif change == "different_episode":
            rows[1]["payload"]["episode_id"] = "foreign"
        elif change == "unknown_record":
            rows[1]["kind"] = "IMPORTED_PASS"
        data = b"".join(json.dumps(row).encode() + b"\n" for row in rows)
        if change == "truncated_line":
            data = data.rstrip(b"\n")
        journal.write_bytes(data)
        seal["journal_sha256"] = hashlib.sha256(data).hexdigest()
    if change in {
        "allocation_digest",
        "digest",
        "boolean_ordinal",
        "gap",
        "repeated_end",
        "non_object",
        "different_episode",
        "unknown_record",
        "truncated_line",
    }:
        terminal.write_text(json.dumps(seal))
    result = verify(output, plan)
    assert result["envelope_verified"] is (change == "original")
    assert not result["development_eligible"]
    assert not result["formal_wall_accepted"] and not result["g4_measured"]
    if change == "original":
        assert result["journal_records"] == len(rows)
    else:
        assert result["reason"]


@pytest.fixture
def timed_receipt(tmp_path, monkeypatch, request):
    from itertools import count

    from tests.test_protocol_generation_sources import RecoveryWallCPUBackend

    original = RecoveryWallCPUBackend.__init__

    def reset(backend):
        original(backend)
        backend.total_physics_steps = 0
        backend.sim_time_s = 0.0

    monkeypatch.setattr(RecoveryWallCPUBackend, "__init__", reset)
    owner, backend, _, plan, output = recovery_wall_fixture(tmp_path, counters=count(5, 7))
    owner._operation_window = (0, 1_800_000_000_000)
    backend.total_physics_steps = 0
    backend.sim_time_s = 0.0

    def check(kind):
        owner.check(kind, step=backend.total_physics_steps, sim_time_s=backend.get_sim_time())

    check("PHYSICS_POST")
    recovery_wall_begin(owner, backend)
    backend.events.append(backend.event())
    recovery_wall_end(owner, backend)
    check("ACTUATOR_PRE")
    backend.total_physics_steps = 1
    backend.sim_time_s = 1.0
    check("PHYSICS_POST")
    backend.events.append(
        {
            "event": "TARGET_MOTION_FINISHED",
            "physics_step": 1,
            "sim_time_s": 1.0,
            "reason": "scheduled_end",
        }
    )
    check("PHYSICS_POST")
    check("BEFORE_CAPTURE")
    check("AFTER_CAPTURE")
    actions = []
    mode = getattr(request, "param", None)
    if mode in {"zero_step", "invented_capture"}:
        check("BEFORE_ACTION")
        actions.append({"episode_id": backend._episode_id, "start_step": 1, "end_step": 1})
        check("AFTER_ACTION")
        if mode == "invented_capture":
            check("BEFORE_CAPTURE")
            check("AFTER_CAPTURE")
    recovery_wall_finish(owner, backend)
    plan["fault"] = {
        "fault_type": "TARGET_MOTION",
        "parameters": {"speed_m_s": 0.02, "duration_s": 1.0, "direction_y": 1.0},
    }
    plan["settle_steps"] = 0

    def write(name, value):
        (output / name).write_text(json.dumps(value))

    write("raw-fault-events.json", backend.events)
    write("action-events.json", actions)
    write(
        "physical-terminal.json",
        {
            "raw_states": 2,
            "actuator_rows": 1,
            "actions": len(actions),
            "failure": None,
            "recovery_start_step": 1,
            "independent_t5_outcome": None,
        },
    )
    states = [
        {"episode_id": backend._episode_id, "physics_step": k, "sim_time_s": float(k)}
        for k in (0, 1)
    ]
    (output / "raw-observations.jsonl").write_text("".join(json.dumps(x) + "\n" for x in states))
    (output / "raw-actuators.jsonl").write_text(json.dumps(dict(states[0], physics_step=1)) + "\n")
    return plan, output


@pytest.mark.parametrize(
    "mutation",
    [
        "none",
        "position",
        "bool_counter",
        "rollback",
        "future_previous",
        "wrong_op_window",
        "deadline_equal",
        "age",
        "omitted_pre",
        "omitted_duplicate",
        "capture_order",
        "cpu_to_actual",
        "empty_offsets",
        "allowed_tighten_read",
        "source_ordinal",
        "wrong_params",
        "wrong_finished",
        "invalid_finish_reason",
        "spurious_age",
        "unlogged_read",
        "malformed_lease",
        "substituted_mechanism",
        "moved_deadline",
        "failed_check",
        "forged_status",
        "clock_api",
        "changed_fault_step",
        "missing_capture_pair",
    ],
)
def test_independent_clock_derivation(timed_receipt, mutation):
    plan, output = timed_receipt
    terminal_file = output / "wall-terminal.json"
    start_file = output / "wall-start.json"
    journal = output / "raw-wall-checks.jsonl"
    terminal = json.loads(terminal_file.read_bytes())
    rows = [json.loads(x) for x in journal.read_bytes().splitlines()]
    startup = rows[0]["payload"]
    begin = next(x["payload"] for x in rows if x["kind"] == "FAULT_BEGIN")
    end = next(x["payload"] for x in rows if x["kind"] == "FAULT_END")
    checks = [x for x in rows if x["kind"] == "CHECK"]
    last = checks[-1]["payload"]
    expected_age = (
        last["counter_observations"][-1]["raw_value"]
        - begin["counter_observations"][0]["raw_value"]
    )
    observations = last["counter_observations"]
    if mutation == "position":
        observations[1]["position"] = "CHECK_UPPER"
    elif mutation == "bool_counter":
        observations[1]["raw_value"] = True
    elif mutation == "rollback":
        observations[1]["raw_value"] = last["upper_ns"] = 1
    elif mutation == "future_previous":
        observations[1]["previous_accepted_ns"] = last["upper_ns"] + 1
    elif mutation == "spurious_age":
        checks[0]["payload"]["age_upper_ns"] = 0
    elif mutation == "unlogged_read":
        observations[1]["previous_accepted_ns"] += 1
    elif mutation == "malformed_lease":
        startup["renderer_lease_nonce"] = True
    elif mutation == "substituted_mechanism":
        path = output / "raw-fault-events.json"
        faults = json.loads(path.read_bytes())
        faults[0]["mechanism"] = end["event"]["mechanism"] = "different"
        end["source_records"][0]["mechanism"] = "different"
        path.write_text(json.dumps(faults))
    elif mutation == "invalid_finish_reason":
        path = output / "raw-fault-events.json"
        faults = json.loads(path.read_bytes())
        faults[1]["reason"] = "unknown"
        path.write_text(json.dumps(faults))
    elif mutation == "wrong_op_window":
        observations[1]["operation_deadline_ns"] += 1
    elif mutation == "deadline_equal":
        observations[1]["raw_value"] = last["upper_ns"] = begin["deadline_ns"]
        last["age_upper_ns"] = 60_000_000_000
    elif mutation == "age":
        last["age_upper_ns"] -= 1
    elif mutation == "omitted_pre":
        rows.remove(next(x for x in checks if x["payload"]["kind"] == "ACTUATOR_PRE"))
    elif mutation == "omitted_duplicate":
        rows.remove([x for x in checks if x["payload"]["kind"] == "PHYSICS_POST"][-1])
    elif mutation == "capture_order":
        next(x for x in checks if x["payload"]["kind"] == "BEFORE_CAPTURE")["payload"]["kind"] = (
            "AFTER_CAPTURE"
        )
    elif mutation == "missing_capture_pair":
        rows = [
            x for x in rows if x["payload"].get("kind") not in {"AFTER_CAPTURE", "BEFORE_CAPTURE"}
        ]
    elif mutation == "allowed_tighten_read":
        end["counter_observations"][0]["previous_accepted_ns"] += 1
    elif mutation == "empty_offsets":
        startup["identity"]["time_namespace_offsets"] = ""
    elif mutation == "cpu_to_actual":
        startup.update(cpu_scripted=False, actual_authority=True)
    elif mutation == "source_ordinal":
        end["event_ordinal"] += 1
    elif mutation == "wrong_params":
        plan["fault"]["parameters"]["direction_y"] = -1
    elif mutation == "wrong_finished":
        path = output / "raw-fault-events.json"
        faults = json.loads(path.read_bytes())
        faults[1]["physics_step"] += 1
        path.write_text(json.dumps(faults))
    elif mutation == "moved_deadline":
        begin["deadline_ns"] += 1
        terminal["deadline_ns"] += 1
    elif mutation == "failed_check":
        rows.insert(-1, {"kind": "CHECK_FAILED", "payload": {"failure": "stopped"}})
    elif mutation == "forged_status":
        terminal["wall_pass"] = False
    elif mutation == "clock_api":
        startup["clock_api"] = "time.time"
    elif mutation == "changed_fault_step":
        begin["step"] += 1
    rows[-1]["payload"]["terminal"] = last
    for n, row in enumerate(rows, 1):
        row["record_seq"] = n
    journal.write_bytes(b"".join(json.dumps(x).encode() + b"\n" for x in rows))
    start_file.write_text(json.dumps({**startup, "fault_begin": begin}))
    terminal.update(
        startup,
        fault_begin=begin,
        fault_end=end,
        terminal=last,
        journal_sha256=hashlib.sha256(journal.read_bytes()).hexdigest(),
        start_sha256=hashlib.sha256(start_file.read_bytes()).hexdigest(),
    )
    terminal_file.write_text(json.dumps(terminal))
    result = api().verify_recovery_wall_receipt(output, plan)
    assert result["envelope_verified"]
    assert not result["development_eligible"]
    if mutation in {"none", "allowed_tighten_read"}:
        assert result["wall_timing"] == "FIXTURE_CLOCK_CONSISTENT"
        assert result["fault_to_terminal_upper_ns"] == expected_age == 91
    else:
        assert result["wall_timing"] != "FIXTURE_CLOCK_CONSISTENT"
        assert result["reason"]


@pytest.mark.parametrize(
    ("timed_receipt", "consistent"),
    [("zero_step", True), ("invented_capture", False)],
    indirect=["timed_receipt"],
)
def test_zero_step_teacher_clock(timed_receipt, consistent):
    plan, output = timed_receipt
    result = api().verify_recovery_wall_receipt(output, plan)
    assert result["envelope_verified"]
    assert (result["wall_timing"] == "FIXTURE_CLOCK_CONSISTENT") is consistent
    assert not result["development_eligible"]
