"""Compare the exact RGB-D validator and capture-end callback in isolated source trees."""

import argparse
import base64
import difflib
import hashlib
import importlib
import importlib.util
import io
import json
import os
import random
import runpy
import shutil
import struct
import sys
import time
from pathlib import Path

from PIL import Image
from pydantic import ValidationError

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
PRIVATE = CACHE / "b0-recording-critical-path-01"
BASE = CACHE / "b0-capture-float-native-01/candidate"
RELATIVE = "src/cloud_edge_robot_arm/vision/observations.py"
PREVIOUS = HERE.parent / "round-proposal-b0-raw-capture-transform-cost-20261202"
FRAME_DIRS = (
    "b0-bootstrap-exact-row-native-01",
    "b0-native-wait-eight-step-profile-01",
    "b0-capture-float-native-01/native",
)
BLOCK = '''        depths = tuple(v[0] for v in struct.iter_unpack("<f", depth))
        if any(not math.isfinite(value) or value < 0 for value in depths):
            raise ValueError("depth must be finite nonnegative metres (zero = invalid)")
        expected_mask = bytes(int(value > 0) for value in depths)
'''
VECTORIZED = '''        try:
            import numpy as np
        except ModuleNotFoundError as exc:
            if exc.name != "numpy":
                raise
            depths = tuple(v[0] for v in struct.iter_unpack("<f", depth))
            if any(not math.isfinite(value) or value < 0 for value in depths):
                raise ValueError("depth must be finite nonnegative metres (zero = invalid)")
            expected_mask = bytes(int(value > 0) for value in depths)
        else:
            word = np.frombuffer(depth, dtype="<u4")
            magnitude = word & 0x7FFFFFFF
            if np.any((magnitude >= 0x7F800000) | ((word >> 31 != 0) & (magnitude != 0))):
                raise ValueError("depth must be finite nonnegative metres (zero = invalid)")
            expected_mask = np.asarray(magnitude != 0, dtype=np.uint8).tobytes()
'''


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def put(path, record):
    with path.open("x") as stream:
        json.dump(record, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


def prepare(path):
    pins = read(HERE / "plan.json")["input_sha256"]
    assert all(sha(ROOT / name) == digest for name, digest in pins.items())
    assert path == PRIVATE
    path.mkdir(mode=0o700)
    original = (BASE / RELATIVE).read_text()
    assert original.count(BLOCK) == 1
    changed = original.replace(BLOCK, VECTORIZED)
    assert "np.frombuffer" not in original
    manifest = {}
    for arm in ("A", "B"):
        target = path / arm
        shutil.copytree(BASE, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        assert sha(target / RELATIVE) == sha(BASE / RELATIVE)
        if arm == "B":
            (target / RELATIVE).write_text(changed)
        manifest[arm] = {
            item.relative_to(target).as_posix(): sha(item)
            for item in target.rglob("*") if item.is_file()
        }
    assert set(manifest["A"]) == set(manifest["B"])
    assert [
        name for name in manifest["A"] if manifest["A"][name] != manifest["B"][name]
    ] == [RELATIVE]
    put(path / "trees.json", manifest)
    with (path / "candidate.patch").open("x") as stream:
        stream.writelines(difflib.unified_diff(
            original.splitlines(keepends=True), changed.splitlines(keepends=True),
            fromfile=f"a/{RELATIVE}", tofile=f"b/{RELATIVE}",
        ))


def config(directory, *, width=1, height=1):
    raw = read(directory / "frames/acquisition-5/source-frame.json")["observation"]
    rgb = io.BytesIO()
    Image.new("RGB", (width, height), (32, 128, 255)).save(rgb, format="PNG")
    return raw | {
        "width": width, "height": height, "valid_mask_base64": None, "checksum_sha256": "",
        "rgb_png_base64": base64.b64encode(rgb.getvalue()).decode(),
    }


def encode(blob):
    return base64.b64encode(blob).decode("ascii")


def result(model, template, data, extra=None):
    payload = template | {"depth_float32_base64": encode(data)} | (extra or {})
    try:
        parsed = model.model_validate(payload)
    except ValidationError as error:
        first = error.errors(include_input=False, include_context=False)[0]
        return False, [first["loc"], first["type"], first["msg"]]
    return True, [parsed.checksum_sha256, parsed.valid_mask_base64]


def numeric_controls(module, archive):
    random_source = random.Random(984569)
    edges = [
        0x00000000, 0x80000000, 0x00000001, 0x007FFFFF, 0x80000001, 0x00800000,
        0x3F800000, 0x7F7FFFFF, 0xFF7FFFFF, 0x7F800000, 0xFF800000,
        0x7F800001, 0x7FC00000, 0xFF800001, 0xFFC00000,
    ]
    words = [*edges, *(random_source.getrandbits(32) for _ in range(65536))]
    accepted = 0
    digest = hashlib.sha256()
    model = module.RGBDObservation
    sample = config(archive)
    for word in words:
        expected = word < 0x7F800000 or word == 0x80000000
        report = result(model, sample, struct.pack("<I", word))
        assert report[0] == expected, hex(word)
        if expected:
            accepted += 1
            assert report[1][1] == encode(bytes([int(0 < word < 0x7F800000)]))
        digest.update(json.dumps(report, sort_keys=True).encode())
    mixed = config(archive, width=4)
    valid_words = edges[:4]
    original = struct.pack("<4I", *valid_words)
    assert result(model, mixed, original)[0]
    inserted = [
        result(model, mixed, struct.pack("<4I", *(valid_words[:i] + [word] + valid_words[i+1:])))
        for word in (0x80000001, 0x7FC00000, 0xFF800000) for i in range(4)
    ]
    assert all(not row[0] for row in inserted)
    max_size = 1280 * 720
    maximum = result(
        model, config(archive, width=1280, height=720), b"\x00\x00\x80\x3f" * max_size
    )
    assert maximum[0] and maximum[1][1] == encode(b"\x01" * max_size)
    malformed = {
        "depth_unaligned": result(model, sample, b"\x00" * 5),
        "depth_encoding": result(model, sample, b"\x00" * 4, {"depth_float32_base64": "="}),
        "depth_negative_and_bad_mask": result(
            model, sample, struct.pack("<I", 0xBF800000), {"valid_mask_base64": "="}
        ),
        "zero_wrong_mask": result(model, sample, b"\x00" * 4, {"valid_mask_base64": "AQ=="}),
        "wrong_dimensions_and_bad_depth": result(model, sample, b"x", {"width": 2}),
    }
    assert all(not report[0] for report in malformed.values())
    return {
        "ieee_cases": len(words), "ieee_passed": accepted,
        "ieee_receipt_sha256": digest.hexdigest(),
        "mixed_bad_positions": inserted, "malformed": malformed,
        "maximum_rgbd_observation_sha256": maximum[1][0],
    }


def measure(helpers, module_list, archive, *, timing):
    backend, model, recorder, _ = module_list
    frame, online, params, output = helpers["load_scene"](archive, module_list)

    def boundary(captured=output):
        return backend.BackendOperationBoundary(
            261, "CAPTURE", "END", frame.episode_id, 128, frame.sim_time_s,
            params, captured, None, None,
        )

    def ready():
        return helpers["hardware_free_recorder"](recorder, backend, frame, params)

    gates = helpers["qualify"](module_list, frame, online, params, output, boundary, ready)
    if not timing:
        return gates

    def full_factory():
        owner = ready()
        return lambda: owner._on_boundary(boundary())

    def validation_factory():
        return lambda: model.RGBDObservation.model_validate(online)

    return gates | {
        "capture_end": helpers["elapsed"](full_factory, 21),
        "strict_validator": helpers["elapsed"](validation_factory, 21),
    }


def deny_network(event, _args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.bind"}:
        raise RuntimeError("isolated comparison is offline")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("prepare", "gates", "bench", "no-numpy"), required=True)
    parser.add_argument("--source-root", type=Path)
    parser.add_argument("--frames-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    assert sys.flags.isolated and sys.dont_write_bytecode
    sys.addaudithook(deny_network)
    if args.mode == "prepare":
        prepare(args.output.resolve())
        return
    source = args.source_root.resolve()
    assert source in {PRIVATE / "A", PRIVATE / "B"}
    assert args.frames_root.resolve() == CACHE
    manifest = read(PRIVATE / "trees.json")[source.name]
    assert all(sha(source / name) == digest for name, digest in manifest.items())
    assert len(os.sched_getaffinity(0)) == 1
    assert not any(Path.cwd().iterdir())
    sys.path.insert(0, str(source / "src"))
    model = importlib.import_module("cloud_edge_robot_arm.vision.observations")
    assert Path(model.__file__) == source / RELATIVE
    archive_root = args.frames_root.resolve()
    archives = [archive_root / path / "case/raw_episode_v3" for path in FRAME_DIRS]
    if args.mode == "no-numpy":
        assert importlib.util.find_spec("numpy") is None
        result_data = numeric_controls(model, archives[0])
    else:
        cold = time.perf_counter_ns()
        import numpy
        numpy_import_ns = time.perf_counter_ns() - cold
        helpers = runpy.run_path(str(PREVIOUS / "measure_capture_end.py"))
        modules = [importlib.import_module(f"cloud_edge_robot_arm.{name}") for name in (
            "simulation.mujoco.backend", "vision.observations", "vision.raw_recorder_v3",
            "simulation.models",
        )]
        result_data = {
            "gates": {
                name: measure(helpers, modules, archive, timing=args.mode == "bench")
                for name, archive in zip(FRAME_DIRS, archives, strict=True)
            },
            "cpu": sorted(os.sched_getaffinity(0)),
            "numpy": numpy.__version__,
            "numpy_cold_import_ns": numpy_import_ns,
        }
        if args.mode == "gates":
            result_data["numeric_controls"] = numeric_controls(model, archives[0])
    put(args.output, result_data | {"source_sha256": manifest[RELATIVE], "arm": source.name})


if __name__ == "__main__":
    main()
