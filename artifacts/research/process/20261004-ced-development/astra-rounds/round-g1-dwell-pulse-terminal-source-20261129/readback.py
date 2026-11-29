"""Verify complete sealed branches and classify full-step and sampled motion."""
import hashlib
import json
import math
from pathlib import Path

here=Path(__file__).resolve().parent
receipt=json.loads((here/"manifest.json").read_bytes())
plan=json.loads((here/"plan.json").read_bytes())
assert set(receipt["files"])==set(plan["conditions"])-{"control"}
out={}
common=None
for name,digest in receipt["files"].items():
    data=(Path(receipt["directory"])/(name+".json")).read_bytes()
    assert hashlib.sha256(data).hexdigest()==digest
    rows=json.loads(data)
    assert [r["step"] for r in rows]==list(range(3064,3185))
    if common is None:
        common=rows[:61]
    assert rows[:61]==common
    for r in rows:
        assert all(math.isfinite(x) for x in (*r["arm"],*r["actual"],r["clearance"],r["lever"]))
    def fast(key):
        return [r["step"] for r in rows if r[key][0]>.02 or r[key][1]>.5]
    speed=fast("actual")
    wrist=fast("arm")
    domain=[r["step"] for r in rows if not (r["bilateral_only"] and r["clearance"]>=.05 and r["lever"]<=.1)]
    out[name]=dict(actual_fast=speed,wrist_fast=wrist,outside_domain=domain,
                   fast_on_original_shutter_grid=[k for k in speed if (k-3064)%8==0],
                   object_peaks=[max(r["actual"][k] for r in rows) for k in (0,1)],
                   wrist_peaks=[max(r["arm"][k] for r in rows) for k in (0,1)])
print(json.dumps(out,indent=2))
