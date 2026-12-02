"""Audit RGB-D clock identity and exercise the passive readback without changing the originals."""

import argparse
import json
import sys
from copy import deepcopy
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from passive_collection import FRAME_STEPS, bridge, check_steps, rows  # noqa: E402


def validate_frame_stamp(row, frame):
    if frame["checksum_sha256"] != row["frame_checksum"] or datetime.fromisoformat(
        frame["captured_at"]
    ) != datetime.fromisoformat(row["captured_at"]):
        raise ValueError("retained UTC or frame checksum differs")


def frame_index(index):
    if [event["step"] for event in index] != FRAME_STEPS[: len(index)]:
        raise ValueError("registered frame order changed")


def check(session):
    bodies = rows(session / "physics.jsonl")
    controls = rows(session / "actuators.jsonl")
    index = rows(session / "frames.jsonl")
    result = bridge.read(session / "terminal.json")
    check_steps(bodies, controls, result)
    frame_index(index)
    for event in index:
        frame = bridge.read(session / event["observation_file"])
        validate_frame_stamp(event, frame)
        assert frame["episode_id"] == result["episode"]
        assert recorded_frame_artifact(session, event) == event["sha256"]
    outcomes = {
        "missing_steps": bridge.refusal(
            lambda: check_steps(bodies[:-1], controls, result), "continuous step records missing"
        ),
        "reordered_steps": bridge.refusal(
            lambda: check_steps([bodies[1], bodies[0], *bodies[2:]], controls, result),
            "physics episode, safety, or time alignment changed",
        ),
        "wrong_episode": bridge.refusal(
            lambda: check_steps(
                [bodies[0] | {"episode_id": "wrong"}, *bodies[1:]], controls, result
            ),
            "physics episode, safety, or time alignment changed",
        ),
        "fake_sim_time": bridge.refusal(
            lambda: check_steps([bodies[0] | {"sim_time_s": 5.0}, *bodies[1:]], controls, result),
            "physics episode, safety, or time alignment changed",
        ),
        "nonempty_commands": bridge.refusal(
            lambda: check_steps(bodies, controls, result | {"external_commands": 1}),
            "passive run contains unexpected effects",
        ),
    }
    if len(index) >= 2:
        outcomes["reordered_frames"] = bridge.refusal(
            lambda: frame_index([index[1], index[0], *index[2:]]), "registered frame order changed"
        )
        original = bridge.read(session / index[0]["observation_file"])
        outcomes["wrong_frame_from_same_episode"] = bridge.refusal(
            lambda: validate_frame_stamp(index[1], original),
            "retained UTC or frame checksum differs",
        )
        altered = deepcopy(index[0])
        altered["captured_at"] = "2000-01-01T00:00:00+00:00"
        outcomes["shifted_utc"] = bridge.refusal(
            lambda: validate_frame_stamp(altered, original),
            "retained UTC or frame checksum differs",
        )
    return {
        "verified_utc_frame_records": len(index),
        "negative_controls": outcomes,
        "native_terminal_sha256": bridge.sha(session / "terminal.json"),
    }


def recorded_frame_artifact(session, event):
    return bridge.sha(session / event["observation_file"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    with args.out.open("x") as handle:
        json.dump(check(args.session), handle, indent=2, sort_keys=True)
        handle.write("\n")
