"""Replay registered frame and owner rows without contacting any provider."""
import hashlib
import json
import sqlite3
import tempfile
from pathlib import Path

from scripts import run_rgbd_pilot as pilot
from cloud_edge_robot_arm.research.freeze_evidence import _registered_observation
from cloud_edge_robot_arm.vision.tracking import OpenCVTargetTracker

case = Path("cache/research/raw/20261129-b0-static-bound-cloud-return-01/B")
boundary = case / "runtime-boundary.json"
digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
assert digest(boundary) == "40a65094a05d12ebb7e94ca14dac40b31ed687a8d3bcc055cbf043397f91dae2"
b = json.loads(boundary.read_bytes())
frame = _registered_observation(case / "frames/001")
(dbpath,) = (case / "worker-runtime").glob("*/events.sqlite")
with sqlite3.connect(dbpath.resolve().as_uri() + "?mode=ro&immutable=1", uri=True) as db:
    def records(table):
        return [json.loads(row[0]) for row in db.execute("select payload_json from " + table)]
    (boot,) = records("visual_bootstraps")
    (original,) = records("visual_original_plans")
    owners = records("visual_owner_publications")
    (route,) = records("visual_verification_routes")
assert route == b["routes"][0]["source_record"]
ri = route["input"]
assert original == ri["original"] and ri["publication"] in owners
assert all(row["grounding"] is None for row in owners) and ri["grounding_receipt"] is None
g = b["gates"][0]
assert boot["adopted_original_hash"] == b["original_hash"]
ev = boot["draft"]["observation_evidence"]
assert frame.checksum_sha256 == ev["checksum_sha256"] == g["observation_hash"]
assert boot["observation"] == ri["online"]["observation"]
assert g["context_hash"] == route["native_context_hash"]
assert ri["online"]["context_hash"] == route["source_context_hash"] != route["native_context_hash"]
assert g["step_id"] == ri["step_id"] and original["contract"]["steps"][0]["skill"] == "MOVE_ABOVE"
tracker = OpenCVTargetTracker._inspect_frozen_geometry(frame, ev, {})
target, _ = tracker._geometry(frame, tracker.target_color, target=True)
dest, _ = tracker._geometry(frame, tracker.destination_color, target=False, occlusion_geometry=target)
assert target and dest and original["role_bundle_hash"] == g["role_bundle_hash"]
assert g["status"] == "UNKNOWN" and g["geometry_bound_m"] is None and g["motion_bound_m_s"] is None
assert not b["commands"] and g["expected_duration_s"] == 5 and g["allowed_error_m"] == 0.01
with tempfile.TemporaryDirectory() as tmp:
    result = pilot.run_ced_pilot(Path("configs/research/ced_selection.yaml"), Path(tmp) / "selection", "selection", execute=False)
    status = result["native_pre_sources"]
    assert status["application_index_pinned"] is False and status["application_index_present"] is False
    assert status["reference_sources_missing"] and result["terminal_status_counts"] == {"NOT_EXECUTED": 480}
print(json.dumps({"db_sha256": digest(dbpath), "boundary_sha256": digest(boundary), "gate": g,
    "owner_rows_without_grounding": len(owners), "frame_sha256": frame.checksum_sha256,
    "axis_depth_error_m": ev["depth_error_bound_m"], "target_xyz_m": target["center"],
    "region_xyz_m": dest["center"], "selection": status}, indent=2))
