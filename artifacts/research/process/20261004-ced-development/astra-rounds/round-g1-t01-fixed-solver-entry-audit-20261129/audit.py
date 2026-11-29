"""Resolve the historical four-term LIFT admission check from both acquisition seals."""
import hashlib
import json
from math import dist
from pathlib import Path

here = Path(__file__).resolve().parent
plan = json.loads((here / "plan.json").read_bytes())
inputs = plan["inputs"]


def read(path, digest):
    data = path.read_bytes()
    assert hashlib.sha256(data).hexdigest() == digest, path
    return json.loads(data)


for name, digest in inputs.items():
    assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == digest
reference_path, = [Path(name) for name in inputs if name.endswith("/g1_lift55_entry.json")]
ref = read(reference_path, inputs[str(reference_path)])
reference = {"step": ref["step"], "target": ref["target"], "command_seq": ref["command_seq"],
             "last_accepted_gripper_open": False}


def resolve(label):
    folder = Path("experiments/results/g1-complete-cv-repair-20261125/batches") / label / "cvfix-t01"
    raw = folder / "instance"
    receipt = read(raw / "receipt.json", inputs[str(raw / "receipt.json")])
    seal = read(raw / "acquisition-seal.json", receipt["capture_sha256"])
    run = read(raw / "run.json", seal["run_sha256"])
    audit = read(raw / "online-audit.json", seal["audit_sha256"])
    index = read(raw / "pixel-index.json", seal["index_sha256"])
    trace = read(folder / "lift-qualification-trace.json", inputs[str(folder / "lift-qualification-trace.json")])
    entry, = [row for row in trace["frames"] if row["phase"] == "PRE"]
    clock, = [c for c in run["action_clock_contexts"] if c["phase"] == "PRE" and c["skill"] == "LIFT"]
    assert entry["status"] == "CLEAR" and clock["absolute"] == entry["state"]["physics_step"]
    frame, = [f for f in index["frames"] if f["frame_id"] == entry["frame_id"]]
    assert frame["physics_step"] == clock["absolute"] and frame["checksum_sha256"] == clock["checksum_sha256"] == entry["checksum_sha256"]
    packet = read(raw / frame["file"], frame["file_sha256"])
    binding, = [b for b in run["grounding_contracts"] if b["skill"] == "LIFT"]
    record, = [a for a in audit if a.get("binding_sha256") == binding["binding_sha256"]]
    assert binding["frame_id"] == frame["frame_id"] and record["observation_id"] == packet["observation_id"]
    assert binding["checksum_sha256"] == record["checksum_sha256"] == frame["checksum_sha256"]
    step = record["grounded_step"]
    assert step in record["executed_contract"]["steps"] and step["skill"] == "LIFT"
    target = step["parameters"]["target_pose"]
    shield, = [a for a in audit if a.get("phase") == "PRE" and a.get("step_id") == step["step_id"]
               and a.get("frame_id") == frame["frame_id"] and "target_pose" in a]
    assert shield["target_pose"] == target
    tcp = record["online"]["robot_state"]["tcp_pose"]
    assert all(tcp[k] == target[k] for k in "xy")
    commands = read(raw / "backend-commands.json", receipt["full_commands_sha256"])
    prefix = commands[:entry["state"]["command_count"]]
    assert prefix[-1]["command_seq"] == entry["motion"]["command_seq"]
    gripper = next(c for c in reversed(prefix) if c["type"] == "gripper" and c["accepted"])
    assert gripper["target_open"] is entry["state"]["gripper_open"]
    values = dict(step=clock["absolute"], target=target, command_seq=prefix[-1]["command_seq"],
                  last_accepted_gripper_open=gripper["target_open"])
    return dict(values=values, mismatches=[k for k in reference if reference[k] != values[k]],
                delta_mm={k: 1000*(target[k]-reference["target"][k]) for k in "xyz"},
                distance_mm=1000*dist([target[k] for k in "xyz"], [reference["target"][k] for k in "xyz"]),
                grounding_binding=binding["binding_sha256"], entry_frame_id=frame["frame_id"],
                entry_frame_sha256=frame["file_sha256"], sealed_audit_sha256=seal["audit_sha256"])


old = resolve("train-t01-feedback-clock-01")
new = resolve("train-t01-fixed-solver-01")
assert old["mismatches"] == [] and new["mismatches"] == ["target"]
print(json.dumps(dict(historical=reference, baseline=old, fixed_solver=new), indent=2))
