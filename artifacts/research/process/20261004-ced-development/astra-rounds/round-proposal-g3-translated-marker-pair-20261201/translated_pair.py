"""Acquire a preregistered pair with the unchanged controller in the translated view."""

from __future__ import annotations

import argparse
import copy
import fcntl
import json
import math
import time
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import capture_opportunity as acquisition
import numpy as np
from noise_witness import (
    NOISE_STD_M,
    PLANE_TOLERANCE_M,
    plane_scalar,
    plane_vector,
    recompose_scalar,
    recompose_vector,
    verify_recomposition,
)
from reference_probe import DetachedReferenceEpisode, raw_digest, rng_digest, verify_runtime
from sealed_bytes import pinned, sha, write

REFERENCE = "cfe51c8aac7e968b138dc2ae28d0fcb802fd7a670f64865c8051e8ae8d590423"
VIEW = "t01-translated"
CAMERA_POSITION = [0.4, 0.08, 1.35]
RECIPE = "G3_TRANSLATED_NOISE_LINKED_PLANE_V1"


def allocate(output, historical, catalog_path):
    original = pinned(historical, REFERENCE)
    case = original["case"]
    geom = original["geometry"]
    observed_camera = geom["camera"]["camera_to_world"][3:12:4]
    catalog = json.loads(catalog_path.read_bytes())
    if (
        case["id"] != VIEW
        or case["view"] != "translated"
        or case["reset_fixture_center_m"] != [0.431, 0.006, 0.035]
        or case["yaw_rad"] != 0.11
        or case["visual_seed"] != 24112501
        or geom["object_id"] != "object"
        or observed_camera != CAMERA_POSITION
        or acquisition.sha(acquisition.ROOT / geom["asset_path"]) != original["asset_sha256"]
        or acquisition.runtime.inventory() != catalog
    ):
        raise ValueError("unchanged same-placement translated view required")
    shared = {
        "schema": RECIPE,
        "baseline": acquisition.RUNTIME,
        "component_catalog_sha256": acquisition.runtime.digest(catalog),
        "reference_sha256": REFERENCE,
        "geometry": geom,
        "asset_sha256": original["asset_sha256"],
        "intent_descriptor": {"stages": ["MOVE_ABOVE"], "model_calls": 0},
        "ordinary_ttl_s": acquisition.TTL_S,
        "expiry_margin_s": acquisition.POST_EXPIRY_MARGIN_S,
        "plane_tolerance_m": PLANE_TOLERANCE_M,
        "noise_std_m": NOISE_STD_M,
        "formal_claims": 0,
    }
    output.mkdir(mode=0o700)
    slots = {}
    for slot in acquisition.SLOT_ORDER:
        source = {
            key: case[key] for key in ("view", "reset_fixture_center_m", "yaw_rad", "visual_seed")
        }
        source.update(
            id=slot,
            visual_id="proposal-g3-translated/" + uuid4().hex,
            visual_stages_in_order=["MOVE_ABOVE"],
        )
        filename = output / f"{slot}.allocation.json"
        write(filename, {**shared, "case": source, "delay": slot == "N"})
        slots[slot] = {"allocation_sha256": sha(filename), "opportunity": source["visual_id"]}
    write(
        output / "assignment.json",
        {
            "runtime": acquisition.RUNTIME,
            "created_at": datetime.now(UTC).isoformat(),
            "same_scene_placement": VIEW,
            "order": acquisition.SLOT_ORDER,
            "recipe": RECIPE,
            "slots": slots,
        },
    )


