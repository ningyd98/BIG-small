"""Measure component costs on the same frozen camera samples, without a renderer."""
from base64 import b64decode
from collections import defaultdict
from datetime import datetime
import hashlib
from io import BytesIO
import json
from pathlib import Path
from statistics import median
import struct
from time import perf_counter_ns

import numpy as np
from PIL import Image
from cloud_edge_robot_arm.simulation.models import SensorFrame
from cloud_edge_robot_arm.simulation.mujoco.backend import _detach_successful_capture
from cloud_edge_robot_arm.simulation.mujoco.camera import _depth_tuple
from cloud_edge_robot_arm.vision.observations import observation_from_sensor_frame

here = Path(__file__).parent
inputs = json.loads((here / "plan.json").read_bytes())["sha256"]
for filename, expected in inputs.items():
    with Path(filename).open("rb") as handle:
        assert hashlib.file_digest(handle, "sha256").hexdigest() == expected
records, = (Path(name) for name in inputs if name.endswith("/raw-records.json"))
rows = json.loads(records.read_bytes())["frames"]
cost = defaultdict(list)

def measure(label, operation, *args):
    start = perf_counter_ns()
    result = operation(*args)
    cost[label].append(perf_counter_ns() - start)
    return result

def png(frame):
    buf = BytesIO()
    Image.frombytes("RGB", (frame.width, frame.height), frame.rgb).save(buf, format="PNG", compress_level=6)
    return buf.getvalue()

seen = set()
for row in rows:
    obs = row["observation_payload"]
    assert obs["frame_id"] == obs["observation_id"] and obs["frame_id"] not in seen
    seen.add(obs["frame_id"])
    rgb_png = b64decode(obs["rgb_png_base64"], validate=True)
    depth_bytes = b64decode(obs["depth_float32_base64"], validate=True)
    pixels = np.frombuffer(depth_bytes, dtype="<f4").reshape(obs["height"], obs["width"]).copy()
    depth = measure("tuple_from_depth", _depth_tuple, pixels)
    snapshot = measure("bytes_from_original_depth", pixels.tobytes)
    expected_format = f"<{len(depth)}f"
    packed = measure("bytes_from_original_tuple", lambda: struct.pack(expected_format, *depth))
    pixels.fill(-1)
    assert packed == depth_bytes == snapshot
    frame = SensorFrame(**{key:obs[key] for key in ("frame_id","sim_time_s","scene_id","episode_id",
                        "calibration_version","width","height")}, captured_at=datetime.fromisoformat(obs["captured_at"]),
                        intrinsics=tuple(obs["intrinsics"]),camera_to_world=tuple(obs["camera_to_world"]),
                        rgb=Image.open(BytesIO(rgb_png)).tobytes(), depth=depth, valid_mask=b64decode(obs["valid_mask_base64"]))
    instance_file, = (name for name in row["file_hashes"] if name.endswith("/instances.i32"))
    instance_bytes = (records.parent / instance_file).read_bytes()
    assert hashlib.sha256(instance_bytes).hexdigest() == row["file_hashes"][instance_file]
    ids = struct.unpack(f"<{len(instance_bytes)//4}i", instance_bytes)
    assert measure("png_from_original_rgb", png, frame) == rgb_png
    result = dict(sensor_frame=frame, instance_ids=ids, instance_labels={}, pass_state_hashes=tuple(row["pass_state_hashes"]))
    detached = measure("detach_capture_pixels_and_metadata", _detach_successful_capture, result)
    assert detached["sensor_frame"]["depth"] is depth and detached["instance_ids"] is ids
    reconstructed = SensorFrame(**detached["sensor_frame"])
    rebuilt = measure("original_frame_encode", lambda: observation_from_sensor_frame(reconstructed, source=obs["source"]))
    assert rebuilt.model_dump(mode="json") == obs
print(json.dumps(dict(frames=len(rows), stage={name:dict(total_ms=sum(ns)/1e6,median_ms=median(ns)/1e6,
                      ns=ns) for name,ns in cost.items()}), indent=2))
