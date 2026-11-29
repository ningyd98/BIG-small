"""Calibrated center-ray audit of the tracker pixels on original native poses."""
import hashlib
import json
from pathlib import Path

import cv2
import mujoco
import numpy as np

from cloud_edge_robot_arm.research.freeze_evidence import _registered_observation
from cloud_edge_robot_arm.vision.tracking import OpenCVTargetTracker

here = Path(__file__).resolve().parent
plan = json.loads((here / "plan.json").read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


for name, digest in plan["inputs_sha256"].items():
    assert sha(Path(name)) == digest, name
receipt_path = next(Path(f) for f in plan["inputs_sha256"] if f.endswith("capture/receipt.json"))
cap = receipt_path.parent
receipt = json.loads(receipt_path.read_bytes())
for path, digest in receipt["files_sha256"].items():
    assert sha(cap / path) == digest, path
seeds = json.loads((cap.parent / "rgb-seeds.json").read_bytes())
ground = dict(original_pixel_target=seeds["target"]["pixel"],
              original_pixel_destination=seeds["destination"]["pixel"],
              top_grasp_support_height_m=0., depth_error_bound_m=0.0001)
optical = []
for item in receipt["frames"]:
    folder = cap / item["folder"]
    obs = _registered_observation(folder)
    assert (obs.frame_id, obs.sim_time_s, obs.checksum_sha256) == (
        item["frame_id"], item["sim_time_s"], item["checksum_sha256"])
    assert obs.calibration_version == "cd829a8ce0d7de5d"
    t = OpenCVTargetTracker._inspect_frozen_geometry(obs, ground, {})
    mask = t.initial["mask"] | t.destination["mask"]
    mask = cv2.dilate(mask.astype("uint8"), np.ones((3, 3), np.uint8)).astype(bool)
    optical.append((item, obs, mask))
assert len(optical) == len({obs.frame_id for _, obs, _ in optical}) == 11

states = {row["step"]: row for row in map(json.loads, (cap / "physical.jsonl").read_bytes().splitlines())}
model = mujoco.MjModel.from_xml_path(str(cap.parent / "compiled.xml"))
assert mujoco.__version__ == receipt["mujoco"]
data = mujoco.MjData(model)
assert model.nq == 16 and model.jnt_qposadr[model.joint("object_free").id] == 9


def ray(origin, direction):
    length = np.linalg.norm(direction)
    hit = np.array([-1], dtype=np.int32)
    distance = mujoco.mj_ray(model, data, origin, direction / length, None, True, -1, hit)
    return int(hit[0]), distance, distance / length


rows = []
for item, obs, mask in optical:
    step = item["step"]
    folder = cap / item["folder"]
    pose = states[step]
    assert pose["sim_time_s"] == obs.sim_time_s
    rotation = np.array(pose["object_rotation_row_major"])
    q = np.empty(4)
    mujoco.mju_mat2Quat(q, rotation)
    data.qpos[:] = [*pose["robot_qpos"], *pose["object_center_m"], *q]
    data.time = pose["sim_time_s"]
    original_qpos = data.qpos.copy()
    mujoco.mj_fwdPosition(model, data)
    assert np.array_equal(data.qpos, original_qpos) and data.time == pose["sim_time_s"]
    assert np.allclose(data.geom("object_geom").xpos,pose["object_center_m"],rtol=0,atol=1e-13)
    assert np.allclose(data.geom("object_geom").xmat.ravel(),rotation,rtol=0,atol=1e-13)
    tr = np.array(obs.camera_to_world).reshape(4,4)
    origin, axes = tr[:3,3].copy(), tr[:3,:3]
    assert np.array_equal(data.camera("rgbd").xpos,origin)
    assert np.array_equal(data.camera("rgbd").xmat.reshape(3,3) @ np.diag([1,-1,-1]),axes)
    ids = np.fromfile(folder / "instance_geom_ids.i32","<i4").reshape(mask.shape)
    depth = np.asarray(obs.depth_values()).reshape(mask.shape)
    valid = np.frombuffer(obs.valid_mask_bytes(),dtype="u1").reshape(mask.shape)
    fx,fy,cx,cy = obs.intrinsics
    assert np.all(valid[mask]) and np.isfinite(depth[mask]).all()
    row = dict(step=step, frame=obs.frame_id, pixels=int(mask.sum()), mismatches=0,
               depth_failures=0, geom_failures=0, max_error_m=0., first_failure=None,
               reversed_y_failures=0, range_failures=0)
    for y,x in zip(*np.nonzero(mask),strict=True):
        uv = np.array([(x-cx)/fx,(y-cy)/fy,1.])
        geom, distance, axial = ray(origin,axes @ uv)
        other, _, wrong_axial = ray(origin,axes @ (uv * [1,-1,1]))
        observed = depth[y,x]
        error = abs(observed-axial)
        depth_bad = bool(geom < 0 or error > 0.0001)
        geom_bad = bool(geom != ids[y,x])
        row["depth_failures"] += depth_bad
        row["geom_failures"] += geom_bad
        row["range_failures"] += int(abs(distance-observed)>0.0001)
        row["reversed_y_failures"] += int(other!=ids[y,x] or abs(wrong_axial-observed)>0.0001)
        row["max_error_m"] = max(row["max_error_m"],float(error))
        if depth_bad or geom_bad:
            row["mismatches"] += 1
            if row["first_failure"] is None:
                row["first_failure"] = dict(x=int(x),y=int(y),observed_m=observed,
                    expected_m=axial,observed_geom=int(ids[y,x]),expected_geom=geom)
    rows.append(row)
print(json.dumps(rows,indent=2,allow_nan=False))
