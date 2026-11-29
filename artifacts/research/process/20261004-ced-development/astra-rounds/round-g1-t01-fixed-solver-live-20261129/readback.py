"""Cold-read the two native training captures and locate their first differences."""
import base64
import hashlib
import json
from collections import Counter, defaultdict, deque
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

here = Path(__file__).resolve().parent
root = Path("experiments/results/g1-complete-cv-repair-20261125")
plan = json.loads((here / "plan.json").read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path, expected=None):
    if expected is not None:
        assert sha(path) == expected, path
    return json.loads(path.read_bytes())


def capture(label):
    case = root / "batches" / label / plan["case"]
    raw = case / "instance"
    receipt = read(raw / "receipt.json")
    assert read(case / "attempt.json", receipt["claim_sha256"])["attempt"] == 1
    allocation = read(case / "allocation.json", receipt["allocation_sha256"])
    seal = read(raw / "acquisition-seal.json", receipt["capture_sha256"])
    local = read(raw / "local-clearance-seal.json")
    assert local["acquisition_seal_sha256"] == receipt["capture_sha256"]
    rows = read(raw / "local-clearance.json", local["local_clearance_sha256"])["rows"]
    index = read(raw / "pixel-index.json", seal["index_sha256"])
    run = read(raw / "run.json", seal["run_sha256"])
    return case, raw, receipt, allocation, rows, index, run


for name, digest in plan["inputs"].items():
    assert sha(Path(name)) == digest, name
old = capture("train-t01-feedback-clock-01")
case, raw, receipt, allocation, rows, index, run = capture(plan["label"])
for field in ("seed", "reset_fixture_center_m", "yaw_rad", "asset_sha256"):
    assert old[3]["case"][field] == allocation["case"][field]
for field in ("geometry", "calibration_sha256"):
    assert old[3][field] == allocation[field]
assert old[5]["episode"] != index["episode"] and old[5]["scene"] != index["scene"]
assert read(raw / "solver-reset.json") == {"noslip_iterations": 5}
first = {}
matching = Counter()
prior_frames = defaultdict(deque)
for prior in old[5]["frames"]:
    prior_frames[prior["physics_step"], prior["label"]].append(prior)
unaligned = []
aligned = 0
for frame in index["frames"]:
    key = {k: frame[k] for k in ("physics_step", "label")}
    current = read(raw / frame["file"], frame["file_sha256"])
    candidates = prior_frames[frame["physics_step"], frame["label"]]
    if not candidates:
        unaligned.append(key)
        continue
    prior = candidates.popleft()
    aligned += 1
    pair = [current, read(old[1] / prior["file"], prior["file_sha256"])]
    for field in ("rgb_png_base64", "depth_float32_base64", "valid_mask_base64"):
        x, y = (base64.b64decode(pkt[field], validate=True) for pkt in pair)
        if field == "rgb_png_base64":
            x, y = (cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR) for b in (x, y))
            assert x is not None and y is not None
        if np.array_equal(x, y):
            matching[field] += 1
        else:
            first.setdefault(field, key)
first_gate_change = None
prior_rows = defaultdict(deque)
for row in old[4]:
    prior_rows[row["physics_step"], row["skill"], row["phase"]].append(row)
compared = 0
for row in rows:
    candidates = prior_rows[row["physics_step"], row["skill"], row["phase"]]
    prior = None
    if candidates:
        prior = candidates.popleft()
        compared += 1
        if (row["status"], row["reason"]) == (prior["status"], prior["reason"]):
            continue
    if first_gate_change is None:
        first_gate_change = {k: row[k] for k in ("physics_step", "skill", "phase", "status", "reason")}
        first_gate_change["baseline"] = [prior["status"], prior["reason"]] if prior else None
trace = read(case / "lift-qualification-trace.json")
lift, = trace["frames"]
assert not trace["before_integrations"] and lift["phase"] == "PRE" and lift["status"] == "CLEAR"
clock = run["action_clock_contexts"][-1]
frame, = [item for item in index["frames"] if item["frame_id"] == lift["frame_id"]]
current = read(raw / frame["file"], frame["file_sha256"])
assert all(lift[k] == frame[k] == clock[k] for k in ("frame_id", "checksum_sha256"))
assert run["stop"] == receipt["stop"] and run["stop"]["physics_step"] == clock["absolute"] == 1632
assert run["actions"][3]["dispatched"] is False and old[6]["actions"][3]["dispatched"] is True
cmd = read(raw / "backend-commands.json", receipt["full_commands_sha256"])[-2:]
assert [c["type"] for c in cmd] == ["hold_current_joints", "emergency_stop"]
assert all(c["accepted"] and c["physics_step"] == 1632 for c in cmd)
assert run["safe_stop"]["success"] and run["safe_stop"]["details"]["physics_steps"] == 0
runtime = root / "builds" / allocation["runtime_build_sha256"] / "runtime-source"
assert sha(runtime / "runtime-build.json") == allocation["runtime_build_sha256"]
bound = [case / "qualification-native-camera.json", case / "lift-qualification-trace.json",
         raw / "receipt.json", raw / "solver-reset.json", raw / "local-clearance-seal.json",
         old[1] / "receipt.json", runtime / "scripts/graduation/g1_lift55_qualification.py"]
print(json.dumps(dict(sources={str(p): sha(p) for p in bound}, generation=allocation["runtime_build_sha256"],
    claim=receipt["claim_sha256"], allocation=receipt["allocation_sha256"], batch=receipt["batch_sha256"],
    native_requests=read(case / "qualification-native-camera.json")["native_camera_requests"],
    frames=len(index["frames"]), steps=receipt["actual_physics_steps"], matching_arrays=matching,
    first_changed_array=first, aligned_frames=aligned, first_unaligned_frame=next(iter(unaligned), None), compared_gate_rows=compared, first_changed_completed_gate=first_gate_change,
    actions=[[a["skill"], a["status"], a.get("dispatched")] for a in run["actions"]],
    baseline_lift_dispatched=old[6]["actions"][3]["dispatched"], refusal=run["stop"],
    pre_gate=lift["status"], clock=clock, safe_stop_seq=[c["command_seq"] for c in cmd],
    capture_to_stop_entry_ms=(datetime.fromisoformat(run["safe_stop"]["started_at"]) -
        datetime.fromisoformat(current["captured_at"])).total_seconds()*1000,
    safe_stop_extra_steps=0, formal=0, independent_scoring=0, hardware=0, remote=0), indent=2))
