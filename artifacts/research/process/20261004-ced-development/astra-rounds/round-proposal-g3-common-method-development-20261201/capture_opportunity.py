"""Collect one blind input and one independent physical stream per fresh reset."""

from __future__ import annotations

import argparse
import base64
import copy
import fcntl
import io
import json
import os
import sys
import time
from collections.abc import Mapping
from contextlib import ExitStack
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import numpy as np
from PIL import Image
from scripts.graduation import dynamic_vision as runtime
from scripts.graduation.perception_io import ROOT
from scripts.graduation.proposal_translated_cases import TranslatedEpisode
from sealed_bytes import pinned, sha, write

from cloud_edge_robot_arm.vision.owner_registration import RegisteredGroundingPolicyV2

RUNTIME = "4dadac8ccb51a09a3236ae146c1c128f137e0057"
REFERENCE = "74d1ad95667e44adf7a76df0cc53d93a56a4d39697c40d840a94c0d016435cb5"
SLOT_ORDER = ("P", "N")
TTL_S = 5
POST_EXPIRY_MARGIN_S = 0.25


def verified_imports(expected):
    actual = {}
    for name, module in sorted(sys.modules.items()):
        if not (name.startswith("cloud_edge_robot_arm") or name.startswith("scripts.graduation")):
            continue
        file = getattr(module, "__file__", None)
        if file is None:
            continue
        path = Path(file).resolve()
        relative = path.relative_to(ROOT).as_posix()
        expected_sha = expected.get(relative)
        if expected_sha is None or sha(path) != expected_sha:
            raise ValueError(f"unexpected runtime import: {name}")
        actual[name] = {"file": relative, "sha256": expected_sha}
    return actual


def prepare(directory, reference, catalog_path):
    original = pinned(reference, REFERENCE)
    catalog = json.loads(catalog_path.read_bytes())
    if runtime.inventory() != catalog:
        raise ValueError("runtime differs from the reviewed inventory")
    source_case = original["case"]
    geometry = original["geometry"]
    if (
        source_case["id"] != "t01-nominal"
        or source_case["view"] != "nominal"
        or source_case["visual_stages_in_order"][0] != "MOVE_ABOVE"
        or sha(ROOT / geometry["asset_path"]) != original["asset_sha256"]
    ):
        raise ValueError("source does not identify the reviewed single placement")
    directory.mkdir(mode=0o700)
    allocation = {
        "schema": "g3.native-common-opportunity.development.v1",
        "baseline": RUNTIME,
        "component_catalog_sha256": runtime.digest(catalog),
        "reference_sha256": REFERENCE,
        "asset_sha256": original["asset_sha256"],
        "geometry": geometry,
        "intent_descriptor": {"stages": ["MOVE_ABOVE"], "model_calls": 0},
        "ordinary_ttl_s": TTL_S,
        "expiry_margin_s": POST_EXPIRY_MARGIN_S,
        "formal_claims": 0,
    }
    slots = {}
    for slot in SLOT_ORDER:
        case = {
            key: source_case[key]
            for key in ("view", "reset_fixture_center_m", "yaw_rad", "visual_seed")
        }
        case.update(
            id=slot,
            visual_id="proposal-g3-common-development/" + uuid4().hex,
            visual_stages_in_order=["MOVE_ABOVE"],
        )
        path = directory / f"{slot}.allocation.json"
        write(path, {**allocation, "case": case, "delay": slot == "N"})
        slots[slot] = {"allocation_sha256": sha(path), "opportunity": case["visual_id"]}
    write(
        directory / "assignment.json",
        {
            "created_at": datetime.now(UTC).isoformat(),
            "runtime": RUNTIME,
            "same_scene_placement": "t01-nominal",
            "order": SLOT_ORDER,
            "slots": slots,
        },
    )


