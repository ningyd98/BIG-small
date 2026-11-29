"""Reconcile the provider cutoff with the owner's passive physics and canonical refusal."""
import hashlib
import json
from pathlib import Path

here=Path(__file__).resolve().parent
plan=json.loads((here/"plan.json").read_bytes())
out=Path(plan["private_output"])
def read(p):
    return json.loads(p.read_bytes())
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
record=read(out/"clock.json")
raw=out/"raw_episode_v3"
d=read(raw/"raw-records.json")
assert read(raw/"raw-consistency.json")["status"]=="COMPLETE"
waits=[x for x in d["intervals"] if x["kind"]=="WAIT"]
entry=record["applied_waits"]
assert len(entry)==len(waits)==2 and entry[-1]["cutoff"] < entry[0]["end_mono"]
reference={s["step"]:s for s in map(json.loads,(Path(plan["frozen_scene"])/"capture/physical.jsonl").read_bytes().splitlines())}
for w,e in zip(waits,entry,strict=True):
    assert (w["start_step"],w["end_step"])==(e["start_step"],e["end_step"])
    states=[v for v in d["physics"] if v["purpose_interval_id"]==w["interval_id"]]
    assert [v["physics_step"] for v in states]==list(range(w["start_step"]+1,w["end_step"]+1))
    for v in states:
        s=v["post_state_payload"]; ref=reference[v["physics_step"]]
        assert s["object_geom_position_m"]==ref["object_center_m"] and s["object_geom_rotation_row_major"]==ref["object_rotation_row_major"] and s["contact_pairs"]==ref["contacts"] and s["sim_time_s"]==ref["sim_time_s"]
g,=record["gates"]
route,=record["routes"]
assert g["boundary"]==route["phase"]=="CLOUD_RETURN" and g["status"]=="UNKNOWN"
assert route["source_record"]["reasons"]==g["reasons"]==["calibrated_error_or_motion_bound_missing"]
assert g["observation_id"]==record["issued"][0][0] and not d["actions"] and not d["commands"]
print(json.dumps(dict(hashes={p.name:sha(p) for p in (out/"clock.json",raw/"raw-records.json",raw/"raw-consistency.json")},
    period_s=record["period_s"],final_step=record["final_step"],wait_sim_s=record["mapping"]["wait_sim_s"],
    elapsed_wall_s=record["mapping"]["wall_s"],native_camera_steps=record["frames"],wait_batches=[w["end_step"]-w["start_step"] for w in waits],
    reply_preceded_first_callback_end_s=entry[0]["end_mono"]-entry[-1]["cutoff"],
    actions=0,remote=0,formal=0,original_plan_adopted=record["adopted"],gate=g["status"],reasons=g["reasons"]),indent=2))
