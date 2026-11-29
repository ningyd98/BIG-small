"""Paired axial-depth signal on the common interior of a registered print."""
import base64
import hashlib
import json
from pathlib import Path

import numpy as np


def read(path, digest=None):
    data = path.read_bytes()
    if digest and hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(str(path))
    return json.loads(data)


def pixels(frame, measurement, episode, asset, registration):
    if (frame["episode_id"] != episode or measurement["episode_id"] != episode
            or measurement["frame_id"] != frame["frame_id"]
            or measurement["checksum"] != frame["checksum_sha256"]
            or measurement["asset_sha256"] != asset or measurement["registration_id"] != registration
            or not measurement["usable"] or measurement["selected_id"] != 8):
        return None
    side = measurement["by_id"]["8"]
    if not side["usable"] or side["marker_id"] != 8:
        return None
    transform = np.asarray(frame["camera_to_world"]).reshape(4, 4)
    assert np.array_equal(transform[2,:3], [0,0,-1])
    shape = (frame["height"], frame["width"])
    depth = np.frombuffer(base64.b64decode(frame["depth_float32_base64"], validate=True), "<f4").reshape(shape)
    valid = np.frombuffer(base64.b64decode(frame["valid_mask_base64"], validate=True), np.uint8).reshape(shape)
    inside = (valid == 1) & np.isfinite(depth) & (depth > 0)
    y,x = np.ogrid[:shape[0], :shape[1]]
    vertices = np.asarray(side["ordered_corners_px"])
    edges = np.roll(vertices, -1, axis=0) - vertices
    orient = np.sign(np.sum(vertices[:,0]*edges[:,1]-vertices[:,1]*edges[:,0]))
    assert orient and np.all(np.linalg.norm(edges, axis=1)>0)
    for (u,v),(du,dv) in zip(vertices, edges, strict=True):
        inside &= orient*(du*(y-v)-dv*(x-u)) >= 2*np.hypot(du,dv)
    return inside, depth


def speed(a, b):
    if a is None or b is None:
        return None
    mask = a[0] & b[0]
    n = int(mask.sum())
    if n < 9:
        return None
    return n, float(np.median(a[1][mask].astype(float)-b[1][mask]))*30


def analyze(case):
    raw = case/'instance'
    receipt = read(raw/'receipt.json')
    seal = read(raw/'acquisition-seal.json', receipt["capture_sha256"])
    alloc = read(case/'allocation.json',receipt["allocation_sha256"])
    idx = read(raw/'pixel-index.json',seal["index_sha256"])["frames"]
    vs = read(raw/'online-vision-seal.json')
    assert vs["acquisition_sha256"] == receipt["capture_sha256"]
    measurements = read(raw/'online-vision.json',vs["online_vision_sha256"])["frames"]
    truth = read(raw/'offline-truth.json',seal["truth_sha256"])
    episode = receipt["physical_reset"]["episode_id"]
    assert truth["episode"] == episode and truth["allocation_sha256"] == receipt["allocation_sha256"]
    assert truth["asset_sha256"] == alloc["asset_sha256"] and truth["scene"] == alloc["case"]["scene_id"]
    bindings = (episode,alloc["asset_sha256"],alloc["geometry"]["registration_id"])
    pairs = []
    for phase in ["LIFT/feedback","LIFT/dwell-"]:
        previous = None
        for row in (r for r in idx if r["label"].startswith(phase)):
            step = row["physics_step"]
            f = read(raw/row["file"],row["file_sha256"])
            assert f["frame_id"] == row["frame_id"] and f["checksum_sha256"] == row["checksum_sha256"]
            assert f["scene_id"] == truth["scene"] and abs(f["sim_time_s"]-step/240)<1e-9
            m = measurements[row["frame_id"]]["measurement"]
            current = pixels(f,m,*bindings)
            assert pixels(f,m,"foreign",*bindings[1:]) is None
            assert pixels(f,dict(m,selected_id=7),*bindings) is None
            if current:
                assert speed(current,(np.zeros_like(current[0]),current[1])) is None
            if previous:
                old_step,old = previous
                assert step-old_step == 8
                states = truth["samples"][old_step:step+1]
                assert [s["physics_step"] for s in states] == list(range(old_step,step+1))
                assert all(s["episode_id"] == episode for s in states)
                estimate = speed(old,current)
                pairs.append(dict(phase=phase,start=old_step,end=step,
                    pixels=estimate[0] if estimate else 0, axial_m_s=estimate[1] if estimate else None,
                    center_z_mean_m_s=30*(states[-1]["object_position_m"][2]-states[0]["object_position_m"][2]),
                    center_z_peak_abs_m_s=max(abs(s["object_linear_velocity_m_s"][2]) for s in states),
                    center_speed_peak_m_s=max(float(np.linalg.norm(s["object_linear_velocity_m_s"])) for s in states)))
            previous = step,current
    return pairs


if __name__ == "__main__":
    plan = read(Path(__file__).with_name("plan.json"))
    for path,digest in plan["inputs"].items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest
    print(json.dumps({Path(c).name:analyze(Path(c)) for c in plan["cases"]},indent=2,allow_nan=False))