class NoiseWitnessEpisode(DetachedReferenceEpisode):
    def __init__(self, directory, allocation, allocation_sha, catalog):
        super().__init__(directory, allocation, allocation_sha, catalog)
        self.noiseless_rng = None
        self.pre_source_rng_state = None
        self.noise_audit = None
        self.noiseless_blobs = {}

    def capture(self, label):
        if label == "registration-handoff":
            self.noiseless_rng = copy.deepcopy(self.backend._rng)
            self.pre_source_rng_state = self.noiseless_rng.bit_generator.state
        return super().capture(label)

    def capture_independent_reference(self, observation):
        started = time.monotonic_ns()
        super().capture_independent_reference(observation)
        reference = self.reference
        backend = self.backend
        physical = backend.current_physics_observation()
        camera = backend._camera
        data = backend._data
        cached = backend.get_sensor_frame()
        rng_before = rng_digest(backend._rng)
        detached_before = rng_digest(self.noiseless_rng)
        commands = len(backend.command_records)
        frame, instances, labels, passes = camera.capture_with_instances(
            data,
            rng=self.noiseless_rng,
            noise_std_m=0.0,
            scene_id=observation.scene_id,
            episode_id=observation.episode_id,
        )
        self.noiseless_blobs = {
            "clean-depth.f32": np.asarray(frame.depth, dtype="<f4").tobytes(),
            "clean-valid.u8": frame.valid_mask,
        }
        if not (
            physical == backend.current_physics_observation()
            and len(backend.command_records) == commands
            and backend.get_sensor_frame() is cached
            and rng_digest(backend._rng) == rng_before
            and rng_digest(self.noiseless_rng) == detached_before
            and len(passes) == 3
            and list(passes) == reference["states"]
            and frame.episode_id == observation.episode_id
            and frame.sim_time_s == observation.sim_time_s
            and frame.calibration_version == observation.calibration_version
            and frame.intrinsics == observation.intrinsics
            and frame.camera_to_world == observation.camera_to_world
            and frame.rgb == self.pixel_blobs["rgb.u8"]
            and labels == reference["labels"]
            and np.asarray(instances, dtype="<i4").tobytes() == self.pixel_blobs["instances.i32"]
            and backend._sensor_noise_std_m == NOISE_STD_M
        ):
            raise ValueError(
                "noiseless optical capture did not preserve the original observer state"
            )
        self.noise_audit = {
            "episode_id": frame.episode_id,
            "frame_id": observation.frame_id,
            "frame_checksum_sha256": observation.checksum_sha256,
            "calibration_version": frame.calibration_version,
            "scene_id": frame.scene_id,
            "physics_step": physical.physics_step,
            "camera_noise_std_m": backend._sensor_noise_std_m,
            "render_pass_state_sha256": list(passes),
            "native_optional_observer_command_delta": len(backend.command_records) - commands,
            "retained_rng_before": self.pre_source_rng_state,
            "retained_rng_after_sha256": rng_before,
            "native_noisy_depth_sha256": raw_digest(self.pixel_blobs["depth.f32"]),
            "native_noisy_mask_sha256": raw_digest(self.pixel_blobs["valid.u8"]),
            "noiseless_blobs_sha256": {
                name: raw_digest(blob) for name, blob in self.noiseless_blobs.items()
            },
            "wall_s": (time.monotonic_ns() - started) / 1e9,
        }

    def run(self):
        try:
            super().run()
        finally:
            if self.noise_audit is not None:
                write(self.raw / "noise-witness.json", self.noise_audit)
                for name, data in self.noiseless_blobs.items():
                    with (self.raw / name).open("xb") as stream:
                        stream.write(data)


class StationaryTranslated(NoiseWitnessEpisode):
    def execute(self, index):
        rows = self.backend.command_records
        if (
            index != 0
            or self.backend.total_physics_steps != 120
            or [row["type"] for row in rows] != ["camera_position"]
            or list(rows[0]["position_m"]) != CAMERA_POSITION
        ):
            raise ValueError("stationary translated probe changed the actuation schedule")
        self.report["stationary_probe"] = {
            "physics_step": 120,
            "robot_commands": 0,
            "camera_setup_commands": len(rows),
        }


def verify_witness(episode):
    proof = episode.noise_audit
    noise = episode.noiseless_blobs
    for implementation, plane in (
        (recompose_vector, plane_vector),
        (recompose_scalar, plane_scalar),
    ):
        verify_recomposition(
            implementation,
            noise["clean-depth.f32"],
            noise["clean-valid.u8"],
            proof["retained_rng_before"],
            episode.pixel_blobs["depth.f32"],
            episode.pixel_blobs["valid.u8"],
            proof["retained_rng_after_sha256"],
        )
        point, residual = plane(
            episode.reference, episode.reference["physics"], noise["clean-depth.f32"]
        )
        pixel_indices = [
            y * episode.reference["width"] + x
            for x in range(point[0] - 1, point[0] + 2)
            for y in range(point[1] - 1, point[1] + 2)
        ]
        ids = np.frombuffer(episode.pixel_blobs["instances.i32"], dtype="<i4")
        if (
            any(
                episode.reference["labels"].get(int(ids[index])) != "object_geom"
                or noise["clean-valid.u8"][index] != 1
                for index in pixel_indices
            )
            or not math.isfinite(max(residual))
            or max(residual) > PLANE_TOLERANCE_M
        ):
            raise ValueError("stationary view does not expose an eligible finite top patch")
    return {
        "max_residual_m": max(residual),
        "top_center_pixel": point,
        "noise_recomposition_methods": 2,
    }


