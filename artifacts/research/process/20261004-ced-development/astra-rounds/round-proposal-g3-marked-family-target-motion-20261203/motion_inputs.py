"""Registered inputs and lossless frame storage for the G3 motion experiment."""

import base64
import importlib.util
import json
import math
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
PRIOR = CACHE / "g3-marked-family-passive-collection-01"
TREE = CACHE / "g3-live-nominal-offline-01/candidate"
PAST = HERE.parent / "round-proposal-g3-marked-family-collection-entry-20261202"
STEPS, START, NOMINAL_END = 600, 60, 420
DT = 1 / 240
SEED = 24120301
MAX_BYTES = 512 * 1024**2
DISTANCE = 0.09
MARKER_GEOM = "pose_marker_outboard_v3_quiet"
FAULT = {"speed_m_s": 0.03, "direction_y": 1.0, "duration_s": 1.5}
MEDIA = {
    "rgb_png_base64": "rgb.png",
    "depth_float32_base64": "depth.f32",
    "valid_mask_base64": "mask.u8",
}

sys.path[:0] = [str(TREE / "src"), str(TREE)]
spec = importlib.util.spec_from_file_location("g3_prior_passive", PAST / "passive_collection.py")
passive = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = passive
spec.loader.exec_module(passive)
bridge = passive.bridge

import numpy as np  # noqa: E402

from cloud_edge_robot_arm.vision.observations import RGBDObservation  # noqa: E402


def check_inputs():
    expected = bridge.read(HERE / "plan.json")
    assert expected["author_model"] == "gpt-6.2-astra"
    for path, digest in expected["inputs_sha256"].items():
        assert bridge.sha(ROOT / path) == digest, path
    assert (
        Path(passive.MuJoCoPhysicsBackend.step.__code__.co_filename).resolve().is_relative_to(TREE)
    )


def write_blind(path, observation):
    values = observation.model_dump(mode="json")
    size = 0
    for field, name in MEDIA.items():
        data = base64.b64decode(values.pop(field), validate=True)
        with (path / name).open("xb") as file:
            size += file.write(data)
    meta = path / "observation.json"
    bridge.write(meta, values)
    return size + meta.stat().st_size


def read_blind(path):
    if {item.name for item in path.iterdir()} != {"observation.json", *MEDIA.values()}:
        raise ValueError("unregistered file in blind observation directory")
    values = bridge.read(path / "observation.json")
    if set(values) != set(RGBDObservation.model_fields) - MEDIA.keys():
        raise ValueError("unexpected truth, media, or schema field in blind observation")
    for field, name in MEDIA.items():
        values[field] = base64.b64encode((path / name).read_bytes()).decode("ascii")
    return RGBDObservation.model_validate(values)


def read_instances(path):
    stream = zlib.decompressobj()
    raw = stream.decompress(path.read_bytes(), 320 * 240 * 4 + 1)
    if len(raw) != 320 * 240 * 4 or not stream.eof or stream.unused_data:
        raise ValueError("instance buffer dimensions differ from the registered camera")
    return np.frombuffer(raw, dtype="<i4").reshape(240, 320)


def frame_checks(observation, step, episode, camera):
    if (
        observation.episode_id != episode
        or observation.source != camera["source"]
        or (observation.width, observation.height) != (camera["width"], camera["height"])
        or observation.calibration_version != camera["calibration_version"]
        or list(observation.intrinsics) != camera["intrinsics"]
        or list(observation.camera_to_world) != camera["camera_to_world"]
        or not math.isclose(observation.sim_time_s, step * DT, abs_tol=1e-9)
    ):
        raise ValueError("frame episode, geometry, or simulation time changed")


def fault_checks(rows, *, complete):
    if not rows:
        if complete:
            raise ValueError("registered target motion evidence is missing")
        return
    start = rows[0]
    if (
        not 1 <= len(rows) <= 2
        or start["event"] != "TARGET_MOTION_STARTED"
        or start["physics_step"] != START
        or not math.isclose(start["sim_time_s"], START * DT, abs_tol=1e-9)
        or {key: start[key] for key in FAULT} != FAULT
        or start["mechanism"] != "external horizontal force with velocity feedback; no pose writes"
    ):
        raise ValueError("target motion was not the single registered disturbance")
    if len(rows) == 2:
        end = rows[1]
        if (
            end["event"] != "TARGET_MOTION_FINISHED"
            or end["reason"] != "scheduled_end"
            or abs(end["physics_step"] - NOMINAL_END) > 1
            or not math.isclose(end["sim_time_s"], end["physics_step"] * DT, abs_tol=1e-9)
        ):
            raise ValueError("target motion ended outside the registered schedule")
    elif complete:
        raise ValueError("target motion did not finish")


def previous_step_zero():
    with (PRIOR / "session/physics.jsonl").open() as file:
        return bridge.read(PRIOR / "registration.json"), json_line(file.readline())


def json_line(raw):
    return json.loads(raw, object_pairs_hook=bridge.pairs, parse_constant=bridge.reject_constant)


def lines(path):
    with path.open() as stream:
        return [json_line(row) for row in stream]


def state_data(backend):
    data = backend._data
    return {key: getattr(data, key).tolist() for key in ("qpos", "qvel", "act", "ctrl")}
