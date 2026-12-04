"""Verify both coordinate contracts against the exact frozen original observation."""

import json
import sys
from pathlib import Path

from cloud_edge_robot_arm.cloud.planning.models import InitialPlanningRequest
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from cloud_edge_robot_arm.vision.planner import RGBDPlannerAdapter

episode = Path(sys.argv[1])
sources = episode.parent.parent / "raw_episode_v3" / "raw-records.json"
data = json.loads(episode.read_bytes())
reply, = [r for r in data["verification_records"] if r["layer"] == "MODEL_RETURN"]
records = json.loads(sources.read_bytes())
original, = [
    frame["observation_payload"] for frame in records["frames"]
    if frame.get("observation_payload")
    and frame["observation_payload"]["observation_id"] == reply["request_observation_id"]
]
source = RGBDObservation.model_validate(original)
request = InitialPlanningRequest(request_id="offline-archive", user_instruction="Move the red block to the green region.", observation=source)
request._workbench_registered_skills = True
response = {"message": {"content": reply["raw_text"]}}
planner = RGBDPlannerAdapter()
snapshot = reply["evidence"]["model_snapshot"]
outputs = {}
for coordinate in ("normalized_1000", "pixel"):
    result = planner._ground_response(
        request, response, 0, source, [], tuple(snapshot["image_size"]), coordinate,
        snapshot["grasp_profile"],
    )
    outputs[coordinate] = (result.parsed_json, result.observation_evidence)
assert not outputs["normalized_1000"][0].get("_sentinel")
assert outputs["normalized_1000"][1]["original_pixel_target"] == [179, 120]
assert outputs["normalized_1000"][1]["original_pixel_destination"] == [132, 73]
assert outputs["pixel"][0]["_reason"] == "selected pixel is outside transmitted image"
print(json.dumps({
    "original_frame_sha256": source.checksum_sha256,
    "normalized_target": [179, 120],
    "normalized_destination": [132, 73],
    "pixel_control_rejection": outputs["pixel"][0]["_reason"],
}, sort_keys=True))
