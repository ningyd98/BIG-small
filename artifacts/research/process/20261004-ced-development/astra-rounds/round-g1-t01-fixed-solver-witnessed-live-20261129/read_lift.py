"""Read the actual fixed-solver LIFT execution against its separately recorded entry."""
import hashlib
import json
from pathlib import Path

here = Path(__file__).resolve().parent
root = Path("experiments/results/g1-complete-cv-repair-20261125")
plan = json.loads((here / "plan.json").read_bytes())
case = root / "batches" / plan["label"] / plan["case"]
raw = case / "instance"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path, digest=None):
    if digest is not None:
        assert sha(path) == digest, path
    return json.loads(path.read_bytes())


for file, digest in plan["inputs"].items():
    assert sha(Path(file)) == digest
receipt = read(raw / "receipt.json")
claim = read(case / "attempt.json", receipt["claim_sha256"])
allocation = read(case / "allocation.json", receipt["allocation_sha256"])
assert claim["attempt"] == 1 and read(raw / "solver-reset.json") == {"noslip_iterations": 5}
seal = read(raw / "acquisition-seal.json", receipt["capture_sha256"])
run = read(raw / "run.json", seal["run_sha256"])
index = read(raw / "pixel-index.json", seal["index_sha256"])
truth = read(raw / "offline-truth.json", seal["truth_sha256"])
local = read(raw / "local-clearance-seal.json")
assert local["acquisition_seal_sha256"] == receipt["capture_sha256"]
rows = read(raw / "local-clearance.json", local["local_clearance_sha256"])["rows"]
trace = read(case / "lift-qualification-trace.json")
tree = root / "builds" / allocation["runtime_build_sha256"] / "runtime-source"
lock = read(tree / "runtime-build.json", allocation["runtime_build_sha256"])
name = "scripts/graduation/g1_t01_fixed_solver_entry.json"
reference = read(tree / name, lock["runtime_files_sha256"][name])
assert trace["entry_observable_source_sha256"] == reference["source_sha256"]
pre, = [row for row in rows if row["skill"] == "LIFT" and row["phase"] == "PRE"]
robot = pre["robot"]
assert pre["physics_step"] == reference["step"] and pre["target_xyz"] == reference["target"]
assert robot["handoff"]["entry_command_seq"] == reference["command_seq"] and robot["last_accepted_gripper_open"] is False
for group, values in (("robot", robot), ("drive", robot["handoff"])):
    for field, expected in reference[group].items():
        assert max(abs(a-b) for a,b in zip(values[field], expected, strict=True)) <= 1e-10
frames = {item["frame_id"]: item for item in index["frames"]}
for sample in trace["frames"]:
    item = frames[sample["frame_id"]]
    assert item["checksum_sha256"] == sample["checksum_sha256"]
    read(raw / item["file"], item["file_sha256"])
observed = [dict(step=frames[s["frame_id"]]["physics_step"], phase=s["phase"],
                 frame_id=s["frame_id"], status=s["status"], reason=s["reason"]) for s in trace["frames"]]
end = receipt["actual_physics_steps"]
assert end <= plan["budget"]["physics_steps_max"]
cmd = read(raw / "backend-commands.json", receipt["full_commands_sha256"])
assert cmd[-1]["type"] == "emergency_stop" and cmd[-1]["accepted"] and cmd[-1]["physics_step"] == end
assert run["safe_stop"]["success"] and run["safe_stop"]["details"]["physics_steps"] == 0
samples = [s for s in truth["samples"] if reference["step"] <= s["physics_step"] <= end]
assert samples[0]["physics_step"] == reference["step"] and samples[-1]["physics_step"] == end
height = [s["object_geom_position_m"][2] for s in samples]
native_requests = read(case / "qualification-native-camera.json")["native_camera_requests"]
assert native_requests <= plan["budget"]["native_camera_requests_max"]
witness_report = read(here.parent/"round-g1-t01-fixed-solver-next-window-20261129/result.public.json")
witness_root = Path("experiments/results/g1-t01-fixed-solver-next-window-20261129")
witness = read(witness_root/"1728/trajectory.json",witness_report["source"]["1728"])["rows"]
measured = {s["physics_step"]:s for s in truth["samples"]}
matched = []
for expected in witness[:9]:
    k = expected["step"]
    if k > end:
        break
    actual = measured[k]
    assert expected["tcp"] == actual["tcp_position_m"] and expected["center"] == actual["object_geom_position_m"]
    assert expected["rotation"] == actual["object_geom_rotation_row_major"] and expected["contacts"] == actual["contact_pairs"]
    assert expected["q"][:7] == actual["joint_positions_rad"] and expected["dq"][:7] == actual["joint_velocities_rad_s"]
    assert expected["q"][7:9] == actual["finger_positions_m"] and expected["dq"][7:9] == actual["finger_velocities_m_s"]
    matched.append(k)
applied = [s for s in trace["before_integrations"] if 1720 <= s["physics_step"] < 1728]
assert len(applied) == 8
for state,after in zip(applied,witness[1:9],strict=True):
    assert state["physics_step"]+1 == after["step"] and state["ctrl"] == after["applied_ctrl"]
issued = [[c["physics_step"],c["command_seq"]] for c in cmd if 1720 <= c["physics_step"] < 1728 and c["accepted"]]
window_rows = []
for row in rows:
    if row["physics_step"]>=1720 and row["phase"]=="FEEDBACK":
        motion = row["evidence"].get("short_motion") or {}
        window_rows.append(dict(step=row["physics_step"], frame=row["frame_id"], pixel_sha=frames[row["frame_id"]]["file_sha256"],
            verdict=row["status"],reason=row["reason"],reference=motion.get("reference"),gap_m=motion.get("minimum_gap_m")))
print(json.dumps(dict(applied_controls_matched=len(applied),window_accepted_commands=issued,witnessed_physical_endpoints=matched,window_feedback=window_rows,generation=allocation["runtime_build_sha256"], receipt=sha(raw/"receipt.json"),
    batch=receipt["batch_sha256"], claim=receipt["claim_sha256"], allocation=receipt["allocation_sha256"],
    local_clearance_seal=sha(raw/"local-clearance-seal.json"), trace=sha(case/"lift-qualification-trace.json"),
    archived_truth=seal["truth_sha256"], original_reference=sha(tree/"scripts/graduation/g1_lift55_entry.json"),
    fixed_entry=sha(tree/name), bound_fields=sum(len(reference[g]) for g in ("robot","drive")),
    actions=[[a["skill"],a["status"],a.get("dispatched")] for a in run["actions"]],
    first_frame=observed[0], last_clear=next((x for x in reversed(observed) if x["status"]=="CLEAR"),None),
    first_nonclear=next((x for x in observed if x["status"]!="CLEAR"),None), final_frame=observed[-1],
    result=run["stop"], end=end, actual_lift_steps=len(trace["before_integrations"]),
    lift_frames=len(observed), saved_frames=len(frames), camera_requests=native_requests,
    entry_to_end_object_center_dz_mm=(height[-1]-height[0])*1000,
    maximum_object_center_dz_mm=(max(height)-height[0])*1000, safe_stop_extra_steps=0,
    formal=0, independent_score=0, remote=0, hardware=0),indent=2))
