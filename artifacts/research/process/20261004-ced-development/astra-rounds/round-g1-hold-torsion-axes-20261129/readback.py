import hashlib
import json
import math
from pathlib import Path

here=Path(__file__).resolve().parent
plan=json.loads((here/"plan.json").read_bytes())
manifest=json.loads((here/"manifest.json").read_bytes())
expected={"control"}|{f"{a}_{s}_{v}" for a in plan["axis_names"] for s in plan["signs"] for v in plan["magnitudes_nm"]}
assert set(manifest["files"])==expected and manifest["diagnostic_steps"]==120*len(expected)
out={}
common=None
for name,h in manifest["files"].items():
    data=(Path(manifest["directory"])/(name+".json")).read_bytes()
    assert hashlib.sha256(data).hexdigest()==h
    d=json.loads(data)
    rows=d["rows"]
    assert d["name"]==name and [r["step"] for r in rows]==list(range(3064,3185))
    assert [s["step"] for s in d["shutters"]]==list(range(3064,3185,8))
    if name=="control":
        common=rows[:61]
    assert common==rows[:61]
    v=[math.hypot(*r["object_velocity"][:3]) for r in rows]
    w=[math.hypot(*r["object_velocity"][3:]) for r in rows]
    linear=[r["step"] for r,x in zip(rows,v) if x>0.02]
    angular=[r["step"] for r,x in zip(rows,w) if x>0.5]
    wrist=[r["step"] for r in rows if r["arm"][0]>0.02 or r["arm"][1]>0.5]
    outside=[r["step"] for r in rows if not(r["bilateral_only"] and r["lever"]<=.1 and r["clearance"]>=.05)]
    assert math.isclose(math.hypot(*d["torque_world"]),0 if name=="control" else float(name.split("_")[2]))
    out[name]=dict(linear_peak=max(v),angular_peak=max(w),wrist_linear_peak=max(r["arm"][0] for r in rows),
                   wrist_angular_peak=max(r["arm"][1] for r in rows),linear_fast=linear,angular_fast=angular,
                   angular_only=sorted(set(angular)-set(linear)),wrist_fast=wrist,outside_domain=outside,
                   angular_on_shutter_grid=[k for k in angular if (k-3064)%8==0])
print(json.dumps(out,indent=2,allow_nan=False))
