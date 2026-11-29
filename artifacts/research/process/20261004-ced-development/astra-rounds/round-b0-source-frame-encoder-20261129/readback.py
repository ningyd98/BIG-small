"""Reconcile the bounded attempt against native raw physics, commands and SQLite."""
import hashlib
import json
import sqlite3
from collections import Counter
from datetime import datetime
from pathlib import Path

here = Path(__file__).resolve().parent
def read(path):
    return json.loads(path.read_bytes())
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

plan = read(here / "plan.json")
for name, expected in (plan["source_sha256"] | plan["evidence_sha256"] | read(here/"candidate.json")["modified"]).items():
    assert sha(Path(name)) == expected, name
candidate = read(here/"candidate.json")
assert sha(here/"plan.json") == candidate["plan_sha256"] and sha(here/"probe.py") == candidate["driver_sha256"]
root = Path(plan["private_output"])
raw = root/"raw_episode_v3"
inputs = [root/"clock.json", root/"reobserve.json", root/"candidate.json", raw/"raw-records.json", raw/"raw-consistency.json"]
clock, obs, preview, records, audit = map(read, inputs)
dbfile, = root.rglob("events.sqlite")
inputs.append(dbfile)
with sqlite3.connect(dbfile.resolve().as_uri()+"?mode=ro", uri=True) as db:
    durable = [json.loads(row[0]) for row in db.execute("select payload_json from visual_verification_routes order by rowid")]
assert durable == [r["source_record"] for r in clock["routes"]]
commands = [c["command_payload"] for c in records["commands"]]
assert commands == clock["commands"]
spans = records["actions"]
assert len(spans) <= 1
report = dict(terminal=clock["terminal"], audit_status=audit["status"], action_spans=len(spans), commands=dict(Counter(c["type"] for c in commands)),
              routes=[(r["input"]["phase"],r["route"]) for r in durable], formal=0, hardware=0, remote=0)
if (root/"hover.json").exists():
    inputs.append(root/"hover.json")
    hover = read(inputs[-1])
    start, end = hover["started"], hover["end"]
    assert start == obs["end_step"] and end == clock["final_step"] and 0 <= end-start <= 780
    assert datetime.fromisoformat(hover["admitted"]) < datetime.fromisoformat(hover["expires"])
    branchfile, = [Path(f) for f in plan["evidence_sha256"] if f.endswith("/branches.jsonl")]
    branch = json.loads(branchfile.read_bytes().splitlines()[start-120])
    assert hover["state_sha256"] == branch["start_sha256"] == preview["before"] == preview["after"]
    action, = spans
    assert action["step_id"] == "step-01" and action["attempt"] == 1
    assert action["executed_step_payload"] == preview["step"]
    assert all(c["owner_action_span_id"] == action["span_id"] for c in records["commands"])
    samples = [r["post_state_payload"] for r in records["physics"] if start < r["physics_step"] <= end]
    assert [s["physics_step"] for s in samples] == list(range(start+1,end+1))
    passivefile, = [Path(f) for f in plan["evidence_sha256"] if f.endswith("/capture/physical.jsonl")]
    reference = {r["step"]:r for r in map(json.loads,passivefile.read_bytes().splitlines())}
    matches = sum(s["object_geom_position_m"] == reference[s["physics_step"]]["object_center_m"] and
                  s["object_geom_rotation_row_major"] == reference[s["physics_step"]]["object_rotation_row_major"] and
                  s["sim_time_s"] == reference[s["physics_step"]]["sim_time_s"] for s in samples)
    result = action["returned_result"]
    report.update(start=start,end=end,action_ticks=end-start,disposition=action["disposition"],raw_error=action["error"],
                  returned=bool(result),success=hover.get("success"),matched_object_pose_and_clock=matches,
                  archived_endpoint_error_m=branch["position_error_m"],actual_endpoint_error_m=(result or {}).get("details",{}).get("position_error_m"))
else:
    assert not spans and not commands
transactions = clock["supervision_transactions"]
with sqlite3.connect(dbfile.resolve().as_uri()+"?mode=ro",uri=True) as db:
    row, = db.execute("select payload_json from visual_supervision")
ledger = json.loads(row[0])
history = ledger["history"]
commits = [t for t in transactions if t.get("disposition") == "NEW_COMMIT"]
assert [(t["transaction_at"],t["kind"],t["cursor"]) for t in commits] == [
    (e["committed_at"],e["request"]["kind"],e["request"]["cursor"]) for e in history]
