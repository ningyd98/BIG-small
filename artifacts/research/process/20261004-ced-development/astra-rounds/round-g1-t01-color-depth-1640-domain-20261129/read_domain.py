"""Replay the original direction filters and normalized state match at the first refusal."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

here = Path(__file__).resolve().parent
plan = json.loads((here / "plan.json").read_bytes())


def read(path, expected=None):
    data = path.read_bytes()
    if expected:
        assert hashlib.sha256(data).hexdigest() == expected, path
    return json.loads(data)


for name, digest in plan["inputs"].items():
    assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == digest
root = Path("experiments/results/g1-complete-cv-repair-20261125")
case = root/"batches"/plan["label"]/plan["case"]
allocation_path = case/"allocation.json"
allocation = read(allocation_path,read(case/"instance/receipt.json")["allocation_sha256"])
rt = (root/"builds"/allocation["runtime_build_sha256"]/"runtime-source").resolve()
lock = read(rt/"runtime-build.json",allocation["runtime_build_sha256"])
for file in ("g1_complete_cv_payload.py","g1_complete_cv_payload_profile.json","g1_complete_cv_geometry.py","g1_complete_cv_motion.py"):
    path = "scripts/graduation/"+file
    assert hashlib.sha256((rt/path).read_bytes()).hexdigest() == lock["runtime_files_sha256"][path]
sys.path[:0] = [str(rt), str(rt / "src")]
from scripts.graduation import g1_complete_cv_payload as gate
from scripts.graduation.g1_complete_cv_geometry import Model
from scripts.graduation.g1_complete_cv_motion import MotionGeometry

assert Path(gate.__file__).resolve().is_relative_to(rt)

raw = case / "instance"
receipt = read(raw / "receipt.json")
allocation = read(case / "allocation.json", receipt["allocation_sha256"])
seal = read(raw / "acquisition-seal.json", receipt["capture_sha256"])
local = read(raw / "local-clearance-seal.json")
assert local["acquisition_seal_sha256"] == receipt["capture_sha256"]
rows = read(raw / "local-clearance.json", local["local_clearance_sha256"])["rows"]
frames = read(raw / "pixel-index.json", seal["index_sha256"])["frames"]
asset = rt / Path(allocation["geometry"]["asset_path"])
model = MotionGeometry(Model(asset))
profile = read(rt / "scripts/graduation/g1_complete_cv_payload_profile.json")
assert profile["asset_sha256"] == allocation["asset_sha256"] == hashlib.sha256(asset.read_bytes()).hexdigest()
refs = np.array(profile["phases"]["LIFT"]["references"])
rates, drives = gate.tcp_directions(model, refs)
out = []
for step in (1632, 1640):
    row, = [r for r in rows if r["physics_step"] == step and (r["skill"], r["phase"]) == ("LIFT","FEEDBACK")]
    robot = row["robot"]
    observation = row["evidence"]["payload_observation"]
    pose = observation["pose"]
    item, = [f for f in frames if f["frame_id"] == row["frame_id"]]
    packet = read(raw / item["file"], item["file_sha256"])
    for src in (item, packet, pose, robot):
        assert src["frame_id"] == row["frame_id"] and src["checksum_sha256"] == row["checksum_sha256"]
    q, f, dq, df = [np.array(robot[k]) for k in ("joint_positions_rad","finger_positions_m","joint_velocities_rad_s","finger_velocities_m_s")]
    h = robot["handoff"]
    ctrl = np.r_[h["effective_joint_target_rad"], h["effective_finger_target_m"]]
    c, rot, e, basis, anchor = [np.array(pose[k]) for k in ("center_m","rotation","anchor_error_object_m","basis_error_object","anchor_object_m")]
    state = gate.state_features(model,np.r_[q,f][None],np.r_[dq,df][None],ctrl[None],c[None],rot[None])[0]
    axes = abs(model.solids(q[None],f[None],c[None],rot[None])[-1][0].T @ rot)
    err = np.zeros_like(state)
    err[-12:-9] = axes @ (e+basis@abs(anchor))
    err[-9:] = (axes@basis).ravel()
    rate, drive = gate.tcp_directions(model,state[None])
    a = gate.direction_compatible(rate[0],rates,.0025)
    b = gate.direction_compatible(drive[0],drives,.00025)
    groups = np.split((abs(refs-state)+err)/gate.SCALES,np.cumsum(gate.GROUPS)[:-1],axis=1)
    norms = sum(group.max(axis=1)**2 for group in groups)
    near = norms <= 1
    moving = np.linalg.norm(rates, axis=1) > .0025
    cosines = (rates[moving] @ rate[0]) / (np.linalg.norm(rates[moving],axis=1)*np.linalg.norm(rate))
    nearest_angle = float(np.degrees(np.arccos(np.clip(cosines.max(),-1,1))))
    chosen = gate.match(state,err,refs,a&b)
    motion = row["evidence"]["short_motion"]
    assert chosen == motion.get("reference")
    eligible = np.flatnonzero(a & b)
    nearest = int(eligible[np.argmin(norms[eligible])]) if len(eligible) else None
    group_names = ("arm_q","arm_dq","finger_q","finger_dq","arm_drive","finger_drive","object_center","object_rotation")
    assert len(group_names) == len(groups)
    group_cost = {name: float(group[nearest].max()**2) for name,group in zip(group_names,groups)} if nearest is not None else {}
    out.append(dict(step=step,status=row["status"],reason=motion["reason"],file_sha256=item["file_sha256"],
        reference=chosen, nearest_eligible=nearest, normalized_squared_contributions=group_cost, nearest_moving_reference_angle_deg=nearest_angle, references=len(refs), state=int(near.sum()), rate=int(a.sum()), drive=int(b.sum()),
        state_rate=int((near&a).sum()),state_drive=int((near&b).sum()),rate_drive=int((a&b).sum()),
        all=int((near&a&b).sum()),rate_mm_s=(rate[0]*1000).tolist(),drive_mm=(drive[0]*1000).tolist(),
        rate_norm_mm_s=float(np.linalg.norm(rate)*1000),drive_norm_mm=float(np.linalg.norm(drive)*1000),
        min_state_norm_squared=float(norms.min()),min_direction_qualified_norm_squared=float(norms[a&b].min()) if (a&b).any() else None))
assert out[0]["reference"] is not None and out[1]["reference"] is None
assert out[1]["reason"] == "payload_state_outside_continuous_training_domain"
# Mechanical continuation measures rate coverage only. Each row precedes the next command.
seal_path = next(Path(k) for k in plan["inputs"] if k.endswith("mechanics-20261129/seal.json"))
trajectory_name = "2944/trajectory.json"
trajectory = read(seal_path.parent / trajectory_name, read(seal_path)[trajectory_name])["rows"]
samples = [r for r in trajectory if 1640 <= r["step"] <= 2944 and (r["step"]-1640)%8 == 0]
def tcp_rate(row):
    q = np.array(row["q"][:7])[None]
    f = np.array(row["q"][7:9])[None]
    dq = np.array(row["dq"][:7])[None]
    return 240 * (model.poses(q+dq/240,f)[2] - model.poses(q,f)[2])[0]
for item in out:
    np.testing.assert_allclose(1000*tcp_rate(trajectory[item["step"]-1504]),item["rate_mm_s"],rtol=0,atol=1e-10)
extended = np.vstack((rates,tcp_rate(samples[0])))
missing = []
still_missing = []
for r in samples:
    v = tcp_rate(r)
    if not gate.direction_compatible(v,rates,.0025).any():
        missing.append(r["step"])
    if not gate.direction_compatible(v,extended,.0025).any():
        still_missing.append(r["step"])
print(json.dumps(dict(live=out,mechanical_rate_only=dict(samples=len(samples),original_missing=missing,
    missing_with_one_added_direction=still_missing)),indent=2))
