"""Replay the original optical noise with a detached RNG and register exact channels."""

from __future__ import annotations

import argparse
import base64
import copy
import fcntl
import hashlib
import io
import json
import os
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import capture_opportunity as acquisition
import numpy as np
from PIL import Image
from sealed_bytes import digest, pinned, sha, write


def rng_digest(generator):
    return digest(acquisition.runtime.plain(generator.bit_generator.state))


def replay_generators(source):
    first = copy.deepcopy(source)
    second = copy.deepcopy(source)
    ids = {id(generator.bit_generator) for generator in (source, first, second)}
    if (
        len(ids) != 3
        or type(first.bit_generator) is not type(source.bit_generator)
        or type(second.bit_generator) is not type(source.bit_generator)
        or rng_digest(source) != rng_digest(first)
        or rng_digest(source) != rng_digest(second)
    ):
        raise ValueError("unable to detach the original random state")
    return first, second


def require_parity(checks):
    if not checks or not all(value is True for value in checks.values()):
        names = sorted(key for key, value in checks.items() if value is not True)
        raise ValueError("exact optical parity failed: " + ", ".join(names))


def channel_data(observation, frame):
    with Image.open(io.BytesIO(base64.b64decode(observation.rgb_png_base64))) as image:
        mode = image.mode
        rgb = image.tobytes()
    source = {
        "rgb.u8": rgb,
        "depth.f32": base64.b64decode(observation.depth_float32_base64),
        "valid.u8": base64.b64decode(observation.valid_mask_base64),
    }
    offline = {
        "rgb.u8": frame.rgb,
        "depth.f32": np.asarray(frame.depth, dtype="<f4").tobytes(),
        "valid.u8": frame.valid_mask,
    }
    return mode, source, offline


def predicate_results(observation, frame, ids, labels, passes, mode, source, offline):
    n = frame.width * frame.height
    return {
        "episode": frame.episode_id == observation.episode_id,
        "scene": frame.scene_id == observation.scene_id,
        "sim_time": frame.sim_time_s == observation.sim_time_s,
        "calibration": frame.calibration_version == observation.calibration_version,
        "intrinsics": tuple(frame.intrinsics) == tuple(observation.intrinsics),
        "transform": tuple(frame.camera_to_world) == tuple(observation.camera_to_world),
        "dimensions": (frame.width, frame.height) == (observation.width, observation.height),
        "rgb_mode": mode == "RGB",
        "rgb_length": len(offline["rgb.u8"]) == len(source["rgb.u8"]) == 3 * n,
        "depth_length": len(offline["depth.f32"]) == len(source["depth.f32"]) == 4 * n,
        "mask_length": len(offline["valid.u8"]) == len(source["valid.u8"]) == n,
        "rgb_bytes": offline["rgb.u8"] == source["rgb.u8"],
        "depth_bytes": offline["depth.f32"] == source["depth.f32"],
        "mask_bytes": offline["valid.u8"] == source["valid.u8"],
        "instance_scope": len(ids) == n and "object_geom" in labels.values(),
        "instance_ids": set(ids) <= {-1, *labels},
        "three_physical_render_passes": len(passes) == 3 and len(set(passes)) == 1,
    }


def raw_digest(data):
    return hashlib.sha256(data).hexdigest()


