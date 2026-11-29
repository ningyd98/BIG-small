"""Join owner delivery and native completion to their original observation."""
from collections import defaultdict
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path

here = Path(__file__).resolve().parent
root = Path(json.loads((here / "plan.json").read_bytes())["private_output"])
path = root / "reply-times.json"
events = json.loads(path.read_bytes())
clock = json.loads((root / "clock.json").read_bytes())
by_id = defaultdict(list)
for event in events:
    assert event["observation_id"]
    by_id[event["observation_id"]].append(event)
receipts = {r["observation_id"] for r in clock["transport_receipts"]}
statements = []
for oid, rows in by_id.items():
    assert all(a["ns"] <= b["ns"] for a, b in zip(rows, rows[1:]))
    def one(name):
        hits = [r for r in rows if r["event"] == name]
        assert len(hits) <= 1
        return hits[0] if hits else None
    start = one("supervise_frame.enter")
    returned = one("supervise_frame.return")
    delivery = one("poll.delivery")
    if delivery:
        assert oid in receipts and returned and delivery["outcome"] is False
        assert start["ns"] <= returned["ns"] <= delivery["ns"]
    def elapsed(a, b):
        return (b["ns"] - a["ns"]) / 1e9 if a and b else None
    statements.append(dict(observation_id=oid, lifecycle=rows,
                           infer_s=elapsed(start, returned),
                           ready_to_boundary_delivery_s=elapsed(returned, delivery),
                           delivery_to_completion_entry_s=elapsed(delivery, one("complete_supervision_plan.enter"))))
assert receipts <= by_id.keys()
commits = [dict(cursor=t["cursor"], outcome=t.get("disposition") or t.get("error"),
                frame_age_s=(datetime.fromisoformat(t["transaction_at"]) -
                             datetime.fromisoformat(t["captured_at"])).total_seconds())
           for t in clock["supervision_transactions"] if t["kind"] == "COMPLETE_PLAN"]
print(json.dumps(dict(reply_times_sha256=sha256(path.read_bytes()).hexdigest(),
                      replies=statements, completion_transactions=commits), indent=2))
