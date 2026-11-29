"""Read sealed optical samples at the lift entry and the sixteen dwell endpoints."""
import hashlib
import json
import math
from pathlib import Path

def read(path, digest=None):
    raw = path.read_bytes()
    if digest is not None:
        assert hashlib.sha256(raw).hexdigest() == digest, path
    return json.loads(raw)

plan = read(Path(__file__).with_name("plan.json"))
for path, digest in plan["inputs"].items():
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest
case = Path(plan["case"])
receipt = read(case/"receipt.json")
seal = read(case/"acquisition-seal.json", receipt["capture_sha256"])
action = read(case/"run.json", seal["run_sha256"])["actions"][3]
index = {f["frame_id"]: f for f in read(case/"pixel-index.json", seal["index_sha256"])["frames"]}
audit = read(case/"online-audit.json", seal["audit_sha256"])
vision = read(case/"online-vision-seal.json")
local = read(case/"local-clearance-seal.json")
assert vision["acquisition_sha256"] == local["acquisition_seal_sha256"] == receipt["capture_sha256"]
markers = read(case/"online-vision.json", vision["online_vision_sha256"])["frames"]
samples = read(case/"local-clearance.json", local["local_clearance_sha256"])["passive_payload_samples"]
entry, = [s for s in samples if s["label"] == "GRASP/POST"]
post, = [s for s in samples if s["label"] == "LIFT/POST"]
dwell = [s for s in samples if s["label"].startswith("LIFT/dwell-")]
def validate(window):
    assert [s["physics_step"] for s in window] == list(range(3064,3185,8))
    assert len({s["frame_id"] for s in window}) == len(window)
    for s in [entry, *window, post]:
        fid = s["frame_id"]
        f = index[fid]
        pose = s["evidence"]["pose"]
        marker = markers[fid]["measurement"]
        assert s["physics_step"] == f["physics_step"] == s["robot"]["physics_step"]
        assert s["checksum_sha256"] == f["checksum_sha256"] == pose["checksum_sha256"] == marker["checksum"]
        assert pose["frame_id"] == marker["frame_id"] == fid
        assert marker["usable"] and marker["selected_id"] == 8 and pose["ids"] == [8]
        assert s["evidence"]["relation"] == "held" and s["evidence"]["evidence"]["compatible_with_bilateral_holding"]
        assert abs(s["sim_time_s"] - s["physics_step"]/240) < 1e-9
        assert s["robot"]["camera_encoder_sim_time_s"] == s["sim_time_s"] == marker["sim_time_s"]
        read(case/f["file"], f["file_sha256"])
    assert entry["physics_step"] == 1504
    assert window[-1]["frame_id"] == post["frame_id"] == action["post"]["frame_id"]
validate(dwell)
controls = {}
for name, bad in (("duplicate", [dwell[0], *dwell[:-1]]), ("missing", dwell[1:]),
                  ("checksum", [dict(dwell[0], checksum_sha256="0"*64), *dwell[1:]])):
    try:
        validate(bad)
    except AssertionError:
        controls[name] = "rejected"
    else:
        raise AssertionError(name)
def pose(s):
    return s["evidence"]["pose"]
p0 = pose(entry)
poses = [pose(s) for s in dwell]
lower = [p["center_m"][2]-p0["center_m"][2]-p["center_error_m"]-p0["center_error_m"] for p in poses]
dt = (dwell[-1]["sim_time_s"] - dwell[0]["sim_time_s"])/(len(dwell)-1)
pairs = list(zip(poses, poses[1:]))
def angle(a,b):
    trace = sum(x*y for row,col in zip(a["rotation"], b["rotation"], strict=True) for x,y in zip(row,col, strict=True))
    return math.acos(max(-1,min(1,(trace-1)/2)))
preview, = [v["preview"] for v in audit if v.get("phase")=="POST" and v.get("preview",{}).get("destination_observation_id")==post["frame_id"]]
assert preview["status"]=="DERIVED" and preview["execution_allowed"] is False
print(json.dumps(dict(step=post["physics_step"], post_frame=post["frame_id"], post_checksum=post["checksum_sha256"],
    conditions=action["post"]["conditions"], preview_status=preview["status"], preview_reason=preview["reason"],
    preview_execution_allowed=preview["execution_allowed"], marker_ids=poses[-1]["ids"], bilateral_compatible_at_all_endpoints=True,
    dwell_frames=len(dwell), duration_s=dt*(len(dwell)-1), minimum_dwell_lift_lower_bound_m=min(lower),
    max_observed_adjacent_center_displacement_m=max(math.dist(a["center_m"],b["center_m"]) for a,b in pairs),
    max_endpoint_displacement_upper_over_dt_m_s=max((math.dist(a["center_m"],b["center_m"])+a["center_error_m"]+b["center_error_m"])/dt for a,b in pairs),
    max_endpoint_angle_upper_over_dt_rad_s=max((angle(a,b)+a["rotation_error_rad"]+b["rotation_error_rad"])/dt for a,b in pairs),
    interval_wide_authority="UNAVAILABLE", negative_controls=controls, new_native_runs=0, formal=0),indent=2))