class DetachedReferenceEpisode(acquisition.OpportunityEpisode):
    diagnostic = False

    def __init__(self, directory, allocation, allocation_sha, catalog):
        super().__init__(directory, allocation, allocation_sha, catalog)
        self.optical_audit = None
        self.optical_blobs = {}
        self.clone_rng = None
        self.source_rng_before = None

    def capture(self, label):
        if label == "registration-handoff":
            self.source_rng_before = rng_digest(self.backend._rng)
            self.clone_rng, _ = replay_generators(self.backend._rng)
        return super().capture(label)

    def capture_independent_reference(self, observation):
        backend = self.backend
        actual_rng = backend._rng
        after_original_rng = rng_digest(actual_rng)
        prior = backend.current_physics_observation()
        cached = backend.get_sensor_frame()
        camera = backend._camera
        data = backend._data
        before_hash = camera._physics_state_hash(data)
        before_commands = len(backend.command_records)
        kwargs = {
            "noise_std_m": backend._sensor_noise_std_m,
            "scene_id": observation.scene_id,
            "episode_id": observation.episode_id,
        }
        cloned_before = rng_digest(self.clone_rng)
        frame, instance, labels, passes = camera.capture_with_instances(
            data, rng=self.clone_rng, **kwargs
        )
        mode, source, offline = channel_data(observation, frame)
        legacy = None
        if self.diagnostic:
            next_draw, _ = replay_generators(actual_rng)
            old, _, _, _ = camera.capture_with_instances(data, rng=next_draw, **kwargs)
            _, _, legacy = channel_data(observation, old)
        later = backend.current_physics_observation()
        checks = predicate_results(
            observation, frame, instance, labels, passes, mode, source, offline
        )
        checks.update(
            same_physical_state=prior == later,
            same_held_tick=prior.physics_step == backend.total_physics_steps,
            held_render_state=all(value == before_hash for value in passes)
            and camera._physics_state_hash(data) == before_hash,
            native_frame_cache_unchanged=backend.get_sensor_frame() is cached,
            no_control_writes=before_commands == len(backend.command_records),
            cloned_prior_state=cloned_before == self.source_rng_before,
            replay_reaches_native_rng=rng_digest(self.clone_rng) == after_original_rng,
            live_rng_unchanged=rng_digest(actual_rng) == after_original_rng,
            rng_isolation=(
                type(actual_rng.bit_generator) is type(self.clone_rng.bit_generator)
                and actual_rng.bit_generator is not self.clone_rng.bit_generator
            ),
        )
        legacy_metrics = None
        if legacy is not None:
            old_depth = np.frombuffer(legacy["depth.f32"], dtype="<f4")
            real_depth = np.frombuffer(source["depth.f32"], dtype="<f4")
            legacy_metrics = {
                "depth_changed_pixels": int(np.count_nonzero(old_depth != real_depth)),
                "depth_max_difference_m": float(np.max(np.abs(old_depth - real_depth))),
                "rgb_bytes_equal": legacy["rgb.u8"] == source["rgb.u8"],
                "mask_bytes_equal": legacy["valid.u8"] == source["valid.u8"],
                "depth_sha256": raw_digest(legacy["depth.f32"]),
            }
        self.optical_audit = {
            "checks": checks,
            "physics_step": prior.physics_step,
            "episode": prior.episode_id,
            "frame_id": observation.frame_id,
            "offline_capture_id": frame.frame_id,
            "frame_checksum_sha256": observation.checksum_sha256,
            "effective_camera_noise_m": backend._sensor_noise_std_m,
            "camera_depth_source": str(camera._depth_source),
            "rng_class": type(actual_rng.bit_generator).__name__,
            "native_rng_before_sha256": self.source_rng_before,
            "native_rng_after_sha256": after_original_rng,
            "live_rng_final_sha256": rng_digest(actual_rng),
            "detached_rng_after_sha256": rng_digest(self.clone_rng),
            "source_channels": {
                k: {"sha256": raw_digest(v), "bytes": len(v)} for k, v in source.items()
            },
            "reference_channels": {
                k: {"sha256": raw_digest(v), "bytes": len(v)} for k, v in offline.items()
            },
            "legacy_next_draw": legacy_metrics,
        }
        if self.diagnostic:
            self.optical_blobs.update({f"source-{k}": v for k, v in source.items()})
            self.optical_blobs.update({f"reference-{k}": v for k, v in offline.items()})
            self.optical_blobs["next-draw-depth.f32"] = legacy["depth.f32"]
        require_parity(checks)
        self.pixel_blobs = {
            **offline,
            "instances.i32": np.asarray(instance, dtype="<i4").tobytes(),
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
            "states": list(passes),
            "labels": labels,
            "physics": acquisition.runtime.plain(prior),
        }

    def run(self):
        try:
            super().run()
        finally:
            if self.optical_audit is not None:
                write(self.raw / "detached-optical-audit.json", self.optical_audit)