assert clock["period_s"] == ledger["definition"]["supervision_period_s"] == plan["period_s"] == 5.0
assert ledger["definition"]["task_timeout_s"] == 120
jobfile, = root.rglob("jobs.sqlite")
inputs.append(jobfile)
with sqlite3.connect(jobfile.resolve().as_uri()+"?mode=ro",uri=True) as db:
    (draft, manifest, timeout), = db.execute("select draft_json,manifest_json,timeout_seconds from simulation_jobs")
job_period_ms = json.loads(draft)["parameter_overrides"]["supervision_period_ms"]
assert job_period_ms == 5000 and json.loads(manifest)["pilot_assignment"]["period_s"] == 5.0 and timeout == 120
report["persisted_job_period_ms"] = job_period_ms
report["period_s"] = clock["period_s"]
report["task_timeout_s"] = ledger["definition"]["task_timeout_s"]
report["supervision_commits"] = len(commits)
report["reserved_supervisor_calls"] = ledger["supervisor_calls_reserved"]
report["max_supervisor_calls"] = ledger["max_supervisor_calls"]
report["last_transaction"] = transactions[-1] if transactions else None
failed = [t for t in transactions if t.get("disposition") is None]
for t in failed:
    if "captured_at" in t:
        now = datetime.fromisoformat(t["transaction_at"])
        t["frame_age_s"] = (now - datetime.fromisoformat(t["captured_at"])).total_seconds()
        t["remaining_lease_s"] = (datetime.fromisoformat(t["lease_expires"]) - now).total_seconds()
        t["remaining_task_s"] = (datetime.fromisoformat(t["deadline"]) - now).total_seconds()
        if t.get("kind") == "RESERVE_PLAN":
            claim, = [v for v in ledger["claims"].values() if v["cursor"] == t["cursor"]]
            req = ledger["definition"]["original"]["requirements"][claim["step_id"]]
            t["claim_status"] = claim["status"]
            t["ttl_s"] = req["ordinary_ttl_s"]
            t["frame_expired"] = t["frame_age_s"] > t["ttl_s"]
report["failed_transactions"] = failed
if spans and transactions and transactions[-1].get("captured_at"):
    interval, = [v for v in records["intervals"] if v["interval_id"] == spans[0]["interval_id"]]
    close = datetime.fromisoformat(interval["end"]["utc_at"])
    last = transactions[-1]
    report["attempt_clock"] = dict(
        duration_monotonic_s=(interval["end"]["mono_before_ns"]-interval["start"]["mono_after_ns"])/1e9,
        end_utc=close.isoformat(), last_frame_age_s=(close-datetime.fromisoformat(last["captured_at"])).total_seconds(),
        end_after_task_deadline_s=(close-datetime.fromisoformat(last["deadline"])).total_seconds(),
        lease_remaining_at_end_s=(datetime.fromisoformat(last["lease_expires"])-close).total_seconds()
    )
from statistics import median
def cycle_timing(transitions):
    cycles = {}
    for item in transitions:
        if item.get("disposition") == "NEW_COMMIT":
            cycles.setdefault(item["cursor"], {})[item["kind"]] = datetime.fromisoformat(item["transaction_at"])
    durations = [
        (stamps["RESERVE_PLAN"] - stamps["RESERVE_CAPTURE"]).total_seconds()
        for stamps in cycles.values() if "RESERVE_PLAN" in stamps and "RESERVE_CAPTURE" in stamps
    ]
    return dict(complete_capture_to_plan_sequences=len(durations),
                first_reservation_to_plan_s=durations[0] if durations else None,
                last_reservation_to_plan_s=durations[-1] if durations else None,
                median_reservation_to_plan_s=median(durations) if durations else None)
previous_clock, = [Path(p) for p in plan["evidence_sha256"] if p.endswith("/clock.json") and "supervision-record-fields-01" in p]
report["prior_cycle_timing"] = cycle_timing(read(previous_clock)["supervision_transactions"])
report["cycle_timing"] = cycle_timing(transactions)
if spans:
    action_physics = [i for i in records["intervals"] if i["kind"] == "PHYSICS_STEP" and start < i["end_step"] <= end]
    acquisition_ticks = {i["start_step"] for i in records["intervals"] if i["kind"] == "ACQUISITION"}
    gaps = {"with_capture": [], "without_capture": []}
    for earlier, later in zip(action_physics,action_physics[1:]):
        assert later["start_step"] == earlier["end_step"]
        key = "with_capture" if earlier["end_step"] in acquisition_ticks else "without_capture"
        gaps[key].append((later["start"]["mono_before_ns"]-earlier["end"]["mono_after_ns"])/1e9)
    report["inter_step_gap"] = {k:dict(count=len(v), total_s=sum(v),median_s=median(v) if v else None) for k,v in gaps.items()}
