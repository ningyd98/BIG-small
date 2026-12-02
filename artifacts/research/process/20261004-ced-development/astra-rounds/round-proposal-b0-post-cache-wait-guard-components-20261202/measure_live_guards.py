"""Measure approved WAIT checks against a fresh software SQLite lease."""

import argparse
import base64
import io
import json
import os
import statistics
import struct
import sys
import time
from collections.abc import Mapping
from contextlib import ExitStack
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from measure_bootstrap_projections import HERE, NATIVE, check_pins, cold, timed
from PIL import Image

sys.path.insert(0, str(HERE.parent / "round-proposal-b0-native-wait-eight-step-profile-20261202"))
import run_wait_profile as profile  # noqa: E402

from cloud_edge_robot_arm.contracts.models import RobotState
from cloud_edge_robot_arm.edge.recovery.verification_router import VerificationBudget
from cloud_edge_robot_arm.repositories.event_autonomy import visual_bootstrap
from cloud_edge_robot_arm.research.pilot_worker import PilotWorkerAttempt
from cloud_edge_robot_arm.vision import worker_runtime
from cloud_edge_robot_arm.vision.execution import _VisualEpisode
from cloud_edge_robot_arm.vision.observations import RGBDObservation


class SoftwareRobot:
    """Synthetic robot state; no simulation or robotics transport is attached."""

    def __init__(self):
        self.state = RobotState(connected=True)

    def get_state(self):
        return self.state


class GuardFixture:
    check_active = _VisualEpisode.check_active
    worker_call = _VisualEpisode.worker_call

    def __init__(self, owner, runtime):
        self.policy = SimpleNamespace(cancelled=owner.cancelled)
        self.worker_runtime = runtime
        self.backend = SimpleNamespace(_episode_id=runtime.episode_id)
        self.robot = SoftwareRobot()
        self.deadline = time.monotonic() + owner.remaining_s()


def capture_frame():
    png = io.BytesIO()
    Image.new("RGB", (320, 240), (50, 70, 90)).save(png, format="PNG")
    return RGBDObservation(
        frame_id="software-guard-frame",
        captured_at=datetime.now(UTC),
        sim_time_s=0,
        width=320,
        height=240,
        rgb_png_base64=base64.b64encode(png.getvalue()).decode(),
        depth_float32_base64=base64.b64encode(struct.pack("<f", 0.5) * (320 * 240)).decode(),
        intrinsics=(160, 160, 160, 120),
        camera_to_world=(1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1),
        source="mujoco_camera",
        episode_id="software-guard-episode",
        calibration_version="software-guard-calibration",
    )


def guarded(timer, action):
    runtime_class = worker_runtime.VisualWorkerRuntime
    record_class = visual_bootstrap.VisualBootstrapRecord
    targets = (
        (runtime_class, "check_active", "worker_active"),
        (runtime_class, "_validate_role_sources", "role_validate"),
        (runtime_class, "_read_lease", "runtime_lease"),
        (runtime_class, "validates_wait_policy", "wait_policy"),
        (runtime_class, "assert_owned_plan_wait", "owned_wait"),
        (runtime_class, "_runtime_option_sources", "job_options"),
        (PilotWorkerAttempt, "cancelled", "cancelled"),
        (PilotWorkerAttempt, "_read_lease", "pilot_lease"),
        (SoftwareRobot, "get_state", "robot_state"),
        (Path, "read_bytes", "file_bytes"),
    )
    properties = (
        (runtime_class, "bootstrap", "sql_bootstrap"),
        (runtime_class, "episode_id", "episode_identity"),
        (runtime_class, "is_adopted", "adoption"),
        (runtime_class, "verification_state", "runtime_budget"),
        (record_class, "definition", "record_definition"),
        (record_class, "verification_state", "record_budget"),
        (record_class, "terminal_reason", "record_terminal"),
    )
    original_load = visual_bootstrap._load
    long_load = timer.wrap(original_load, "_load", "full_frame_record_json")

    def load(raw):
        return (long_load if len(raw) > 1_000_000 else original_load)(raw)

    with ExitStack() as stack:
        stack.enter_context(timer.install(targets))
        stack.enter_context(patch.object(visual_bootstrap, "_load", load))
        original_pin = worker_runtime.pin_worker_source_inventory
        stack.enter_context(
            patch.object(
                worker_runtime,
                "pin_worker_source_inventory",
                timer.wrap(original_pin, "pin_worker_source_inventory", "inventory"),
            )
        )
        for cls, name, group in properties:
            original = getattr(cls, name)
            stack.enter_context(
                patch.object(cls, name, property(timer.wrap(original.fget, name, group)))
            )
        with timer.enabled(), timer.span("check", "unattributed"):
            action()
    report = timer.report()
    assert all(not span["error"] for span in report["spans"])
    return {
        "wall_ns": report["owner_wall_ns"],
        "cpu_ns": report["owner_cpu_ns"],
        "calls": report["owner_calls_by_group"],
        "self_wall_ns": report["owner_self_wall_ns_by_group"],
        "inclusive_wall_ns": {
            group: sum(
                span["inclusive_wall_ns"] for span in report["spans"] if span["group"] == group
            )
            for group in report["owner_calls_by_group"]
        },
    }


