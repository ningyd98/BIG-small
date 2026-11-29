"""Locate the full-step deadline on the original owner thread in three frozen jobs."""
from hashlib import sha256
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_bytes())


plan = read(Path(__file__).with_name("plan.json"))
for f, h in plan["inputs"].items():
    assert sha256(Path(f).read_bytes()).hexdigest() == h, f
report = {}
for root in map(Path,plan["roots"]):
    clock, timing, events, hover = [read(root/f) for f in
                                    ("clock.json","native-timing.json","reply-times.json","hover.json")]
    start, end = [clock["step_window"][k] for k in ("start_ns","end_ns")]
    deadline = start+5_000_000_000
    def spans(label):
        return sorted((s["start_ns"],s["end_ns"]) for s in timing["spans"] if s["label"]==label)
    (entry, returned), = spans("controller")
    assert start < entry < deadline < returned < end
    commands = clock["commands"]
    assert [x["type"] for x in commands]==["joint_target"]*156+["hold_current_joints"]
    assert all(x["accepted"] for x in commands)
    assert [x["physics_step"] for x in commands]==list(range(hover["started"],hover["end"]+1,5))
    runs = spans("mj_step")
    calls = spans("backend_command")
    assert len(calls)==157 and len(runs)==780
    assert all(sum(a<=x<=y<=b for x,y in runs)==5 for (_,a),(b,_) in zip(calls,calls[1:]))
    completed = sum(y<=deadline for x,y in runs)
    oid, = [e["observation_id"] for e in events if e["event"]=="poll.delivery"]
    assert oid in {r["observation_id"] for r in clock["transport_receipts"]}
    first = {e["event"]:e["ns"] for e in events if e["observation_id"]==oid}
    infer = first["supervise_frame.enter"]
    ready = first["supervise_frame.return"]
    deliver = first["poll.delivery"]
    _,_,post,post_end = next(row for row in clock["boundary_spans"] if row[:2]==["post","apply_supervision"])
    assert entry <= infer < ready < returned <= post <= deliver <= post_end <= end
    classify = first["classify_supervision_reply.return"]-first["classify_supervision_reply.enter"]
    assert deliver<=first["classify_supervision_reply.enter"]<first["classify_supervision_reply.return"]<=post_end
    complete = None
    if "complete_supervision_plan.enter" in first:
        a,b = (first["complete_supervision_plan."+k] for k in ("enter","return"))
        assert first["classify_supervision_reply.return"]<=a<b<=post_end
        complete=b-a
    pieces=[entry-start,returned-entry,end-returned]
    assert sum(pieces)==end-start
    report[root.name]=dict(step_ns=end-start,pre_ns=pieces[0],controller_ns=pieces[1],post_ns=pieces[2],
        controller_over_full_budget_ns=pieces[1]-5_000_000_000,
        overrun_before_controller_return_ns=returned-deadline,
        completed_mj_steps_at_deadline=completed,last_completed_physics_step=hover["started"]+completed,
        remaining_steps=780-completed,first_reply_ready_relative_to_deadline_ns=ready-deadline,
        inference_overlapping_controller_ns=ready-infer,ready_to_controller_return_ns=returned-ready,
        post_apply_ns=post_end-post,post_apply_classify_ns=classify,post_apply_complete_ns=complete,
        post_apply_other_ns=post_end-post-classify-(complete or 0),
        observed_transaction_outcomes=[x.get("disposition") or x.get("error") for x in clock["supervision_transactions"]
                                       if x["kind"]=="COMPLETE_PLAN"])
print(json.dumps(report,indent=2))
