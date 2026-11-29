"""Compare the onset, direction and size of motion on both original-clock branches."""
import hashlib
import json
from math import dist
from pathlib import Path

here = Path(__file__).resolve().parent
root = Path(json.loads((here/"plan.json").read_bytes())["output"])
seal = json.loads((root/"seal.json").read_bytes())
result = {}
history = {}
for label in ("A","B"):
    data = (root/label/"trajectory.json").read_bytes()
    assert hashlib.sha256(data).hexdigest() == seal[label]
    rows = json.loads(data)
    assert [r["step"] for r in rows] == list(range(1632,1721))
    history[label] = rows
    first = next((r for r in rows if dist(r["rate_mm_s"],[0]*3)>2.5),None)
    first_feedback = next((r["step"] for r in rows if (r["step"]-1632)%8==0 and dist(r["rate_mm_s"],[0]*3)>2.5),None)
    expected_contacts = [{"object_geom",other} for other in ("table","left_finger_geom","right_finger_geom")]
    def delta(key):
        return [1000*(b-a) for a,b in zip(rows[0][key],rows[-1][key],strict=True)]
    result[label] = dict(steps=len(rows)-1,new_commands=rows[-1]["count"]-rows[0]["count"],
        first_above_quiet=first["step"] if first else None,first_above_quiet_on_feedback_clock=first_feedback,
        peak_mm_s=max(dist(r["rate_mm_s"],[0]*3) for r in rows),final_rate_mm_s=rows[-1]["rate_mm_s"],
        contact_absence={other:[r["step"] for r in rows if not any(set(pair)=={"object_geom",other} for pair in r["contacts"])] for other in ("table","left_finger_geom","right_finger_geom")},
        tcp_delta_mm=delta("tcp"),object_center_delta_mm=delta("object_center"),
        bilateral_and_table_at_all_endpoints=all(all(any(set(pair)==required for pair in r["contacts"])
        for required in expected_contacts) for r in rows))
assert history["A"][0]==history["B"][0]
assert result["A"]["new_commands"]==18 and result["B"]["new_commands"]==0
arch=json.loads((here.parent/"round-g1-t01-fixed-solver-lift-domain-20261129/result.public.json").read_bytes())
for a in arch:
    assert dist(history["A"][a["step"]-1632]["rate_mm_s"],a["rate_mm_s"])<1e-10
print(json.dumps(dict(source=seal,branches=result),indent=2))