class OpportunityEpisode(TranslatedEpisode):
    def __init__(self, directory, allocation, allocation_sha, catalog):
        super().__init__(directory, allocation, allocation_sha, catalog)
        self.pre = None
        self.guard = None
        self.reference = None
        self.actuators = []
        self.pixel_blobs = {}
        self.reference_failure = None
        self.capture_clock = None

    def run(self):
        reset = self.backend.reset
        with ExitStack() as scope:

            def reset_observed(scenario):
                reset(scenario)
                scope.enter_context(self.backend.observe_actuator_steps(self.actuators.append))

            with patch.object(self.backend, "reset", reset_observed):
                super().run()

    def capture(self, label):
        if label != "registration-handoff":
            return super().capture(label)
        before = datetime.now(UTC), time.monotonic_ns()
        observation = super().capture(label)
        after = datetime.now(UTC), time.monotonic_ns()
        self.capture_clock = {
            "before_utc": before[0].isoformat(),
            "before_monotonic_ns": before[1],
            "after_utc": after[0].isoformat(),
            "after_monotonic_ns": after[1],
        }
        try:
            self.capture_independent_reference(observation)
        except (RuntimeError, ValueError) as error:
            self.reference_failure = {"type": type(error).__name__, "reason": str(error)}
        return observation

    def capture_independent_reference(self, observation):
        backend = self.backend
        before = backend.current_physics_observation()
        cached = backend.get_sensor_frame()
        frame, instances, labels, states = backend.capture_sensor_frame_with_instances()
        after = backend.current_physics_observation()
        rgb = Image.open(io.BytesIO(base64.b64decode(observation.rgb_png_base64))).tobytes()
        depth = np.asarray(frame.depth, dtype="<f4").tobytes()
        if not (
            before == after
            and backend.get_sensor_frame() is cached
            and before.episode_id == frame.episode_id == observation.episode_id
            and before.sim_time_s == frame.sim_time_s == observation.sim_time_s
            and list(frame.intrinsics) == list(observation.intrinsics)
            and list(frame.camera_to_world) == list(observation.camera_to_world)
            and frame.calibration_version == observation.calibration_version
            and frame.rgb == rgb
            and depth == base64.b64decode(observation.depth_float32_base64)
            and frame.valid_mask == base64.b64decode(observation.valid_mask_base64)
            and len(states) == 3
            and len(set(states)) == 1
        ):
            raise ValueError("independent optical capture did not match the retained source")
        self.pixel_blobs = {
            "rgb.u8": rgb,
            "depth.f32": depth,
            "valid.u8": frame.valid_mask,
            "instances.i32": np.asarray(instances, dtype="<i4").tobytes(),
        }
        self.reference = {
            "source_observation_id": observation.frame_id,
            "checksum_sha256": observation.checksum_sha256,
            "calibration_version": observation.calibration_version,
            "offline_capture_id": frame.frame_id,
            "captured_at": observation.captured_at.isoformat(),
            "offline_captured_at": frame.captured_at.isoformat(),
            "intrinsics": list(frame.intrinsics),
            "camera_to_world": list(frame.camera_to_world),
            "width": frame.width,
            "height": frame.height,
            "states": list(states),
            "labels": labels,
            "physics": runtime.plain(before),
        }

    def admission(self, obs, phase, contract, step, binding, started, clearance):
        if phase != "PRE":
            return super().admission(obs, phase, contract, step, binding, started, clearance)
        evaluate = runtime.evaluate_registered_conditions_v2
        snapshots = []

        def observe(conditions, snapshot, **kwargs):
            verdicts = evaluate(conditions, snapshot, **kwargs)
            snapshots.append(snapshot)
            return verdicts

        with patch.object(runtime, "evaluate_registered_conditions_v2", observe):
            super().admission(obs, phase, contract, step, binding, started, clearance)
        (snapshot,) = snapshots
        if snapshot.observation is not obs:
            raise ValueError("wrong observed PRE reference")
        policy = RegisteredGroundingPolicyV2.for_original(
            self.original,
            self.original.source_hashes,
            region_policy=json.loads(self.registered._nominal_policy),
        )
        if policy.digest() != binding.to_payload()["prepared"]["grounding_policy_hash"]:
            raise ValueError("wrong observed grounding policy")
        self.pre = {
            "contract": contract.model_dump(mode="json"),
            "step": step.model_dump(mode="json"),
            "binding": binding.to_payload(),
            "binding_sha256": binding.digest(),
            "original_sha256": self.original.digest(),
            "snapshot": runtime.plain(snapshot),
            "registered": copy.deepcopy(self.action["pre"]),
            "capture_clock": self.capture_clock,
            "policy": {
                "minimum_height_m": policy.minimum_height_m,
                "clearance_m": policy.clearance_m,
            },
        }

    def active(self):
        active = super().active
        if self.pre is None or self.guard is not None or self.phase != "SERVO_REFERENCE":
            return active()
        frame, expiry = self.pending_dispatch
        before_state = self.backend.current_physics_observation()
        before_commands = len(self.backend.command_records)
        delay_start = time.monotonic_ns()
        if self.alloc["delay"]:
            deadline = max(expiry, frame.captured_at + timedelta(seconds=TTL_S))
            remaining = (deadline - datetime.now(UTC)).total_seconds() + POST_EXPIRY_MARGIN_S
            if remaining > 0:
                time.sleep(remaining)
        before_mono = time.monotonic_ns()
        before_utc = datetime.now(UTC)
        stop = None
        try:
            return active()
        except Exception as error:
            stop = {"type": type(error).__name__, "reason": str(error)}
            raise
        finally:
            after_utc = datetime.now(UTC)
            after_mono = time.monotonic_ns()
            after_state = self.backend.current_physics_observation()
            self.guard = {
                "before_utc": before_utc.isoformat(),
                "after_utc": after_utc.isoformat(),
                "before_monotonic_ns": before_mono,
                "after_monotonic_ns": after_mono,
                "delay_started_monotonic_ns": delay_start,
                "before_step": before_state.physics_step,
                "after_step": after_state.physics_step,
                "episode_id": before_state.episode_id,
                "frame_id": frame.frame_id,
                "checksum_sha256": frame.checksum_sha256,
                "binding_sha256": self.pending_binding,
                "command_count_before": before_commands,
                "command_count_after": len(self.backend.command_records),
                "held_physical_state": before_state == after_state,
                "stop": stop,
            }


