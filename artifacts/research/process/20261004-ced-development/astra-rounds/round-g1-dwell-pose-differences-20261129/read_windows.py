"""Compare sampled marker motion to a separately sealed physical trace."""
import hashlib
import json
import math
from pathlib import Path

def read(path, digest=None):
    data = path.read_bytes()
    if digest and hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(str(path))
    return json.loads(data)

plan = read(Path(__file__).with_name("plan.json"))
for name, digest in plan["inputs"].items():
    assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == digest
case = Path(plan["case"])
raw = case / "instance"
receipt = read(raw / "receipt.json")
alloc = read(case / "allocation.json", receipt["allocation_sha256"])
seal = read(raw / "acquisition-seal.json", receipt["capture_sha256"])
episode = receipt["physical_reset"]["episode_id"]
vision = read(raw / "online-vision-seal.json")
assert vision["acquisition_sha256"] == receipt["capture_sha256"]
measured = read(raw / "online-vision.json", vision["online_vision_sha256"])["frames"]
index = read(raw / "pixel-index.json", seal["index_sha256"])["frames"]
truth = read(raw / "offline-truth.json", seal["truth_sha256"])
assert truth["episode"] == episode and truth["asset_sha256"] == alloc["asset_sha256"]
assert truth["allocation_sha256"] == receipt["allocation_sha256"]
run = read(raw / "run.json", seal["run_sha256"])
lift, = [a for a in run["actions"] if a["skill"] == "LIFT"]
assert lift["dwell_start_step"] == 3064 and lift["end_step"] == 3184

def identity(row, frame, marker):
    return (frame["episode_id"] == marker["episode_id"] == episode
            and row["frame_id"] == frame["frame_id"] == marker["frame_id"]
            and row["checksum_sha256"] == frame["checksum_sha256"] == marker["checksum"]
            and marker["registration_id"] == alloc["geometry"]["registration_id"]
            and marker["asset_sha256"] == alloc["asset_sha256"]
            and abs(marker["sim_time_s"] - row["physics_step"]/240) < 1e-9
            and marker["usable"] and marker["selected_id"] == 8)

def spaced(steps):
    return len(steps) == 16 and all(b-a == 8 for a,b in zip(steps, steps[1:]))

def angular_distance(a,b):
    assert len(a) == len(b) == 9 and all(math.isfinite(x) for x in (*a,*b))
    trace = sum(x*y for x,y in zip(a,b,strict=True))
    return math.acos(max(-1., min(1., (trace-1)/2)))

def window(first, phase):
    rows = [r for r in index if r["label"].startswith(phase)
            and first <= r["physics_step"] <= first+120]
    steps = [r["physics_step"] for r in rows]
    assert spaced(steps) and steps[0] == first
    poses = []
    for r in rows:
        f = read(raw / r["file"], r["file_sha256"])
        m = measured[r["frame_id"]]["measurement"]
        assert identity(r,f,m)
        assert not identity(r,dict(f,episode_id="wrong"),m)
        assert not identity(r,f,dict(m,checksum="wrong"))
        poses.append(m)
    assert not spaced(steps[:1]+steps[:-1])
    intervals = []
    for i,(a,b) in enumerate(zip(poses,poses[1:])):
        dt = (steps[i+1]-steps[i])/240
        v = math.dist(a["object_center_world_m"],b["object_center_world_m"])/dt
        w = angular_distance(a["rotation_object_to_world"],b["rotation_object_to_world"])/dt
        corners = [p["by_id"]["8"]["ordered_corners_px"] for p in (a,b)]
        pixel = max(math.dist(x,y) for x,y in zip(*corners,strict=True))
        states = truth["samples"][steps[i]:steps[i+1]+1]
        assert [s["physics_step"] for s in states] == list(range(steps[i],steps[i+1]+1))
        assert all(s["episode_id"] == episode for s in states)
        true_v = max(math.hypot(*s["object_linear_velocity_m_s"]) for s in states)
        true_w = max(math.hypot(*s["object_angular_velocity_rad_s"]) for s in states)
        intervals.append(dict(start=steps[i],optical_v=v,optical_w=w,corner_motion_px=pixel,
                              physical_peak_v=true_v,physical_peak_w=true_w))
    return dict(first=first,last=first+120,registered_id=8,intervals=intervals,
                optical_within=sum(r["optical_v"]<=0.02 and r["optical_w"]<=0.5 for r in intervals),
                physical_within=sum(r["physical_peak_v"]<=0.02 and r["physical_peak_w"]<=0.5 for r in intervals))

print(json.dumps(dict(dwell=window(3064,"LIFT/dwell-"),ascent=window(2128,"LIFT/feedback"),
                      controls=["foreign episode rejected","wrong checksum rejected","duplicate step rejected"],
                      new_exposures=0,new_steps=0,formal=0),indent=2))
