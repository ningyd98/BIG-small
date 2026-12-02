"""Compare the two independently reset native LIFT prefixes."""

import argparse
import hashlib
import json
from collections import Counter
from datetime import datetime
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


def stable_rows(rows, varying):
    return [{key: value for key, value in row.items() if key not in varying} for row in rows]


def normalized_actions(trace):
    normalized = []
    for action in trace["actions"]:
        result = dict(action["result"])
        for key in ("action_id", "started_at", "finished_at"):
            result.pop(key)
        normalized.append(
            {
                **{
                    key: value
                    for key, value in action.items()
                    if key not in {"episode_id", "result"}
                },
                "result": result,
            }
        )
    return normalized


def verify_chain(trace):
    clock = [datetime.fromisoformat(row["captured_at"]) for row in trace["explicit"]]
    assert len(clock) == len(set(clock)) == 5 and clock == sorted(clock)
    chain = trace["frame_chain"]
    for previous, current in zip(chain[:-1], chain[1:], strict=True):
        assert previous["next_observation_id"] == current["observation_id"]
        assert previous["next_checksum"] == current["observation_checksum"]
    assert len({row["frame_id"] for row in trace["explicit"]}) == 5
    assert [row["action_id"] for row in trace["frame_chain"]] == [
        row["result"]["action_id"] for row in trace["actions"]
    ]
    afters = [row[1] for row in trace["checkpoints"] if row[0] == "AFTER_CAPTURE"]
    assert afters == [row["step"] for row in trace["explicit"]]
    assert len(trace["capture_counts"]) >= 1


def lift_wall(trace):
    start = [row[3] for row in trace["checkpoints"] if row[0] == "BEFORE_ACTION"][-1]
    end = [row[3] for row in trace["checkpoints"] if row[0] == "AFTER_ACTION"][-1]
    return end - start


def verify_native_rows(trace, samples):
    states, actuators, commands = (
        samples[name] for name in ("physics.json", "actuators.json", "commands.json")
    )
    episode = trace["episode_id"]
    assert all(
        row["episode_id"] == episode for rows in (states, actuators, commands) for row in rows
    )
    assert len(states) == 3301 and len(actuators) == 3300 and commands
    states_by_step = {row["physics_step"]: row for row in states}
    assert sorted(states_by_step) == list(range(1, 3301))
    assert [row["physics_step"] for row in states] == sorted(row["physics_step"] for row in states)
    assert all(states_by_step[row["physics_step"]] == row for row in states)
    assert [row["physics_step"] for row in actuators] == list(range(1, 3301))
    assert actuators[0]["sim_time_s"] == 0.0
    assert all(
        row["sim_time_s"] == states_by_step[row["physics_step"] - 1]["sim_time_s"]
        for row in actuators[1:]
    )
    assert [row["command_seq"] for row in commands] == list(range(1, len(commands) + 1))
    assert all(
        row["sim_time_s"] == states_by_step[row["physics_step"]]["sim_time_s"] for row in commands
    )
    assert [row["physics_step"] for row in commands] == sorted(
        row["physics_step"] for row in commands
    )
    previous_end = 1
    for action in trace["actions"]:
        assert action["episode_id"] == episode
        start, end = action["command_seq_start"], action["command_seq_end"]
        assert start == previous_end and start < end <= len(commands) + 1
        assert all(
            action["start_step"] <= row["physics_step"] <= action["end_step"]
            for row in commands[start - 1 : end - 1]
        )
        previous_end = end
    assert previous_end == len(commands) + 1


def compare(baseline, candidate):
    left, right = (read(directory / "trace.json") for directory in (baseline, candidate))
    for trace in (left, right):
        assert trace["outcome"] == "LIFT_PREFIX_COMPLETE"
        assert trace["canonical_allocations"] == 0
        assert trace["random_before"] == trace["random_after"]
        assert [item["result"]["action_type"] for item in trace["actions"]] == [
            "MOVE_ABOVE",
            "APPROACH",
            "GRASP",
            "LIFT",
        ]
        assert all(item["result"]["success"] for item in trace["actions"])
        verify_chain(trace)
    for key in (
        "row_scene_hash",
        "renderer",
        "fault_events",
        "terminal_step",
        "native_state_hashes",
        "random_before",
        "random_after",
    ):
        assert left[key] == right[key], key
    skip = {"captured_at", "frame_id"}
    assert stable_rows(left["explicit"], skip) == stable_rows(right["explicit"], skip)
    assert normalized_actions(left) == normalized_actions(right)
    assert [item[:3] for item in left["checkpoints"]] == [item[:3] for item in right["checkpoints"]]
    names = ("physics.json", "actuators.json", "commands.json")
    runs = [{name: read(directory / name) for name in names} for directory in (baseline, candidate)]
    verify_native_rows(left, runs[0])
    verify_native_rows(right, runs[1])
    raw_counts = {}
    for name in names:
        rows = [stable_rows(run[name], {"episode_id"}) for run in runs]
        assert rows[0] == rows[1], name
        raw_counts[name] = len(rows[0])
    assert left["capture_counts"]["teacher.implicit"] > 0
    assert right["capture_counts"].get("teacher.implicit", 0) == 0
    assert (
        left["capture_counts"]["teacher.explicit"]
        == right["capture_counts"]["teacher.explicit"]
        == 5
    )
    assert right["fault_to_prefix_wall_ns"] < left["fault_to_prefix_wall_ns"]
    assert lift_wall(right) < lift_wall(left)
    timing = {}
    raw_hashes = {}
    for directory, trace in ((baseline, left), (candidate, right)):
        rendered = Counter((phase, kind, label) for phase, kind, label, _ in trace["render_passes"])
        timing[trace["mode"]] = {
            "fault_to_lift_post_capture_ns": trace["fault_to_prefix_wall_ns"],
            "lift_action_ns": lift_wall(trace),
            "capture_counts": trace["capture_counts"],
            "capture_ns": trace["capture_ns"],
            "render_pass_counts": {".".join(k): v for k, v in rendered.items()},
        }
        raw_hashes[trace["mode"]] = {
            name: hashlib.sha256((directory / name).read_bytes()).hexdigest()
            for name in ("trace.json", *names)
        }
    return {
        "scope": "NATIVE_LIFT_PREFIX_DIAGNOSTIC",
        "identical_physical_and_actuator_rows": raw_counts,
        "identical_explicit_capture_boundaries": 5,
        "identical_timing_checkpoint_positions": len(left["checkpoints"]),
        "renderer": left["renderer"],
        "row_scene_hash": left["row_scene_hash"],
        "terminal_step": left["terminal_step"],
        "timing": timing,
        "private_sha256": raw_hashes,
        "canonical_allocations": 0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.baseline, args.candidate), indent=2, sort_keys=True))
