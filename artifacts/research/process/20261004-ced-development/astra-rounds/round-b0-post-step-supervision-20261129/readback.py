"""Bind the two current-frame consumers to their separate, same-step native acquisitions."""
from datetime import datetime
import hashlib
import json
from pathlib import Path
import sqlite3

import numpy as np


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


here = Path(__file__).resolve().parent
registration = read(here / "candidate.json")
plan = read(here / "plan.json")
assert sha(here / "plan.json") == registration["plan_sha256"]
assert sha(here / "probe.py") == registration["driver_sha256"]
for f, h in (plan["source_sha256"] | plan["evidence_sha256"] | registration["candidate_sha256"]).items():
    assert sha(Path(f)) == h, f
out = Path(plan["private_output"])
raw = out / "raw_episode_v3"
clock, new, records, audit = [read(p) for p in (out/"clock.json", out/"reobserve.json",
                                                  raw/"raw-records.json", raw/"raw-consistency.json")]
assert audit["status"] == "COMPLETE" and not audit["reasons"]
assert clock["terminal"]["reason"] == "DEVELOPMENT_NEXT_CAPTURE"
g1, g2 = clock["gates"]
r1, r2 = [r["source_record"] for r in clock["routes"]]
assert r1["route"] == r2["route"] == "REOBSERVE"
assert g1["reasons"] == r1["reasons"] == ["calibrated_error_or_motion_bound_missing"]
assert g2["reasons"] == r2["reasons"] == ["identity_or_sensor_unknown"]
assert new["source_binding"] == "outside_registered_frame"
assert not records["actions"] and not records["commands"]
database, = out.rglob("events.sqlite")
with sqlite3.connect(database.resolve().as_uri()+"?mode=ro", uri=True) as db:
    payload, = db.execute("select payload_json from visual_supervision").fetchall()
supervision = json.loads(payload[0])
claim, = supervision["claims"].values()
assert claim["kind"] == "SUPERVISION" and claim["capture_completed_at"]
frames = {r["observation_payload"]["observation_id"]: r for r in records["frames"]}
initial, periodic, fresh = [frames[k] for k in (g1["observation_id"], claim["context"]["observation_id"],
                                                new["observation_id"])]
assert periodic["observation_payload"] == claim["observation"]
assert fresh["observation_payload"] == r2["input"]["online"]["observation"]
assert g2["observation_id"] == new["observation_id"]
assert all(r["input_role"] == "ONLINE" for r in (initial, periodic, fresh))
assert initial["record_seq"] < periodic["record_seq"] < fresh["record_seq"]
assert periodic["joined_physics_observation_hash"] == fresh["joined_physics_observation_hash"]
assert new["end_step"] == clock["final_step"] == new["start_step"] + 1
after = (datetime.fromisoformat(new["captured_at"]) - datetime.fromisoformat(new["registered_at"])).total_seconds()
assert after > 0
different = {}
for name, dtype in [("depth.f32","<f4"),("mask.u8","u1"),("instances.i32","<i4")]:
    arrays = [np.fromfile(raw/"frames"/r["acquisition_id"]/name, dtype) for r in (initial,fresh)]
    different[name] = int(np.count_nonzero(arrays[0].view("u"+str(arrays[0].itemsize)) != arrays[1].view("u"+str(arrays[1].itemsize))))
rgb_same = sha(raw/"frames"/initial["acquisition_id"]/"rgb.png") == sha(raw/"frames"/fresh["acquisition_id"]/"rgb.png")
print(json.dumps(dict(source_sha256={p.name:sha(p) for p in (database,out/"clock.json",out/"reobserve.json",
    raw/"raw-records.json",raw/"raw-consistency.json")},camera_steps=clock["frames"],ids=[r["acquisition_id"] for r in (initial,periodic,fresh)],
    completed_reobservations=1,captured_after_registration_s=after,second_gate=g2["reasons"],
    supervision_claim_status=claim["status"],supervisor_reservations=supervision["supervisor_calls_reserved"],
    rgb_png_equal=rgb_same,changed_pixels=different,raw_status=audit["status"],formal=0,actions=0,remote=0),indent=2))