def finish_capture(episode, directory, allocation, imports, sys_path):
    native = directory / "native"
    truth_dir = directory / "truth"
    blind_dir = directory / "blind"
    truth_dir.mkdir(mode=0o700)
    blind_dir.mkdir(mode=0o700)
    source_run = json.loads((native / "run.json").read_bytes())
    acquisition = json.loads((native / "offline-truth.json").read_bytes())
    claim = {
        "allocation_sha256": episode.alloc_sha,
        "slot": allocation["case"]["id"],
        "opportunity": allocation["case"]["visual_id"],
        "delayed": allocation["delay"],
    }
    ready = episode.pre is not None and episode.guard is not None
    if ready:
        write(blind_dir / "input.json", {**claim, "pre": episode.pre, "guard": episode.guard})
    else:
        write(blind_dir / "unavailable.json", claim)
    files = {}
    for name, blob in episode.pixel_blobs.items():
        path = truth_dir / name
        with path.open("xb") as stream:
            stream.write(blob)
        files[name] = sha(path)
    write(
        truth_dir / "data.json",
        {
            **claim,
            "offline_pixels_sha256": files,
            "reference": episode.reference,
            "reference_failure": episode.reference_failure,
            "guard": episode.guard,
            "physics": acquisition["samples"],
            "actuators": runtime.plain(episode.actuators),
            "commands": episode.backend.command_records,
            "action": source_run["actions"][0],
            "stop": source_run.get("stop"),
            "geometry": allocation["geometry"],
            "asset_sha256": allocation["asset_sha256"],
            "runtime": allocation["baseline"],
            "actual_imports": imports,
            "sys_path": sys_path,
        },
    )
    write(
        directory / "capture-seal.json",
        {
            **claim,
            "truth_sha256": sha(truth_dir / "data.json"),
            "blind_sha256": sha(blind_dir / ("input.json" if ready else "unavailable.json")),
            "native_seal_sha256": sha(native / "acquisition-seal.json"),
            "blind_available": ready,
        },
    )


def collect(directory, slot, catalog_path, tree_manifest_path, lock_path):
    if (
        os.environ.get("MUJOCO_GL") != "egl"
        or os.environ.get("BIGSMALL_VLM_ALLOW_PAID_CALL") != "false"
        or os.environ.get("REAL_MOTION_DISPATCH_ENABLED") != "false"
    ):
        raise ValueError("the isolated EGL-only offline environment is required")
    manifest = json.loads((directory / "assignment.json").read_bytes())
    row = manifest["slots"][slot]
    alloc = pinned(directory / f"{slot}.allocation.json", row["allocation_sha256"])
    if (
        alloc["case"]["id"] != slot
        or alloc["case"]["visual_id"] != row["opportunity"]
        or alloc["case"]["visual_stages_in_order"] != ["MOVE_ABOVE"]
        or alloc["delay"] != (slot == "N")
        or alloc["baseline"] != RUNTIME
        or alloc["ordinary_ttl_s"] != TTL_S
        or alloc["expiry_margin_s"] != POST_EXPIRY_MARGIN_S
        or manifest["order"] != list(SLOT_ORDER)
        or (slot == "N" and not (directory / "P" / "capture-seal.json").is_file())
    ):
        raise ValueError("same-episode acquisition order or identity mismatch")
    catalog = json.loads(catalog_path.read_bytes())
    expected = json.loads(tree_manifest_path.read_bytes())
    if (
        runtime.inventory() != catalog
        or runtime.digest(catalog) != alloc["component_catalog_sha256"]
        or not isinstance(expected, Mapping)
    ):
        raise ValueError("unexpected runtime inventory")
    verified_imports(expected)
    with lock_path.open("a+b") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        destination = directory / slot
        destination.mkdir(mode=0o700)
        native = destination / "native"
        native.mkdir(mode=0o700)
        write(destination / "started.json", {"argv": sys.argv, "at": datetime.now(UTC).isoformat()})
        episode = OpportunityEpisode(native, alloc, row["allocation_sha256"], catalog)
        try:
            episode.run()
            finish_capture(episode, destination, alloc, verified_imports(expected), sys.path)
        finally:
            episode.backend.shutdown()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    allocate = sub.add_parser("allocate")
    allocate.add_argument("directory", type=Path)
    allocate.add_argument("reference", type=Path)
    allocate.add_argument("catalog", type=Path)
    run = sub.add_parser("collect")
    run.add_argument("directory", type=Path)
    run.add_argument("slot", choices=SLOT_ORDER)
    run.add_argument("catalog", type=Path)
    run.add_argument("tree_manifest", type=Path)
    run.add_argument("lock", type=Path)
    args = parser.parse_args()
    if args.command == "allocate":
        prepare(args.directory, args.reference, args.catalog)
    else:
        collect(args.directory, args.slot, args.catalog, args.tree_manifest, args.lock)


if __name__ == "__main__":
    main()