def stationary(directory, output, catalog_path, tree_manifest, lock_path):
    assigned = json.loads((directory / "assignment.json").read_bytes())
    if set(assigned["slots"]) != {"P", "N"} or any(
        (directory / slot).exists() for slot in ("P", "N")
    ):
        raise ValueError("the preregistered trial slots must be entirely unused")
    record = pinned(directory / "P.allocation.json", assigned["slots"]["P"]["allocation_sha256"])
    record["case"].update(
        id="stationary-translated", visual_id="stationary-translated/" + uuid4().hex
    )
    catalog = json.loads(catalog_path.read_bytes())
    expected = json.loads(tree_manifest.read_bytes())
    assert acquisition.runtime.inventory() == catalog
    imports = verify_runtime(expected)
    with lock_path.open("a+b") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        output.mkdir(mode=0o700)
        native = output / "native"
        native.mkdir(mode=0o700)
        write(output / "probe-allocation.json", record)
        episode = StationaryTranslated(
            native, record, sha(output / "probe-allocation.json"), catalog
        )
        started = time.monotonic()
        try:
            episode.run()
        finally:
            episode.backend.shutdown()
        run = json.loads((native / "run.json").read_bytes())
        if (
            episode.pre is not None
            or episode.guard is not None
            or episode.reference_failure is not None
            or episode.noise_audit is None
            or run.get("stationary_probe", {}).get("robot_commands") != 0
            or episode.noise_audit["wall_s"] >= acquisition.TTL_S
        ):
            raise ValueError("stationary translated optical gate could not be established")
        for key, value in episode.pixel_blobs.items():
            with (output / key).open("xb") as stream:
                stream.write(value)
        write(
            output / "verification.json",
            {
                **run["stationary_probe"],
                **verify_witness(episode),
                "opportunity_count": 0,
                "raw_noise_witness_sha256": sha(native / "noise-witness.json"),
                "camera": record["geometry"]["camera"],
                "actual_preflight_imports": imports,
                "actual_final_imports": verify_runtime(expected),
                "wall_s": time.monotonic() - started,
            },
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    allocation = sub.add_parser("allocate")
    allocation.add_argument("directory", type=Path)
    allocation.add_argument("historical", type=Path)
    allocation.add_argument("catalog", type=Path)
    for name in ("stationary", "collect"):
        run = sub.add_parser(name)
        run.add_argument("directory", type=Path)
        run.add_argument("preflight", type=Path)
        run.add_argument("catalog", type=Path)
        run.add_argument("runtime_manifest", type=Path)
        run.add_argument("lock", type=Path)
        if name == "collect":
            run.add_argument("slot", choices=("P", "N"))
    args = parser.parse_args()
    if args.mode == "allocate":
        allocate(args.directory, args.historical, args.catalog)
    elif args.mode == "stationary":
        stationary(args.directory, args.preflight, args.catalog, args.runtime_manifest, args.lock)
    else:
        preflight = json.loads((args.preflight / "verification.json").read_bytes())
        if preflight["noise_recomposition_methods"] != 2 or preflight["robot_commands"] != 0:
            raise ValueError("stationary preflight receipt missing")
        with patch.object(acquisition, "OpportunityEpisode", NoiseWitnessEpisode):
            acquisition.collect(
                args.directory, args.slot, args.catalog, args.runtime_manifest, args.lock
            )
        output = args.directory / args.slot
        native = output / "native"
        witness = native / "noise-witness.json"
        write(
            output / "noise-seal.json",
            {
                "capture_sha256": sha(output / "capture-seal.json"),
                "noise_witness_sha256": sha(witness) if witness.is_file() else None,
            },
        )


if __name__ == "__main__":
    main()
