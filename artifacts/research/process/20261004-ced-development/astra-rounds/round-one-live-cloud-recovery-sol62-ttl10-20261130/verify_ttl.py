"""Offline replay and microsecond-boundary checks for the cloud reply TTL."""

import argparse
import json
import runpy
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from cloud_edge_robot_arm.vision import supervision
from cloud_edge_robot_arm.vision.capture import MuJoCoCaptureSession


def verify(runner_path: Path, prior_context: Path, prior_response: Path):
    runner = runpy.run_path(str(runner_path))
    captured = supervision.SupervisionContext.model_validate_json(prior_context.read_text())
    body = json.loads(prior_response.read_bytes())
    reply = supervision.SupervisionDecision.model_validate_json(
        body["choices"][0]["message"]["content"], strict=True
    )

    def at_age(seconds, ttl, decision=reply):
        class FixedTime(datetime):
            @classmethod
            def now(cls, _tz=None):
                return captured.captured_at + timedelta(seconds=seconds)

        with patch.object(supervision, "datetime", FixedTime):
            return supervision.decide_supervision(decision, captured, captured, maximum_age_s=ttl)

    assert at_age(5.368453, 5.0) == "DISCARD"
    actual = at_age(5.368453, runner["MAX_CLOUD_AGE"])
    assert actual == "CONTINUE", f"historical reply at 5.368453 seconds: {actual}"
    outcomes = {
        "-0.000001": at_age(-0.000001, runner["MAX_CLOUD_AGE"]),
        "5.368453": actual,
        "10.000000": at_age(10, runner["MAX_CLOUD_AGE"]),
        "10.000001": at_age(10.000001, runner["MAX_CLOUD_AGE"]),
        "wrong_frame": at_age(
            1, runner["MAX_CLOUD_AGE"], reply.model_copy(update={"observation_id": "wrong"})
        ),
    }
    assert outcomes == {
        "-0.000001": "DISCARD",
        "5.368453": "CONTINUE",
        "10.000000": "CONTINUE",
        "10.000001": "DISCARD",
        "wrong_frame": "REJECT",
    }, outcomes

    config = runner["SimulatorConfig"](
        model_path=str(runner["ASSET"]), camera_width=640, camera_height=480, seed=31
    )
    with MuJoCoCaptureSession(config) as capture:
        frame = capture.capture()
        runner["validate_fixture_rgbd"](frame, frame.episode_id)
        stale = frame.model_copy(update={"captured_at": frame.captured_at - timedelta(seconds=6)})
        try:
            runner["validate_fixture_rgbd"](stale, frame.episode_id)
        except runner["Refusal"] as exc:
            assert str(exc) == "LOCAL_FRAME_NOT_CURRENT"
        else:
            raise AssertionError("6 second old local frame was accepted")
    print(
        json.dumps(
            {
                "cloud_reply_max_age_s": runner["MAX_CLOUD_AGE"],
                "local_frame_max_age_s": runner["MAX_LOCAL_FRAME_AGE"],
                "original_policy": "DISCARD",
                "boundaries": outcomes,
                "local_frame_age_6_s": "REJECT",
                "cloud_requests": 0,
                "motion_commands": 0,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("runner", type=Path)
    cli.add_argument("prior_context", type=Path)
    cli.add_argument("prior_response", type=Path)
    args = cli.parse_args()
    verify(args.runner, args.prior_context, args.prior_response)
