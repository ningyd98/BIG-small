"""Join already frozen optical predictions to the archived same-shutter labels."""
import hashlib
import json
import math
from pathlib import Path

root = Path(__file__).resolve().parent
plan = json.loads((root/"plan.json").read_bytes())
raw = Path(plan["output"])
one = (raw/"readback-1.json").read_bytes()
assert one==(raw/"readback-2.json").read_bytes()
pred = json.loads(one)
summary = {}
for slot, result in pred["slots"].items():
    path = Path(plan["mechanical"])/slot/"hold.jsonl"
    assert hashlib.sha256(path.read_bytes()).hexdigest()==plan["inputs"][str(path)]
    labels = [json.loads(line) for line in path.read_bytes().splitlines()]
    errors = []
    misses = []
    for row in result["rows"]:
        truth = labels[row["offset"]]
        assert row["step"]==truth["physics_step"]
        if row["qualified"]:
            error = math.dist(row["center_m"],truth["object_geom_position_m"])
            errors.append(error)
            if error>row["bound_m"]:
                misses.append(row["offset"])
    summary[slot] = {k:v for k,v in result.items() if k!="rows"} | dict(
        max_center_error_mm=max(errors,default=0)*1000, outside_center_bound_offsets=misses)
print(json.dumps(dict(seal_sha256=pred["seal_sha256"],predictions_sha256=hashlib.sha256(one).hexdigest(),
                      exposures=sum(len(x["rows"]) for x in pred["slots"].values()),slots=summary),indent=2))
