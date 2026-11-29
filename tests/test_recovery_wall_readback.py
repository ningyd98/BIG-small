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


def test_clock_consistency_cannot_replace_physical_proof(timed_receipt):
    plan, output = timed_receipt
    result = api().verify_recovery_wall_receipt(output, plan)
    assert result["wall_timing"] == "FIXTURE_CLOCK_CONSISTENT"
    assert result["physical_proof"] == "NOT_VERIFIED"
    assert result["reason"] and "action" in result["reason"]
    assert not result["development_eligible"]


@pytest.fixture(scope="module")
def archived_physical():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    producer = (
        root
        / "artifacts/research/process/20261004-ced-development"
        / "astra-repair-execution/R07/producer"
    )
    output = producer / "raw/recovery-0001/attempt-1"
    plan = json.loads((output / "execution-plan.json").read_bytes())
    plan["input_directory"] = str(producer / "protocol-final")
    return output, plan


def test_archived_physical_source_round_trip(archived_physical):
    from cloud_edge_robot_arm.research.recovery_wall_readback import _check_physical

    output, plan = archived_physical
    physical = json.loads((output / "physical-terminal.json").read_bytes())
    proof = _check_physical(output, plan)
    assert proof["teacher_outcome"] == physical["independent_t5_outcome"]
    assert proof["source_outcome"]["evidence_samples"] == 7048
    assert proof["teacher_outcome"]["evidence_samples"] == 6687
    assert proof["verified_actions"] == 9
    assert not (output / "wall-terminal.json").exists()


@pytest.mark.parametrize(
    ("mutation", "expected"),
    [
        ("step_payload", "raw step journal"),
        ("command_boundary", "teacher action source"),
        ("wrong_command", "original backend command"),
        ("actuation", "original actuator payload"),
        ("wrong_frame", "teacher frame action"),
        ("empty_checksum", "missing original capture checksum"),
        ("unframed", "unframed teacher actions"),
        ("fabricated_t5", "recomputed teacher outcome"),
    ],
)
def test_archived_physical_rejects_changed_originals(
    archived_physical, monkeypatch, mutation, expected
):
    from cloud_edge_robot_arm.research import recovery_wall_readback as reader

    output, plan = archived_physical
    read_file, read_rows = reader._file, reader._jsonl
    changed_files = {
        "command_boundary": "action-events.json",
        "wrong_command": "backend-commands.json",
        "actuation": "actuator-provenance.json",
        "wrong_frame": "teacher-frames.json",
        "empty_checksum": "teacher-frames.json",
        "unframed": "teacher-unframed-actions.json",
        "fabricated_t5": "physical-terminal.json",
    }

    def changed_file(path):
        data = read_file(path)
        if path.name != changed_files.get(mutation):
            return data
        value = json.loads(data)
        if mutation == "command_boundary":
            value[-1]["command_seq_end"] += 1
        elif mutation == "wrong_command":
            value[-1]["accepted"] = False
        elif mutation == "actuation":
            value["steps"][-1]["finger_control_targets_m"][0] += 0.001
        elif mutation == "wrong_frame":
            value[-1]["action"] = value[-2]["action"]
        elif mutation == "empty_checksum":
            value[-1]["next_observation"]["checksum_sha256"] = ""
        elif mutation == "unframed":
            value.append({"action_id": "unframed"})
        else:
            value["independent_t5_outcome"]["evidence_samples"] += 1
        return json.dumps(value).encode()

    def changed_rows(path):
        for i, row in enumerate(read_rows(path)):
            if i == 1 and path.name == "raw-step-journal.jsonl" and mutation == "step_payload":
                row["payload"]["physics_step"] += 1
            yield row

    monkeypatch.setattr(reader, "_file", changed_file)
    monkeypatch.setattr(reader, "_jsonl", changed_rows)
    with pytest.raises(ValueError, match=expected):
        reader._check_physical(output, plan)