report["observer_refusals"] = clock["observer_refusals"]
if spans and report["success"]:
    assert report["disposition"] == "RETURNED" and report["returned"]
    report["frame_joins"] = dict(Counter(j["relation"] for j in records["joins"] if j["span_id"] == action["span_id"]))
    report["orientation_error_deg"] = result["details"]["orientation_error_deg"]
    assert report["frame_joins"].get("BEFORE_SUBMIT") == 1
    report["reference_tick_count_match"] = report["action_ticks"] == branch["skill_steps"] == 780
    report["reference_endpoint_error_match"] = report["actual_endpoint_error_m"] == report["archived_endpoint_error_m"]
report["camera_calls"] = len(clock["frames"])
assert report["camera_calls"] <= plan["limits"]["max_camera_calls"]
if spans and "camera_count_at_entry" in hover:
    report["pre_action_camera_calls"] = hover["camera_count_at_entry"]
    report["action_camera_calls"] = hover["camera_count_at_exit"] - hover["camera_count_at_entry"]
    assert report["pre_action_camera_calls"] <= plan["limits"]["max_pre_action_camera_calls"]
    assert report["action_camera_calls"] <= plan["limits"]["max_in_action_camera_calls"]
report["audit_reasons"] = audit["reasons"]
report["audit_counts"] = audit["counts"]
report["accepted_command_ticks"] = [c["physics_step"] for c in commands if c["accepted"]]
report["files_sha256"] = {str(f.relative_to(root)):sha(f) for f in inputs}
report["post_frame"] = effect = clock["post_frame"]
report["post_checks"] = clock["post_checks"]
report["transport_decisions"] = dict(Counter(item["recommendation"] for item in clock["transport_receipts"]))
report["ledger_operations"] = dict(Counter(event["request"]["kind"] for event in history))
assert len(clock["calls"]) == 1 and len(clock["transport_receipts"]) <= plan["limits"]["max_supervisor_responses"]
after = [row for row in records["joins"] if row["relation"] == "AFTER_RETURN"]
report["effect_join_confirmed"] = False
if "observation_id" in effect:
    joined = [row for row in after if row["span_id"] == action["span_id"] and row["observation_id"] == effect["observation_id"]
              and row["checksum_sha256"] == effect["checksum"] and row["identity"]["episode_id"] == effect["episode_id"]]
    assert effect["tick"] == end
    report["effect_join_confirmed"] = len(joined) == 1
if "decision" in effect:
    assert report["routes"][-1] == ("AFTER_EFFECT",effect["decision"])
report["inclusive_cost_count_ns"] = clock["active_cost"]
if (root/"native-timing.json").exists():
    path = root/"native-timing.json"
    report["files_sha256"][path.name] = sha(path)
    timings = read(path)["spans"]
    children = Counter()
    totals = Counter()
    exclusive = Counter()
    for span in timings:
        elapsed = span["end_ns"] - span["start_ns"]
        assert elapsed >= 0
        if span["parent"] is not None:
            parent = timings[span["parent"]-1]
            assert parent["start_ns"] <= span["start_ns"] <= span["end_ns"] <= parent["end_ns"]
            children[parent["seq"]] += elapsed
        totals[span["label"]] += elapsed
    for span in timings:
        own = span["end_ns"] - span["start_ns"] - children[span["seq"]]
        assert own >= 0
        exclusive[span["label"]] += own
    report["native_inclusive_s"] = {k:v/1e9 for k,v in totals.most_common()}
    report["native_exclusive_s"] = {k:v/1e9 for k,v in exclusive.most_common()}
window = clock["step_window"]
if "end_ns" in window and spans:
    cost = Counter()
    parents = []
    for side, name, start_ns, end_ns in sorted(clock["boundary_spans"], key=lambda item: (item[2],-item[3])):
        assert window["start_ns"] <= start_ns <= end_ns <= window["end_ns"]
        while parents and parents[-1][1] <= start_ns:
            parents.pop()
        duration = end_ns - start_ns
        if parents:
            assert end_ns <= parents[-1][1]
            cost[parents[-1][0]] -= duration
        label = side + "." + name
        cost[label] += duration
        parents.append((label, end_ns))
    report["boundary_exclusive_s"] = {k:v/1e9 for k,v in cost.most_common()}
    report["step_window_s"] = (window["end_ns"]-window["start_ns"])/1e9
source_cost = read(root/"source-encode.json")
report["background_encoding"] = dict(count=len(source_cost), seconds=sum(source_cost)/1e9)
report["files_sha256"]["source-encode.json"] = sha(root/"source-encode.json")
print(json.dumps(report,indent=2))
