"""Compare identical native feedback windows, keeping wall intervals disjoint."""
import json
from pathlib import Path
import hashlib
plan=json.loads(Path(__file__).with_name("live-plan.json").read_bytes())
root=Path("experiments/results/g1-complete-cv-repair-20261125/batches")
def read(path,expected=None):
    blob=path.read_bytes()
    if expected: assert hashlib.sha256(blob).hexdigest()==expected
    return json.loads(blob)
def rows(label):
    raw=root/label/"cvfix-t01/instance"
    seal=read(raw/"local-clearance-seal.json")
    assert seal["acquisition_seal_sha256"]==read(raw/"receipt.json")["capture_sha256"]
    return [r for r in read(raw/"local-clearance.json",seal["local_clearance_sha256"])["rows"]
            if (r["skill"],r["phase"])==("LIFT","FEEDBACK")]
labels=["train-t01-frame-depth-reuse-01",plan["old_label"],plan["label"]]
streams=[rows(label) for label in labels]
count=min(map(len,streams))
results={}
for label,stream in zip(labels,streams):
    common=stream[:count]
    for ref,row in zip(streams[1],common):
        assert row["physics_step"]==ref["physics_step"]
        for field in ("status","reason","depth","short_motion"):
            assert row["evidence"].get(field)==ref["evidence"].get(field),(field,row["physics_step"])
    span=(common[-1]["local_end_ns"]-common[0]["capture_start_ns"])*1e-9
    gate=sum(r["gate_ms"] for r in common)*.001
    chain=sum(r["capture_through_gate_ms"] for r in common)*.001
    results[label]=dict(first_step=common[0]["physics_step"],last_step=common[-1]["physics_step"],
                        matched_feedback=count,wall_s=span,gate_s=gate,capture_to_gate_start_s=chain-gate,between_feedback_s=span-chain)
print(json.dumps(results,indent=2))