def test_complete_scripted_receipt_never_grants_actual_eligibility(tmp_path, monkeypatch):
    """Build clocks, observations and actions for a single synthetic episode."""
    from dataclasses import asdict
    from itertools import count

    import yaml

    from cloud_edge_robot_arm.research.protocol_evidence import _observation
    from cloud_edge_robot_arm.simulation.mujoco.episode_evaluator import (
        CompletionCriteria,
        evaluate_evidence,
        sample_physical_observation,
    )
    from cloud_edge_robot_arm.vision.observations import RGBDObservation
    from tests.test_protocol_evidence_generation import inputs, recovery
    from tests.test_protocol_generation_sources import RecoveryWallCPUBackend
    from tests.test_rgbd_trajectory_dataset import _observation as rgb_fixture

    def reset(backend):
        backend.events = []
        backend._episode_id = "recovery-episode"
        backend.total_physics_steps = 0
        backend.sim_time_s = 0.0

    monkeypatch.setattr(RecoveryWallCPUBackend, "__init__", reset)
    owner, backend, _, plan, output = recovery_wall_fixture(tmp_path, counters=count(1))
    owner._operation_window = (0, 1_800_000_000_000)
    row = inputs(tmp_path)["recovery"][0]
    row["assignment_id"] = plan["row"]["assignment_id"]
    source = recovery(tmp_path, row).rename(output / "source")

    def read(name):
        return json.loads((source / name).read_bytes())

    def write(name, value):
        (output / name).write_text(json.dumps(value))

    states = read("physical-observations.json")
    controls = [
        {
            k: v
            for k, v in r.items()
            if k not in {"action_id", "joint_command_id", "gripper_command_id"}
        }
        for r in read("actuator-provenance.json")["steps"]
    ]
    faults = read("fault-events.json")
    # The source-format fixture predates the FINISHED reason in the producer.
    faults[-1]["reason"] = "scheduled_end"
    write("source/fault-events.json", faults)
    write("raw-fault-events.json", faults)
    actions = [
        {k: v for k, v in r.items() if k not in {"action_id", "action_type", "source"}}
        for r in read("teacher-actions.json")
    ]
    write("action-events.json", actions)
    write("backend-commands.json", [r["backend_record"] for r in read("commands.json")])
    write("teacher-unframed-actions.json", [])
    rules = yaml.safe_load(api().RULES_PATH.read_text())
    recipe = tmp_path / "canonical/recipe.json"
    recipe.write_text(json.dumps(rules))
    plan.update(
        row=row,
        eligible=True,
        config={"physics_dt_s": 0.002, "camera_width": 1, "camera_height": 1},
        settle_steps=20,
        fault={
            "fault_type": "TARGET_MOTION",
            "parameters": {k: faults[0][k] for k in ("direction_y", "duration_s", "speed_m_s")},
        },
        input_directory=str(recipe.parent),
        payload_hashes={"recipe.json": hashlib.sha256(recipe.read_bytes()).hexdigest()},
    )

    def check(kind):
        owner.check(kind, step=backend.total_physics_steps, sim_time_s=backend.sim_time_s)

    def advance(stop):
        while backend.total_physics_steps < stop:
            check("ACTUATOR_PRE")
            backend.total_physics_steps += 1
            backend.sim_time_s = states[backend.total_physics_steps]["sim_time_s"]
            check("PHYSICS_POST")

    def capture():
        check("BEFORE_CAPTURE")
        k = backend.total_physics_steps
        obs = rgb_fixture(f"cpu-{k}", backend.sim_time_s, episode_id=backend._episode_id)
        data = obs.model_dump()
        data.update(scene_id=row["scene"]["group_id"], checksum_sha256="")
        result = RGBDObservation.model_validate(data).model_dump(mode="json")
        check("AFTER_CAPTURE")
        return result

    check("PHYSICS_POST")
    advance(20)
    recovery_wall_begin(owner, backend)
    backend.events.append(faults[0])
    recovery_wall_end(owner, backend)
    advance(520)
    backend.events.append(faults[1])
    check("PHYSICS_POST")
    before = capture()
    frames = []
    for a in actions:
        check("BEFORE_ACTION")
        advance(a["end_step"])
        check("AFTER_ACTION")
        after = capture()
        frames.append(
            {
                "schema_version": "rgbd.dataset.v1",
                "action": a["result"],
                "observation": before,
                "next_observation": after,
                "sim_time_s": after["sim_time_s"],
                "skill_boundary": True,
            }
        )
        before = after
    recovery_wall_finish(owner, backend)
    write("teacher-frames.json", frames)
    criteria = CompletionCriteria("object", "target_region")
    samples = [sample_physical_observation(_observation(r), criteria) for r in states[520:]]
    write(
        "physical-terminal.json",
        {
            "scope": "ACTUAL_OFFLINE_T5",
            "failure": None,
            "raw_states": len(states),
            "actuator_rows": len(controls),
            "actions": len(actions),
            "recovery_start_step": 520,
            "independent_t5_outcome": asdict(
                evaluate_evidence(samples, criteria, evaluation_start_step=520)
            ),
        },
    )
    journal = [{"kind": "PHYSICS", "payload": states[0], "record_seq": 1}]
    for i, (state, ctrl) in enumerate(zip(states[1:], controls, strict=True), 1):
        journal.extend(
            [
                {"kind": "ACTUATOR_PRE", "payload": ctrl, "record_seq": 2 * i},
                {"kind": "PHYSICS", "payload": state, "record_seq": 2 * i + 1},
            ]
        )
    for name, rows in (
        ("raw-observations", states),
        ("raw-actuators", controls),
        ("raw-step-journal", journal),
    ):
        (output / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    result = api().verify_recovery_wall_receipt(output, plan)
    assert result["wall_timing"] == "FIXTURE_CLOCK_CONSISTENT", result["reason"]
    assert result["physical_proof"] == "SOURCE_AND_T5_VERIFIED", result["reason"]
    assert not result["development_eligible"] and not result["g4_measured"]


@pytest.mark.parametrize("eligibility", [False, None, 1])
def test_planned_exclusion_with_other_layers_satisfied(timed_receipt, monkeypatch, eligibility):
    from cloud_edge_robot_arm.research import recovery_wall_readback as reader

    plan, output = timed_receipt
    if eligibility is not None:
        plan["eligible"] = eligibility
    # Isolate the final decision after the envelope and both independent checks.
    monkeypatch.setattr(
        reader, "_check_timing", lambda *_: {"wall_timing": "RECORDED_CLOCK_CONSISTENT"}
    )
    monkeypatch.setattr(reader, "_check_physical", lambda *_: {"verified_actions": 9})
    result = reader.verify_recovery_wall_receipt(output, plan)
    assert not result["development_eligible"]
    assert "eligib" in result["reason"]


@pytest.mark.parametrize(("duration", "passes"), [(60.0, True), (60.000001, False)])
def test_fault_simulation_cap_from_injection(duration, passes):
    from cloud_edge_robot_arm.research.recovery_wall_readback import _fault_elapsed

    proof = {
        "injection_start_s": 1.0,
        "recovery_start_s": 2.0,
        "independent_outcome": {"elapsed_s": duration + 1.0},
    }
    if passes:
        assert _fault_elapsed(proof) == duration
    else:
        with pytest.raises(ValueError, match="simulation"):
            _fault_elapsed(proof)
