"""Verify the native claim, compare all captured arrays, and read the actual feedback clocks."""
import base64
import hashlib
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

here = Path(__file__).resolve().parent
repo = Path.cwd()
plan = json.loads((here/"plan.json").read_bytes())
private = repo/"experiments/results/g1-complete-cv-repair-20261125"
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p,h=None):
    assert h is None or sha(p)==h,p
    return json.loads(p.read_bytes())
def session(label):
    p = private/"batches"/label/plan["case"]
    raw = p/"instance"
    receipt = read(raw/"receipt.json")
    seal = read(raw/"acquisition-seal.json",receipt["capture_sha256"])
    local_seal = read(raw/"local-clearance-seal.json")
    assert local_seal["acquisition_seal_sha256"]==receipt["capture_sha256"]
    local = read(raw/"local-clearance.json",local_seal["local_clearance_sha256"])
    a = read(p/"allocation.json", receipt["allocation_sha256"])
    assert read(p/"attempt.json")["attempt"]==1
    return p,raw,receipt,local,read(raw/"pixel-index.json",seal["index_sha256"]),read(raw/"run.json",seal["run_sha256"]),a
old=session("train-t01-lift55-qualification-01")
p,raw,receipt,local,index,run,a=session(plan["label"])
assert old[4]["episode"]!=index["episode"] and old[4]["scene"]!=index["scene"]
for key in ("seed","reset_fixture_center_m","yaw_rad","asset_sha256"):
    assert old[6]["case"][key]==a["case"][key]
assert a["geometry"]==old[6]["geometry"] and a["calibration_sha256"]==old[6]["calibration_sha256"]
same = Counter()
diffs = []
for now,prior in zip(index["frames"],old[4]["frames"],strict=True):
    assert (now["physics_step"],now["label"])==(prior["physics_step"],prior["label"])
    pair = [read(r / e["file"],e["file_sha256"]) for r,e in ((raw,now),(old[1],prior))]
    for field in ("depth_float32_base64","valid_mask_base64","rgb_png_base64"):
        x,y = (base64.b64decode(f[field]) for f in pair)
        if field=="rgb_png_base64":
            x,y=(cv2.imdecode(np.frombuffer(b,np.uint8),cv2.IMREAD_COLOR) for b in (x,y))
        if np.array_equal(x,y):
            same[field]+=1
        else:
            diffs.append([now["physics_step"],now["label"],field])
rows=local["rows"]
for r,s in zip(rows,old[3]["rows"],strict=True):
    assert (r["physics_step"],r["phase"],r["status"],r["reason"])==(s["physics_step"],s["phase"],s["status"],s["reason"])
    for f in ("joint_positions_rad","camera_joint_positions_rad","finger_positions_m","joint_velocities_rad_s"):
        assert r["robot"][f]==s["robot"][f]
arch=read(p/"lift-qualification-trace.json")
assert [r["integration"] for r in arch["before_integrations"]]==[r["integration"] for r in read(old[0]/"lift-qualification-trace.json")["before_integrations"]]
f,=local["failed_feedback"]
r=rows[-1]
assert run["safe_stop"]["success"] and run["safe_stop"]["state_after"]["estop_engaged"]
cmd=read(raw/"backend-commands.json",receipt["full_commands_sha256"])[-1]
assert cmd["type"]=="emergency_stop" and cmd["accepted"] and cmd["physics_step"]==r["physics_step"]==f["physics_step"]==1848
clock=run["action_clock_contexts"][-1]
assert clock["absolute"]==1848 and clock["frame_id"]==r["frame_id"] and clock["checksum_sha256"]==r["checksum_sha256"]
assert f["sample_start_ns"]<=r["capture_start_ns"]<=r["local_end_ns"]<=f["exception_seen_ns"]
feedback=[x["capture_through_gate_ms"] for x in rows if x["phase"]=="FEEDBACK"]
def capture_to_stop_entry_ms(directory, idx, feedback, result):
    packet, = [v for v in idx["frames"] if v["frame_id"] == feedback["frame_id"]]
    assert packet["checksum_sha256"] == feedback["checksum_sha256"] and packet["label"] == "LIFT/feedback"
    frame = read(directory/packet["file"],packet["file_sha256"])
    return (datetime.fromisoformat(result["safe_stop"]["started_at"]) -
            datetime.fromisoformat(frame["captured_at"])).total_seconds()*1000

print(json.dumps(dict(generation=a["runtime_build_sha256"],receipt_sha256=sha(raw/"receipt.json"),
    capture_to_stop_entry_utc_ms=capture_to_stop_entry_ms(raw,index,r,run),
    original_capture_to_stop_entry_utc_ms=capture_to_stop_entry_ms(old[1],old[4],old[3]["rows"][-1],old[5]),
    claim_sha256=sha(p/"attempt.json"),case_allocation_sha256=sha(p/"allocation.json"),
    local_seal_sha256=sha(raw/"local-clearance-seal.json"),timing_failure=f,
    actions_dispatched=sum(z.get("dispatched") is True for z in run["actions"]),physics_steps=receipt["actual_physics_steps"],
    native_requests=read(p/"qualification-native-camera.json")["native_camera_requests"],saved_frames=len(index["frames"]),
    matching_arrays=same,differences=diffs,matching_local_decisions=len(rows),matching_lift_integrations=len(arch["before_integrations"]),
    feedback_n=len(feedback),feedback_max_ms=max(feedback),feedback_over_100=sum(v>100 for v in feedback),
    selected=[dict(step=z["physics_step"],capture_to_local_ms=z["capture_through_gate_ms"],gate_ms=z["gate_ms"],status=z["status"],
    reason=z["reason"],unknown=z["evidence"]["depth"]["unmatched_pixels_uv"]) for z in rows[-2:]],
    stop_at_step=cmd["physics_step"],extra_steps_during_safe_stop=run["safe_stop"]["details"]["physics_steps"],
    formal_trials=0,independent_scores=0,hardware=0,remote=0),indent=2))
