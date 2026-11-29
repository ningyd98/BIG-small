"""Read the new native entry observation and validate it against two separate training archives."""
import hashlib
import json
import math
from pathlib import Path

here = Path(__file__).resolve().parent
root = Path("experiments/results/g1-complete-cv-repair-20261125")
plan = json.loads((here / "plan.json").read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path, expected=None):
    if expected:
        assert sha(path) == expected, path
    return json.loads(path.read_bytes())


for name, digest in plan["inputs"].items():
    assert sha(Path(name)) == digest
ref_path = root / "builds" / plan["parent"] / "runtime-source/scripts/graduation/g1_lift55_entry.json"
ref = read(ref_path)
cases = root / "batches"
records = {}


def archive(label):
    case = cases / label / plan["case"]
    raw = case / "instance"
    receipt = read(raw / "receipt.json")
    read(case / "attempt.json", receipt["claim_sha256"])
    allocation = read(case / "allocation.json", receipt["allocation_sha256"])
    seal = read(raw / "acquisition-seal.json", receipt["capture_sha256"])
    run = read(raw / "run.json", seal["run_sha256"])
    trace = read(case / "lift-qualification-trace.json")
    records[label] = {"receipt": sha(raw / "receipt.json"), "trace": sha(case / "lift-qualification-trace.json"),
                      "build": allocation["runtime_build_sha256"], "allocation": receipt["allocation_sha256"]}
    return case, raw, receipt, run, trace, allocation


case, raw, receipt, run, trace, allocation = archive(plan["label"])
previous = archive("train-t01-fixed-solver-01")
baseline = archive("train-t01-feedback-clock-01")
assert read(raw / "solver-reset.json") == read(previous[1] / "solver-reset.json") == {"noslip_iterations": 5}
assert allocation["case"].keys() == previous[5]["case"].keys()
assert {key for key, value in allocation["case"].items() if value != previous[5]["case"][key]} == {
    "plan_id", "release", "run_id", "scene_id", "task_id", "visual_id"}
assert allocation["geometry"] == previous[5]["geometry"] and allocation["calibration_sha256"] == previous[5]["calibration_sha256"]
entry, = trace["frames"]
prior, = previous[4]["frames"]
assert entry["frame_id"] != prior["frame_id"] and entry["state"] == prior["state"]
assert run["stop"] == previous[3]["stop"] == receipt["stop"]
assert run["actions"][3]["dispatched"] is False and not trace["before_integrations"]
assert run["safe_stop"]["success"] and run["safe_stop"]["details"]["physics_steps"] == 0
assert entry["phase"] == "PRE" and entry["status"] == "CLEAR"
clock = run["action_clock_contexts"][-1]
assert clock["frame_id"] == entry["frame_id"] and clock["checksum_sha256"] == entry["checksum_sha256"]
fresh = entry["entry_packet"]
audit = read(here.parent / "round-g1-t01-fixed-solver-entry-audit-20261129/result.public.json")
expected = audit["fixed_solver"]["values"]
assert fresh["step"] == expected["step"] and fresh["target"] == expected["target"]
assert fresh["command_seq"] == expected["command_seq"] and fresh["gripper_open"] is expected["last_accepted_gripper_open"]
old_raw = baseline[1]
old_seal = read(old_raw / "local-clearance-seal.json")
assert old_seal["acquisition_seal_sha256"] == baseline[2]["capture_sha256"]
old_row, = [r for r in read(old_raw / "local-clearance.json", old_seal["local_clearance_sha256"])["rows"]
            if r["phase"] == "PRE" and r["skill"] == "LIFT"]
old_robot = old_row["robot"]
diff = {}
for group, old_values in (("robot", old_robot), ("drive", old_robot["handoff"])):
    for key, values in fresh[group].items():
        reference = ref[group][key]
        old_error = max(abs(a-b) for a,b in zip(reference, old_values[key], strict=True))
        assert old_error <= 1e-10
        diff[key] = max(abs(a-b) for a,b in zip(reference, values, strict=True))
        assert math.isfinite(diff[key])
assert len(fresh["robot"]) == 8 and len(fresh["drive"]) == 4
print(json.dumps(dict(archives=records, baseline_local_seal=sha(old_raw / "local-clearance-seal.json"),
    observed_packet=fresh, field_max_abs_difference_in_native_units=diff,
    outside_historical_tolerance=[k for k,v in diff.items() if v>1e-10],
    capture_frame=entry["frame_id"], checksum=entry["checksum_sha256"],
    steps=receipt["actual_physics_steps"], saved_frames=receipt["captured_frames"],
    camera_requests=read(case / "qualification-native-camera.json")["native_camera_requests"],
    stop=run["stop"], lift_dispatched=False, formal=0, independent_scoring=0, hardware=0, remote=0),indent=2))
