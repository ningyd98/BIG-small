"""Re-estimate visible metric geometry from a sealed new frame without authorizing motion."""

import argparse
import hashlib
import json
from pathlib import Path

from cloud_edge_robot_arm.vision.observations import RGBDObservation
from cloud_edge_robot_arm.vision.planner import _target_relief_above_local_support
from cloud_edge_robot_arm.vision.top_grasp import resolve_top_grasp
from frame_identity import read_seal


def measure(seal, expected_sha):
    result = read_seal(seal, expected_sha)
    result["metric_geometry"] = {"status": "UNAVAILABLE"}
    if result["status"] != "VISIBLE_COLOR_PAIR":
        return result
    sensor_bytes = seal.read_bytes()
    if hashlib.sha256(sensor_bytes).hexdigest() != expected_sha:
        raise ValueError("sealed new-frame digest differs at metric evaluation")
    observation = RGBDObservation.model_validate(json.loads(sensor_bytes)["observation"])
    target = tuple(result["target"]["interior_pixel_xy"])
    destination = tuple(result["destination"]["interior_pixel_xy"])
    try:
        support = _target_relief_above_local_support(observation, target)
        if support is None or support[0] < 0.01:
            raise ValueError("visible raised surface is unavailable")
        relief, support_z = support
        measured = resolve_top_grasp(observation, target, support_z)
        result["metric_geometry"] = {
            "status": "VISIBLE_SURFACES_MEASURED",
            "target_visible_surface": observation.world_point(target).model_dump(),
            "destination_visible_surface": observation.world_point(destination).model_dump(),
            "support_z_m": support_z,
            "target_relief_m": relief,
            "top_patch_evidence_keys_only": sorted(measured),
        }
    except ValueError as reason:
        result["metric_geometry"]["reason"] = str(reason)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seal", type=Path)
    parser.add_argument("sha256")
    args = parser.parse_args()
    print(json.dumps(measure(args.seal, args.sha256), sort_keys=True, allow_nan=False))
