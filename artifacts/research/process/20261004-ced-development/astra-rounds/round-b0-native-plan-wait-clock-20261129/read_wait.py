"""Join source exposure, passive controls and WAIT accounting to the original B0 owner."""
import hashlib
import json
from pathlib import Path

here=Path(__file__).resolve().parent
plan=json.loads((here/"plan.json").read_bytes())
out=Path(plan["private_output"]+"-registered")
def read(p):
    return json.loads(p.read_bytes())
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def duration(i):
    return (i["end"]["mono_after_ns"]-i["start"]["mono_before_ns"])*1e-9
record=read(out/"clock.json")
raw=out/"raw_episode_v3"
r=read(raw/"raw-records.json")
consistency=read(raw/"raw-consistency.json")
intervals=r["intervals"]
waits=[i for i in intervals if i["kind"]=="WAIT"]
controls={row["step"]:row for row in map(json.loads,(Path(plan["frozen_scene"])/"capture/physical.jsonl").read_bytes().splitlines())}
dt=record["mapping"]["physics_dt_s"]
parts=[]
for w in waits:
    steps=[x for x in r["physics"] if x["purpose_interval_id"]==w["interval_id"]]
    assert [x["physics_step"] for x in steps]==list(range(w["start_step"]+1,w["end_step"]+1))
    for x in steps:
        ref=controls[x["physics_step"]]
        s=x["post_state_payload"]
        for k,key in [("object_geom_position_m","object_center_m"),("object_geom_rotation_row_major","object_rotation_row_major"),("contact_pairs","contacts"),("sim_time_s","sim_time_s")]:
            assert s[k]==ref[key],(x["physics_step"],k)
    ids={x[key] for x in steps for key in ("control_interval_id","physics_interval_id")}
    active=sum(duration(i) for i in intervals if i["interval_id"] in ids)
    parts.append(dict(steps=len(steps),sim_s=dt*len(steps),wall_s=duration(w),control_and_mj_step_s=active))
assert sum(v["steps"] for v in parts)==record["final_step"]-120==sum(record["steps"][1:])
assert len(r["frames"])==len(record["frames"]) and not r["actions"] and not r["commands"]
p=next(Path(f) for f in plan["evidence_sha256"] if f.endswith("static-bound-cloud-return-01/B/runtime-boundary.json"))
old=read(p)
assert old["actual_integrations"]==120 and old["native_exposures_at_steps"]==[0,120,120]
print(json.dumps(dict(source_sha256={str(q):sha(q) for q in (out/"clock.json",raw/"raw-records.json",raw/"raw-consistency.json")},
    original_manual_plan_final_step=120,first_exposure_step=120,actual_end_step=record["final_step"],waits=parts,
    initial_plan_adopted=record["adopted"],fixture_responses=len(record["calls"]),native_camera_steps=record["frames"],
    wait_sim_s=record["mapping"]["wait_sim_s"],episode_wall_at_receipt_s=record["mapping"]["wall_s"],consistent=consistency["status"],
    terminal=record["terminal"],canonical_routes=len(record["routes"]),native_action_gates=len(record["gates"]),formal_runs=0,remote=0),indent=2))
