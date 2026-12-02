"""Measure the software part of a recorded CAPTURE END on two frozen frames."""

import cProfile
import hashlib
import importlib
import io
import json
import math
import os
import pstats
import statistics
import struct
import sys
import time
import tracemalloc
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from types import MappingProxyType, SimpleNamespace

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
SOFTWARE = "2026-12-02T00:00:00+00:00"
SOURCE_PREFIX = "cloud_edge_robot_arm."


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def load_scene(directory, modules):
    backend, observations, source_recorder, models = modules
    prefix = directory / "frames/acquisition-5"
    metadata = read(prefix / "source-frame.json")
    online = metadata["observation"]
    raw = read(directory / "raw-artifacts.json")["file_hashes"]
    assert all(sha(file) == raw[str(file.relative_to(directory))] for file in prefix.iterdir())
    with Image.open(io.BytesIO((prefix / "rgb.png").read_bytes())) as image:
        assert image.mode == "RGB" and image.size == (320, 240)
        pixels = image.tobytes()
    scale = online["width"] * online["height"]
    depth = struct.unpack(f"<{scale}f", (prefix / "depth.f32").read_bytes())
    assert (prefix / "instances.i32").read_bytes() == b"" and not metadata["instances_available"]
    frame = models.SensorFrame(
        frame_id=online["frame_id"],
        sim_time_s=online["sim_time_s"],
        width=online["width"],
        height=online["height"],
        rgb=pixels,
        depth=depth,
        object_detections=[],
        latency_ms=0.0,
        ground_truth_used_for_control=False,
        intrinsics=tuple(online["intrinsics"]),
        camera_to_world=tuple(online["camera_to_world"]),
        captured_at=datetime.fromisoformat(online["captured_at"]),
        scene_id=online["scene_id"],
        episode_id=online["episode_id"],
        calibration_version=online["calibration_version"],
        valid_mask=(prefix / "mask.u8").read_bytes(),
    )
    backend_rows = read(directory / "allocation-ledger.json")["backend_operation_ledger"]
    begin, end = backend_rows[-2:]
    assert begin["operation_id"] == end["operation_id"] == 261
    assert begin["kind"] == end["kind"] == "CAPTURE"
    assert [begin["phase"], end["phase"]] == ["BEGIN", "END"]
    assert begin["physics_step"] == end["physics_step"] == 128
    assert end["episode_id"] == frame.episode_id
    parameters = {
        "camera_state": metadata["camera_state"],
        "physics_state": {"physics_step": 128, "sim_time_s": frame.sim_time_s},
    }
    result = {
        "sensor_frame": frame,
        "instance_ids": (),
        "instance_labels": metadata["instance_labels"],
        "pass_state_hashes": tuple(metadata["pass_state_hashes"]),
    }
    assert observation_payload(observations, frame) == online
    return frame, online, parameters, result


def observation_payload(module, frame):
    return module.observation_from_sensor_frame(frame, source="mujoco_camera").model_dump(
        mode="json"
    )


def hardware_free_recorder(recorder, backend, frame, parameters):
    owner = object.__new__(recorder.VisualRawRecorderV3)
    owner.backend = SimpleNamespace(total_physics_steps=128, get_sim_time=lambda: frame.sim_time_s)
    owner._clock_pair = lambda: (0, 1, datetime.fromisoformat(SOFTWARE).astimezone(UTC), 2)
    owner._record_seq = 0
    owner._allocated_frames = []
    owner._operations = {}
    owner._frame_aux = {}
    owner._frames = []
    owner._intervals = []
    owner._purpose_stack = ["software-wait"]
    owner._action_stack = []
    owner._explicit_capture = owner._derived_capture = False
    owner._on_boundary(
        backend.BackendOperationBoundary(
            261,
            "CAPTURE",
            "BEGIN",
            frame.episode_id,
            128,
            frame.sim_time_s,
            parameters,
            None,
            None,
            None,
        )
    )
    return owner


