"""Exercise the 0013 readback against in-memory changes, keeping the source bytes intact."""

import json
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))

import read_dispatch as reader  # noqa: E402


def assignment(value):
    value["protocol_hash"] = "0" * 64


def output(value):
    value["output"] = "/tmp/wrong-0013-output"


def scene(value):
    value["scene_hash"] = "0" * 64


def begin_episode(value):
    value["episode_id"] = "incorrect"


def end_id(value):
    value["action_id"] = "incorrect"


def command_span(value):
    value[-1]["command_seq_end"] += 1


def success(value):
    value[-1]["result"]["success"] = True


def wall(value):
    value["terminal"]["upper_ns"] += 1


def safety(value):
    value["independent_t5_outcome"]["safety_events"] = []


def window(value):
    value["independent_t5_outcome"]["evidence_samples"] -= 1


def terminal(value):
    value["placement"]["final_center_m"][0] += 0.01


CASES = {
    "wrong_allocation_protocol": ("recovery-0013-attempt-1.json", assignment),
    "wrong_allocation_output": ("recovery-0013-attempt-1.json", output),
    "wrong_scene": ("attempt.json", scene),
    "wrong_begin_episode": ("teacher-dispatch-02-begin.json", begin_episode),
    "wrong_end_id": ("teacher-dispatch-02-end.json", end_id),
    "wrong_command_range": ("teacher-actions.json", command_span),
    "accepted_as_success": ("teacher-actions.json", success),
    "bad_wall_upper": ("wall-terminal.json", wall),
    "missing_safety": ("physical-terminal.json", safety),
    "exclusive_teacher_window": ("physical-terminal.json", window),
    "bad_cold_terminal": ("cold-a.json", terminal),
}


def main(path):
    had_read, had_lines = reader.read, reader.lines
    receipts = {}
    for case, (target, mutate) in CASES.items():
        applied = False

        def changed(item, *, target=target, mutate=mutate):
            nonlocal applied
            value = had_read(item)
            if item.name == target:
                applied = True
                mutate(value)
            return value

        with patch.object(reader, "read", changed):
            try:
                reader.readback()
            except AssertionError:
                assert applied
                receipts[case] = "REJECTED"
            else:
                raise AssertionError(f"{case} was accepted")

    def truncated(name):
        rows = had_lines(name)
        return rows[:-1] if name == "raw-step-journal.jsonl" else rows

    with patch.object(reader, "lines", truncated):
        try:
            reader.readback()
        except AssertionError:
            receipts["journal_sample_missing"] = "REJECTED"
        else:
            raise AssertionError("missing journal sample was accepted")

    with path.open("x") as stream:
        json.dump(receipts, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
