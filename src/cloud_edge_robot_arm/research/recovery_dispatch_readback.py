"""Read partial teacher dispatch ownership independently of the complete T5 proof."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


def read_teacher_dispatches(output: Path, plan: dict, episode_id: str) -> list[dict]:
    """Return witnessed half-open ranges. A durable BEGIN alone assigns no commands."""
    if output.is_symlink() or any(parent.is_symlink() for parent in output.parents):
        raise ValueError("linked dispatch output")
    result_file = output / "result.json"
    if result_file.is_symlink():
        raise ValueError("linked dispatch inventory")
    inventory = json.loads(result_file.read_bytes())["payload_hashes"]

    def read(path: Path):
        if path.is_symlink():
            raise ValueError("linked dispatch evidence")
        raw = path.read_bytes()
        if inventory.get(path.name) != hashlib.sha256(raw).hexdigest():
            raise ValueError("dispatch evidence inventory mismatch")
        return json.loads(raw)

    if read(output / "execution-plan.json") != plan:
        raise ValueError("dispatch preflight plan mismatch")
    commands = read(output / "backend-commands.json")
    events = read(output / "action-events.json")
    for seq, cmd in enumerate(commands, 1):
        if (
            type(cmd["command_seq"]) is not int
            or cmd["command_seq"] != seq
            or cmd["episode_id"] != episode_id
        ):
            raise ValueError("command sequence or episode mismatch")
    members = set(output.glob("teacher-dispatch-*.json"))
    if {p.name for p in members} != {k for k in inventory if k.startswith("teacher-dispatch-")}:
        raise ValueError("dispatch inventory members missing")
    begins = sorted(output.glob("teacher-dispatch-*-begin.json"))
    reports = []
    previous_end = 1
    for ordinal, begin_path in enumerate(begins, 1):
        prefix = f"teacher-dispatch-{ordinal:02d}"
        if begin_path.name != prefix + "-begin.json":
            raise ValueError("noncontinuous dispatch ordinals")
        binding = {
            "schema_version": "ced.recovery-teacher-dispatch.v1",
            "episode_id": episode_id,
            "protocol_hash": plan["protocol_hash"],
            "assignment_id": plan["row"]["assignment_id"],
            "attempt": plan["attempt"],
            "dispatch_ordinal": ordinal,
        }
        begin = read(begin_path)
        members.remove(begin_path)
        if any(type(begin.get(k)) is not type(v) or begin[k] != v for k, v in binding.items()):
            raise ValueError("dispatch BEGIN identity mismatch")
        first, step = begin["command_seq_start"], begin["start_step"]
        if (
            begin["state"] != "BEGIN"
            or type(first) is not int
            or type(step) is not int
            or step < 0
            or not previous_end <= first <= len(commands) + 1
        ):
            raise ValueError("invalid dispatch BEGIN")
        end_path = output / (prefix + "-end.json")
        if end_path not in members:
            if ordinal != len(begins):
                raise ValueError("dispatch after open BEGIN")
            reports.append({"ordinal": ordinal, "state": "UNKNOWN", "command_range": None})
            continue
        end = read(end_path)
        members.remove(end_path)
        if any(type(end.get(k)) is not type(v) or end[k] != v for k, v in binding.items()):
            raise ValueError("dispatch terminal identity mismatch")
        stop, last_step = end["command_seq_end"], end["end_step"]
        if (
            type(stop) is not int
            or type(last_step) is not int
            or last_step < step
            or not first <= stop <= len(commands) + 1
            or any(
                not step <= cmd["physics_step"] <= last_step
                for cmd in commands[first - 1 : stop - 1]
            )
        ):
            raise ValueError("invalid dispatch terminal range")
        if end["state"] == "INTERRUPTED":
            if (
                ordinal != len(begins)
                or "action_id" in end
                or "result" in end
                or len(events) >= ordinal
                or not end.get("error_type")
            ):
                raise ValueError("interrupted dispatch claims completion")
        elif end["state"] == "RETURNED":
            if ordinal > len(events):
                raise ValueError("independent completed action event unavailable")
            event = events[ordinal - 1]
            if (
                event["episode_id"],
                event["start_step"],
                event["end_step"],
                event["command_seq_start"],
                event["command_seq_end"],
                event["result"]["action_id"],
            ) != (episode_id, step, last_step, first, stop, end["action_id"]):
                raise ValueError("completed dispatch differs from action event")
        else:
            raise ValueError("unknown dispatch terminal")
        previous_end = stop
        reports.append({"ordinal": ordinal, "state": end["state"], "command_range": [first, stop]})
    if members or len(events) > len(begins):
        raise ValueError("unbound dispatch records or legacy episode")
    return reports