def frames_and_aux(owner):
    assert len(owner._frames) == len(owner._frame_aux) == len(owner._intervals) == 1
    return {
        "frames": owner._frames,
        "aux": owner._frame_aux,
        "intervals": [
            interval
            | {
                phase: list(interval[phase][:2])
                + [interval[phase][2].isoformat(), interval[phase][3]]
                for phase in ("start", "end")
            }
            for interval in owner._intervals
        ],
        "parent": owner._operations[261]["parent"],
    }


class TrackedFloat(float):
    def __deepcopy__(self, memo):
        return TrackedFloat(float(self) + 2.0)


class ThrowsOnCopy:
    def __deepcopy__(self, memo):
        raise RuntimeError("known deepcopy control")


@dataclass
class Nested:
    ints: list


def detach_controls(detach):
    nondefault_nan = struct.unpack("<d", bytes.fromhex("420000000000f87f"))[0]
    exact = (0.0, -0.0, nondefault_nan, math.inf, -math.inf, 1.125)
    assert all(struct.pack("<d", val) == struct.pack("<d", detach(val)) for val in exact)
    src = {
        "floats": [TrackedFloat(1.5), np.float32(2.25), np.float64(4.25), 5, True],
        "array": np.array([1.125, -0.0]),
        "dataclass": Nested([1, 2]),
        "nested": [(1.0, {"a": [2.0]})],
    }
    copied = detach(src)
    assert isinstance(copied, MappingProxyType) and list(copied) == list(src)
    assert type(copied["floats"][0]) is TrackedFloat and copied["floats"][0] == 3.5
    assert type(copied["floats"][1]) is np.float32 and type(copied["floats"][2]) is np.float64
    assert type(copied["floats"][3]) is int and type(copied["floats"][4]) is bool
    src["dataclass"].ints[0] = 5
    src["nested"][0][1]["a"].append(3.5)
    src["array"][0] = 2.0
    assert copied["dataclass"]["ints"] == (1, 2) and copied["nested"][0][1]["a"] == (2.0,)
    assert copied["array"][0] == 1.125
    try:
        copied["nested"][0][1]["a"] = ()
    except TypeError:
        pass
    else:
        raise AssertionError("detached mapping was writable")
    try:
        detach({"bad": ThrowsOnCopy()})
    except RuntimeError as error:
        assert str(error) == "known deepcopy control"
    else:
        raise AssertionError("custom deepcopy failure was swallowed")


def qualify(modules, frame, online, parameters, result, boundary, ready):
    backend, observations, *_ = modules
    detached = backend._operation_detach
    detach_controls(detached)
    owner = ready()
    owner._on_boundary(boundary())
    assert owner._frames[0]["observation_payload"] == online
    assert owner._frame_aux["acquisition-1"]["instance_ids"] == ()
    assert owner._frames[0]["pass_state_hashes"] == result["pass_state_hashes"]
    media_controls = {}
    for name, changes in {
        "missing_depth": {"depth": ()},
        "missing_rgb": {"rgb": None},
        "wrong_dimensions": {"width": 319},
        "invalid_mask_length": {"valid_mask": frame.valid_mask[:-1]},
        "empty_calibration": {"calibration_version": ""},
    }.items():
        invalid = replace(frame, **changes)
        direct = None
        try:
            observation_payload(observations, invalid)
        except ValueError as error:
            direct = type(error).__name__
        control_recorder = ready()
        control_recorder._on_boundary(boundary(result | {"sensor_frame": invalid}))
        row = control_recorder._intervals[0]
        assert row["disposition"] == ("ABORTED" if direct else "COMPLETE")
        media_controls[name] = [direct, row["disposition"]]
    try:
        observations.RGBDObservation.model_validate(online | {"checksum_sha256": "0" * 64})
    except ValueError:
        media_controls["wrong_checksum"] = ["ValueError", "direct_validation"]
    else:
        raise AssertionError("modified checksum was accepted")
    return {
        "depth_floats": len(frame.depth),
        "media_controls": media_controls,
        "observation_sha256": hashlib.sha256(canonical(online)).hexdigest(),
        "recorder_output_sha256": hashlib.sha256(canonical(frames_and_aux(owner))).hexdigest(),
        "fixture_parameter_sha256": hashlib.sha256(canonical(parameters)).hexdigest(),
    }


