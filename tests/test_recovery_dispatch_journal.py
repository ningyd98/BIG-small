import hashlib
import json
from types import SimpleNamespace

import pytest

from cloud_edge_robot_arm.research import protocol_generation as generation


@pytest.mark.parametrize("command_count", [0, 3])
@pytest.mark.parametrize("interrupted", [False, True])
def test_dispatch_owns_only_observed_commands(tmp_path, command_count, interrupted):
    backend = SimpleNamespace(_episode_id="episode", total_physics_steps=3, command_records=[{}])
    plan = {"protocol_hash": "a" * 64, "attempt": 1, "row": {"assignment_id": "recovery-0002"}}
    interrupt = KeyboardInterrupt("Rcap")
    result = SimpleNamespace(action_id="real-id")
    begin_path = tmp_path / "teacher-dispatch-01-begin.json"

    def invoke():
        assert json.loads(begin_path.read_bytes())["command_seq_start"] == 2
        backend.command_records.extend({} for _ in range(command_count))
        backend.total_physics_steps += command_count
        if interrupted:
            raise interrupt
        return result

    def dispatch():
        return generation._dispatch_teacher_action(plan, tmp_path, backend, 1, invoke)

    if interrupted:
        with pytest.raises(KeyboardInterrupt) as error:
            dispatch()
        assert error.value is interrupt
    else:
        assert dispatch() is result
    end = json.loads((tmp_path / "teacher-dispatch-01-end.json").read_bytes())
    assert end["command_seq_end"] == 2 + command_count
    assert end["state"] == ("INTERRUPTED" if interrupted else "RETURNED")
    assert end.get("action_id") == (None if interrupted else "real-id")
    with pytest.raises(FileExistsError):
        dispatch()
    assert len(backend.command_records) == 1 + command_count


def test_secondary_write_failure_preserves_original_interrupt(tmp_path):
    backend = SimpleNamespace(_episode_id="episode", total_physics_steps=0, command_records=[])
    plan = {"protocol_hash": "b" * 64, "attempt": 1, "row": {"assignment_id": "recovery-0002"}}
    original = KeyboardInterrupt("deadline")

    def interrupt():
        (tmp_path / "teacher-dispatch-01-end.json").touch()
        raise original

    with pytest.raises(KeyboardInterrupt) as error:
        generation._dispatch_teacher_action(plan, tmp_path, backend, 1, interrupt)
    assert error.value is original
    assert any("FileExistsError" in note for note in original.__notes__)


def test_cold_read_open_interrupted_and_invalid_ranges(tmp_path):
    from cloud_edge_robot_arm.research.recovery_dispatch_readback import read_teacher_dispatches

    plan = {"protocol_hash": "c" * 64, "attempt": 1, "row": {"assignment_id": "case"}}
    backend = SimpleNamespace(_episode_id="episode", total_physics_steps=0, command_records=[])

    def stop():
        backend.command_records.append(
            {"episode_id": "episode", "command_seq": 1, "physics_step": 0}
        )
        raise TimeoutError("budget")

    with pytest.raises(TimeoutError, match="budget"):
        generation._dispatch_teacher_action(plan, tmp_path, backend, 1, stop)
    (tmp_path / "backend-commands.json").write_text(json.dumps(backend.command_records))
    (tmp_path / "action-events.json").write_text("[]")
    (tmp_path / "execution-plan.json").write_text(json.dumps(plan))

    def read():
        inventory = {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in tmp_path.iterdir()
            if p.name != "result.json"
        }
        (tmp_path / "result.json").write_text(json.dumps({"payload_hashes": inventory}))
        return read_teacher_dispatches(tmp_path, plan, "episode")[0]

    assert read() == {"ordinal": 1, "state": "INTERRUPTED", "command_range": [1, 2]}
    path = tmp_path / "teacher-dispatch-01-end.json"
    original = json.loads(path.read_bytes())
    for field in ({"command_seq_end": 3}, {"action_id": "fabrication"}, {"attempt": 2}):
        path.write_text(json.dumps(original | field))
        with pytest.raises(ValueError):
            read()
    path.unlink()
    assert read() == {"ordinal": 1, "state": "UNKNOWN", "command_range": None}


def test_cold_read_completed_event_requires_original_result_identity(tmp_path):
    from cloud_edge_robot_arm.research.recovery_dispatch_readback import read_teacher_dispatches

    plan = {"protocol_hash": "d" * 64, "attempt": 1, "row": {"assignment_id": "case"}}
    backend = SimpleNamespace(_episode_id="episode", total_physics_steps=0, command_records=[])
    generation._dispatch_teacher_action(
        plan, tmp_path, backend, 1, lambda: SimpleNamespace(action_id="actual")
    )
    event = {
        "episode_id": "episode",
        "start_step": 0,
        "end_step": 0,
        "command_seq_start": 1,
        "command_seq_end": 1,
        "result": {"action_id": "actual"},
    }
    for name, value in [
        ("execution-plan", plan),
        ("action-events", [event]),
        ("backend-commands", []),
    ]:
        (tmp_path / f"{name}.json").write_text(json.dumps(value))

    def seal():
        hashes = {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in tmp_path.iterdir()
            if p.name != "result.json"
        }
        (tmp_path / "result.json").write_text(json.dumps({"payload_hashes": hashes}))

    seal()
    assert read_teacher_dispatches(tmp_path, plan, "episode") == [
        {"ordinal": 1, "state": "RETURNED", "command_range": [1, 1]}
    ]
    event["result"]["action_id"] = "different"
    (tmp_path / "action-events.json").write_text(json.dumps([event]))
    with pytest.raises(ValueError, match="inventory mismatch"):
        read_teacher_dispatches(tmp_path, plan, "episode")
    seal()
    with pytest.raises(ValueError, match="differs from action event"):
        read_teacher_dispatches(tmp_path, plan, "episode")
