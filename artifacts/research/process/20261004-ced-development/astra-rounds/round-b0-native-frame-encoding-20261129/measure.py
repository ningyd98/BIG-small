"""Rebuild each registered acquisition from its archived RGB and float32 channels."""
import base64
import hashlib
import io
import json
import struct
from datetime import datetime
from pathlib import Path
from statistics import median
from time import monotonic_ns

import numpy  # Match the native camera process depth-validation path.
from PIL import Image
from cloud_edge_robot_arm.vision.observations import RGBDObservation, observation_from_sensor_frame
from cloud_edge_robot_arm.simulation.models import SensorFrame

here = Path(__file__).resolve().parent
plan = json.loads((here/"plan.json").read_bytes())
raw, = [Path(f) for f in plan["evidence_sha256"] if f.endswith("verified-observer-copy-01/raw_episode_v3/raw-records.json")]
assert hashlib.file_digest(raw.open("rb"), "sha256").hexdigest() == plan["evidence_sha256"][str(raw)]
samples, wire = [], []
for row in json.loads(raw.read_bytes())["frames"]:
    body = row["observation_payload"]
    frame = SensorFrame(**{k:body[k] for k in ("frame_id","sim_time_s","scene_id","episode_id","calibration_version","width","height")},
        captured_at=datetime.fromisoformat(body["captured_at"]),intrinsics=tuple(body["intrinsics"]), camera_to_world=tuple(body["camera_to_world"]),
        rgb=Image.open(io.BytesIO(base64.b64decode(body["rgb_png_base64"]))).tobytes(),
        depth=struct.unpack(f"<{body['width']*body['height']}f",base64.b64decode(body["depth_float32_base64"])),
        valid_mask=base64.b64decode(body["valid_mask_base64"]))
    start = monotonic_ns()
    rebuilt = observation_from_sensor_frame(frame,source=body["source"])
    samples.append((monotonic_ns()-start)/1e6)
    assert rebuilt.model_dump(mode="json") == body
    start = monotonic_ns()
    reread = RGBDObservation.model_validate(body)
    wire.append((monotonic_ns()-start)/1e6)
    assert reread.model_dump(mode="json") == body
print(json.dumps(dict(exact_frames=len(samples),median_native_ms=median(samples),median_repeat_ms=median(wire)),indent=2))