class StationaryProbe(DetachedReferenceEpisode):
    diagnostic = True

    def execute(self, index):
        if index != 0 or self.backend.command_records or self.backend.total_physics_steps != 120:
            raise ValueError("stationary probe reached an unexpected actuation boundary")
        self.report["stationary_test_end_step"] = self.backend.total_physics_steps
        self.report["stationary_test_command_records"] = len(self.backend.command_records)


def verify_runtime(expected):
    if (
        os.environ.get("MUJOCO_GL") != "egl"
        or os.environ.get("BIGSMALL_VLM_ALLOW_PAID_CALL") != "false"
        or os.environ.get("REAL_MOTION_DISPATCH_ENABLED") != "false"
    ):
        raise ValueError("the preregistered software EGL environment is required")
    return acquisition.verified_imports(expected)


def probe(assignment, output, catalog_path, tree_manifest, lock_path):
    source = json.loads((assignment / "assignment.json").read_bytes())
    if (assignment / "N").exists():
        raise ValueError("original delayed slot is already consumed")
    alloc = pinned(assignment / "N.allocation.json", source["slots"]["N"]["allocation_sha256"])
    alloc["case"].update(id="stationary-preflight", visual_id="stationary-optical/" + uuid4().hex)
    alloc["delay"] = False
    catalog = json.loads(catalog_path.read_bytes())
    expected = json.loads(tree_manifest.read_bytes())
    if acquisition.runtime.inventory() != catalog:
        raise ValueError("runtime inventory changed")
    verify_runtime(expected)
    with lock_path.open("a+b") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        output.mkdir(mode=0o700)
        native = output / "native"
        native.mkdir(mode=0o700)
        write(output / "probe-allocation.json", alloc)
        episode = StationaryProbe(native, alloc, sha(output / "probe-allocation.json"), catalog)
        try:
            episode.run()
        finally:
            episode.backend.shutdown()
        for filename, payload in episode.optical_blobs.items():
            with (output / filename).open("xb") as handle:
                handle.write(payload)
        run = json.loads((native / "run.json").read_bytes())
        report = {
            "optical": episode.optical_audit,
            "reference_failure": episode.reference_failure,
            "runtime": acquisition.RUNTIME,
            "actual_imports": verify_runtime(expected),
            "simulated_step": run.get("stationary_test_end_step"),
            "command_records": run.get("stationary_test_command_records"),
            "opportunity_count": 0,
        }
        write(output / "verification.json", report)
        if (
            episode.pre is not None
            or episode.guard is not None
            or report["simulated_step"] != 120
            or report["command_records"] != 0
            or episode.reference_failure is not None
            or episode.optical_audit is None
        ):
            raise ValueError("missing original stationary handoff or independent optical reference")
        require_parity(episode.optical_audit["checks"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("probe", "delayed"))
    parser.add_argument("assignment", type=Path)
    parser.add_argument("probe_output", type=Path)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("runtime_manifest", type=Path)
    parser.add_argument("lock", type=Path)
    args = parser.parse_args()
    if args.mode == "probe":
        probe(args.assignment, args.probe_output, args.catalog, args.runtime_manifest, args.lock)
        return
    stationary = json.loads((args.probe_output / "verification.json").read_bytes())
    require_parity(stationary["optical"]["checks"])
    if stationary["reference_failure"] is not None or stationary["command_records"] != 0:
        raise ValueError("stationary optical gate is unavailable")
    with patch.object(acquisition, "OpportunityEpisode", DetachedReferenceEpisode):
        acquisition.collect(args.assignment, "N", args.catalog, args.runtime_manifest, args.lock)


if __name__ == "__main__":
    main()
