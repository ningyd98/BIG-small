"""Check the production RGB-D transfer through independent archived imports."""

import argparse
import builtins
import importlib
import importlib.util
import json
import os
import runpy
import struct
import sys
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
RUN = CACHE / "rgbd-vector-mask-production-01"
OBS = "src/cloud_edge_robot_arm/vision/observations.py"
OLDER = HERE.parent / "round-proposal-b0-recording-critical-path-20261202/bench_depth.py"


def deny_network(event, _args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.bind"}:
        raise RuntimeError("RGB-D production differential is offline")


def historical_tools():
    spec = importlib.util.spec_from_file_location("rgbd_frozen_benchmark", OLDER)
    old = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old)
    return old


def bind(source, manifest, old):
    sources = old.read(manifest)
    assert {
        p.relative_to(source).as_posix() for p in source.rglob("*") if p.is_file()
    } == sources.keys()
    assert all(old.sha(source / key) == value for key, value in sources.items())
    sys.path[:0] = [str(source / "src"), str(source)]
    module = importlib.import_module("cloud_edge_robot_arm.vision.observations")
    assert Path(module.__file__).resolve() == source / OBS
    assert old.sha(Path(module.__file__)) == sources[OBS]
    return module


def extended_controls(old, module, archive):
    sample = old.config(archive)
    compare = old.result
    model = module.RGBDObservation
    valid = struct.pack("<f", 1.0)
    malformed = {
        "noncanonical_endian_payload": compare(model, sample, struct.pack(">f", 1.0)),
        "oversized_and_bad_media": compare(
            model, sample, valid, {"width": 1281, "rgb_png_base64": "="}
        ),
        "bad_png_and_negative_depth": compare(
            model, sample, struct.pack("<f", -1.0), {"rgb_png_base64": "AQ=="}
        ),
        "invalid_depth_precedes_bad_mask": compare(
            model, sample, struct.pack("<f", -1.0), {"valid_mask_base64": "="}
        ),
        "invalid_mask_precedes_geometry": compare(
            model, sample, valid, {"valid_mask_base64": "AA==", "intrinsics": [0, 1, 0, 0]}
        ),
        "invalid_geometry_precedes_checksum": compare(
            model, sample, valid, {"intrinsics": [0, 1, 0, 0], "checksum_sha256": "bad"}
        ),
    }
    assert malformed["noncanonical_endian_payload"][0]
    assert all(not row[0] for key, row in malformed.items() if key != "noncanonical_endian_payload")
    return malformed


def benchmark(args, old):
    assert len(os.sched_getaffinity(0)) == 1
    module = bind(args.source.resolve(), args.manifest.resolve(), old)
    archives = [CACHE / path / "case/raw_episode_v3" for path in old.FRAME_DIRS]
    cold = old.time.perf_counter_ns()
    import numpy

    import_duration = old.time.perf_counter_ns() - cold
    helpers = runpy.run_path(str(old.PREVIOUS / "measure_capture_end.py"))
    modules = [
        importlib.import_module(f"cloud_edge_robot_arm.{name}")
        for name in (
            "simulation.mujoco.backend",
            "vision.observations",
            "vision.raw_recorder_v3",
            "simulation.models",
        )
    ]
    assert all(
        Path(mod.__file__).resolve().is_relative_to(args.source.resolve()) for mod in modules
    )
    result = {
        "source_sha256": old.sha(Path(module.__file__)),
        "module": str(module.__file__),
        "cpu": sorted(os.sched_getaffinity(0)),
        "numpy": numpy.__version__,
        "numpy_import_ns": import_duration,
        "cpp_renderer_created": False,
        "frames": {
            name: old.measure(helpers, modules, archive, timing=args.stage == "bench")
            for name, archive in zip(old.FRAME_DIRS, archives, strict=True)
        },
    }
    if args.stage == "gates":
        result["numeric_controls"] = old.numeric_controls(module, archives[0])
        result["error_ordering"] = extended_controls(old, module, archives[0])
    return result


def frame_values():
    return dict(
        frame_id="production-depth-mask-fallback",
        captured_at=datetime(2026, 12, 2, tzinfo=UTC),
        sim_time_s=0,
        width=3,
        height=1,
        rgb=b"\x99\x40\x10" * 3,
        depth=(-0.0, struct.unpack("<f", b"\x01\x00\x00\x00")[0], 1.0),
        intrinsics=(2.0, 2.0, 1.0, 0.0),
        camera_to_world=(
            1.0,
            0.0,
            0.0,
            0.0,
            0.0,
            1.0,
            0.0,
            0.0,
            0.0,
            0.0,
            1.0,
            0.0,
            0.0,
            0.0,
            0.0,
            1.0,
        ),
        valid_mask=None,
        object_detections=[],
        latency_ms=0.0,
    )


def clean_optional_environment(old, *, no_numpy, expected_sha):
    if no_numpy:
        assert importlib.util.find_spec("numpy") is None
    module = importlib.import_module("cloud_edge_robot_arm.vision.observations")
    assert old.sha(Path(module.__file__)) == expected_sha
    values = frame_values()
    frame = module.SensorFrame(**values)
    observation = module.observation_from_sensor_frame(frame, source="mujoco_camera")
    assert observation.valid_mask_bytes() == b"\x00\x01\x01"
    if no_numpy:
        from pydantic import ValidationError

        invalid = module.SensorFrame(**(values | {"depth": (-1.0, 0.0, 1.0)}))
        try:
            module.observation_from_sensor_frame(invalid, source="mujoco_camera")
        except ValidationError as error:
            detail = error.errors()[0]["ctx"]["error"]
            assert str(detail) == "depth must be finite nonnegative metres (zero = invalid)"
            assert detail.__context__ is None and detail.__cause__ is None
        else:
            raise AssertionError("uninstalled NumPy path accepted negative depth")
        return {
            "numpy_installed": False,
            "invalid_depth_error_has_clean_context": True,
            "original_mask_bytes_hex": observation.valid_mask_bytes().hex(),
            "module": str(module.__file__),
            "source_sha256": expected_sha,
            "observation_sha256": observation.checksum_sha256,
        }

    importing = builtins.__import__
    expected = ModuleNotFoundError(
        "missing NumPy driver dependency", name="numpy_driver_dependency"
    )

    def missing_dependency(name, *args, **kwargs):
        if name == "numpy":
            raise expected
        return importing(name, *args, **kwargs)

    with patch.object(builtins, "__import__", missing_dependency):
        try:
            module.observation_from_sensor_frame(frame, source="mujoco_camera")
        except ModuleNotFoundError as error:
            assert error is expected
        else:
            raise AssertionError("missing NumPy child silently entered the fallback")
    return {
        "missing_numpy_child_propagates": True,
        "source_sha256": expected_sha,
        "observation_sha256": observation.checksum_sha256,
        "module": str(module.__file__),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("gates", "bench", "base-only", "broken-numpy"))
    parser.add_argument("--source", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--sha256")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    assert sys.flags.isolated and sys.dont_write_bytecode
    sys.addaudithook(deny_network)
    old = historical_tools()
    if args.stage in ("gates", "bench"):
        result = benchmark(args, old)
    else:
        if args.source:
            bind(args.source.resolve(), args.manifest, old)
        result = clean_optional_environment(
            old, no_numpy=args.stage == "base-only", expected_sha=args.sha256
        )
    with args.out.open("x") as stream:
        json.dump(result, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
