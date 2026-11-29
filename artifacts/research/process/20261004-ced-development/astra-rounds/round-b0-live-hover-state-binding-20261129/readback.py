"""Join the fresh request and native owner state to their independently sealed references."""
import hashlib
import json
from pathlib import Path

here = Path(__file__).resolve().parent
def read(path):
    return json.loads(path.read_bytes())
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

plan = read(here / "plan.json")
out = Path(plan["private_output"])
reference = Path(plan["frozen_scene"]) / "capture/step-0120"
raw = out / "raw_episode_v3"
clock = read(out / "clock.json")
state = read(out / "gate-state.json")
records = read(raw / "raw-records.json")
gate, = clock["gates"]
route, = clock["routes"]
assert read(raw / "raw-consistency.json")["status"] == "COMPLETE"
assert state["commands"] == state["pending"] == 0 and not records["commands"] and not records["actions"]
assert gate["boundary"] == route["phase"] == state["boundary"] == "CLOUD_RETURN"
assert gate["status"] == "UNKNOWN" and route["source_record"]["reasons"] == gate["reasons"]
assert state["step"] == state["contract_step"] and state["step"]["skill"] == "MOVE_ABOVE"
assert clock["issued"] == [[state["observation_id"], state["observation_checksum"], state["backend_episode"]]]
assert gate["observation_id"] == state["observation_id"] and gate["observation_hash"] == state["observation_checksum"]
assert state["observation_episode"] == state["backend_episode"]
obs = read(out / "frames/001/observation.json")
prior = read(reference / "observation.json")
assert prior["episode_id"] != obs["episode_id"] == state["backend_episode"]
frame, = [p.parent for p in (raw / "frames").glob("*/source-frame.json")
          if read(p)["observation"]["observation_id"] == state["observation_id"]]
for key in ("intrinsics", "camera_to_world", "calibration_version", "depth_convention", "width", "height", "sim_time_s", "scene_id"):
    assert obs[key] == prior[key], key
payload = {}
for name, ref in (("rgb.png", "rgb.png"), ("depth.f32", "depth.f32"), ("mask.u8", "valid_mask.u8")):
    assert sha(frame / name) == sha(reference / ref)
    payload[name] = sha(frame / name)
archive, = [Path(p) for p in plan["evidence_sha256"] if p.endswith("/branches.jsonl")]
assert sha(archive) == plan["evidence_sha256"][str(archive)]
rows = list(map(json.loads, archive.read_bytes().splitlines()))
delay = state["physics_step"] - 120
assert 0 <= delay <= 1200 and clock["final_step"] == state["physics_step"]
branch = rows[delay]
assert branch["delay"] == delay and branch["start_sha256"] == state["state_sha256"]
assert all(other["start_sha256"] != state["state_sha256"] for other in rows if other["delay"] != delay)
params = state["step"]["parameters"]
print(json.dumps(dict(raw_sha256={p.name: sha(p) for p in (raw / "raw-records.json", raw / "raw-consistency.json",
    out / "gate-state.json", out / "clock.json", frame / "source-frame.json")}, payload_sha256=payload,
    delay=delay, gate_step=state["physics_step"], matched_integration_state=state["state_sha256"],
    packed_state_values=state["state_width"], rejected_other_start_ticks=len(rows)-1, semantic_parameters=params,
    resolved_target_present="target_pose" in params, velocity_present="tcp_velocity" in params,
    acceleration_present="acceleration" in params, original_gate=gate["status"], reasons=gate["reasons"],
    frames=clock["frames"], formal=0, actions=0, remote=0), indent=2))