def elapsed(factory, samples):
    times = []
    for i in range(3 + samples):
        operation = factory()
        w0, c0 = time.perf_counter_ns(), time.thread_time_ns()
        operation()
        c1, w1 = time.thread_time_ns(), time.perf_counter_ns()
        if i >= 3:
            times.append([w1 - w0, c1 - c0])
    wall, cpu = zip(*times, strict=True)
    p90 = sorted(wall)[math.ceil(len(wall) * 0.9) - 1]
    return {
        "median_wall_ns": statistics.median(wall),
        "median_cpu_ns": statistics.median(cpu),
        "p90_wall_ns": p90,
        "samples_wall_cpu_ns": times,
    }


def main(export, original, mode):
    assert sys.flags.isolated and sys.dont_write_bytecode and len(os.sched_getaffinity(0)) == 1
    plan = read(HERE / "plan.json")
    assert all(sha(ROOT / name) == digest for name, digest in plan["input_sha256"].items())
    export = Path(export)
    sys.path.insert(0, str(export / "src"))
    modules = [
        importlib.import_module(SOURCE_PREFIX + name)
        for name in (
            "simulation.mujoco.backend",
            "vision.observations",
            "vision.raw_recorder_v3",
            "simulation.models",
        )
    ]
    names = {
        Path(module.__file__).relative_to(export).as_posix(): sha(Path(module.__file__))
        for module in modules
    }
    backend, observations, recorder, _ = modules
    directory = CACHE / original / "case/raw_episode_v3"
    frame, online, parameters, result = load_scene(directory, modules)

    def boundary(output=result):
        return backend.BackendOperationBoundary(
            261,
            "CAPTURE",
            "END",
            frame.episode_id,
            128,
            frame.sim_time_s,
            parameters,
            output,
            None,
            None,
        )

    def ready():
        return hardware_free_recorder(recorder, backend, frame, parameters)

    def full():
        owner = ready()
        return lambda: owner._on_boundary(boundary())

    checks = qualify(modules, frame, online, parameters, result, boundary, ready)
    prepared_boundary = boundary()
    frame_dict = asdict(frame)
    controls = {
        "empty": lambda: lambda: None,
        "full": full,
        "boundary": lambda: boundary,
        "callback": lambda: (lambda owner=ready(): owner._on_boundary(prepared_boundary)),
        "observation": lambda: (lambda: observation_payload(observations, frame)),
        "asdict": lambda: (lambda: asdict(frame)),
        "detach_frame_mapping": lambda: (lambda: backend._operation_detach(frame_dict)),
        "detach_parameters": lambda: (lambda: backend._operation_detach(parameters)),
    }
    if mode == "measure":
        result = {name: elapsed(factory, 21) for name, factory in controls.items()}
    else:
        assert mode == "profile"
        operation = full()
        instrumented = cProfile.Profile()
        instrumented.runcall(operation)
        stats = pstats.Stats(instrumented).stats

        def target(function):
            return function in {
                "_operation_detach",
                "asdict",
                "_asdict_inner",
                "deepcopy",
                "_record_frame",
                "observation_from_sensor_frame",
                "_on_boundary",
                "__post_init__",
                "save",
            }

        calls = [
            {
                "module": Path(file).name,
                "function": name,
                "primitive_calls": cc,
                "calls": nc,
                "self_s": tt,
                "cumulative_s": ct,
            }
            for (file, _, name), (cc, nc, tt, ct, _) in stats.items()
            if target(name)
        ]
        operation = full()
        tracemalloc.start()
        operation()
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        result = {
            "calls": sorted(calls, key=lambda entry: (entry["function"], entry["module"])),
            "python_tracked_peak_bytes": peak,
        }
    assert all(sha(ROOT / name) == digest for name, digest in plan["input_sha256"].items())
    print(
        json.dumps(
            {
                "export": export.name,
                "source": original,
                "source_sha256": names,
                "python": sys.version.split()[0],
                "cpu": min(os.sched_getaffinity(0)),
                "checks": checks,
                "timing": result,
                "environment": {
                    "no_native_call": True,
                    "network_or_cloud_calls": 0,
                    "software_clock": SOFTWARE,
                },
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main(*sys.argv[1:])