def measure(owner, planner, binding, reverse):
    limits = binding.edge_policy["verification_budget"]
    assert isinstance(limits, Mapping) and planner.model_snapshot is not None
    runtime = worker_runtime.VisualWorkerRuntime(
        owner.source,
        episode_id="software-guard-episode",
        instruction=owner.instruction,
        role_binding=binding,
        model_snapshot_hash=planner.model_snapshot.digest(),
        verification_limits=VerificationBudget(**limits),
    )
    fixture = GuardFixture(owner, runtime)
    state = fixture.robot.get_state()
    capture = runtime.reserve_capture(state, initial=True)
    runtime.complete_capture(capture, capture_frame(), state)
    claim = runtime.reserve_plan(state)
    current = runtime.bootstrap
    assert current.revision == 3 and current.pending_claim_id == claim
    assert len(current.to_json()) > 1_000_000 and len(owner.source.source_hashes) == 53
    checkpoints = {
        "active": fixture.check_active,
        "owned_wait": lambda: runtime.assert_owned_plan_wait(claim, state),
    }
    measured = {}
    for name, check in checkpoints.items():
        direct, probes = [], []
        for _ in range(12):
            if reverse:
                probes.append(guarded(profile.WaitTiming(), check))
            direct.append(timed(check)[1])
            if not reverse:
                probes.append(guarded(profile.WaitTiming(), check))
        assert all(row["calls"] == probes[0]["calls"] for row in probes)
        measured[name] = {"direct": direct, "probed": probes}
    noise = [guarded(profile.WaitTiming(), lambda: None)["wall_ns"] for _ in range(12)]
    assert runtime.bootstrap.digest() == current.digest()
    return {
        "row_chars": len(current.to_json()),
        "source_files": len(owner.source.source_hashes),
        "measurements": measured,
        "empty_probe_median_ns": statistics.median(noise),
        "cloud_requests": 0,
        "physical_steps": 0,
        "scope": "SOFTWARE_ONLY_AUTHENTIC_SQLITE_JOB_AND_WAIT_GUARDS",
    }


def main(output, reverse):
    sys.addaudithook(cold.no_network)
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    pins = check_pins()
    previous = profile.previous
    planner, binding = previous.bind_offline_role(previous.check_pins())
    registration = cold.read(NATIVE / "registration.json")
    scene = previous.SceneSpec.model_validate(registration["scene"])
    assignment = previous.assignment(scene, registration)
    assignment["assignment_id"] = "software-only-guard-measurement"
    output.mkdir(mode=0o700)
    directory = output / "case"
    directory.mkdir()
    with PilotWorkerAttempt(
        planner=planner,
        binding=binding,
        assignment=assignment,
        directory=directory,
        runtime_directory=output / "runtime",
        timeout_s=120,
    ) as owner:
        receipt = measure(owner, planner, binding, reverse)
    receipt["verified_pins"] = pins
    with (output / "result.json").open("x") as file:
        json.dump(receipt, file, indent=2, sort_keys=True)
        file.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reverse", action="store_true")
    args = parser.parse_args()
    main(args.output, args.reverse)
