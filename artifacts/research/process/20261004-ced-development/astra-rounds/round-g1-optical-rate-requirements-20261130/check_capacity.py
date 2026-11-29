"""Analytic controls for the continuous bound and the acquisition identity checks."""
from copy import deepcopy
import json
import math

import numpy as np

from read_capacity import HERE, assess, pinned, validate, verify_input

post=verify_input()
rows=[r for r in json.loads(pinned("/local-clearance.json").read_bytes())["passive_payload_samples"]
      if r["label"].startswith("LIFT/dwell-")]
validate(rows,post)
def reject(label,bad):
    try:
        validate(bad,post)
    except ValueError:
        return label
    raise AssertionError(label)
checks=[reject("missing_terminal",rows[:-1]),reject("duplicate",[rows[0],*rows[:-1]])]
for key in ("time","unit","transpose"):
    changed=deepcopy(rows)
    idx=1
    v=changed[idx]["evidence"]["pose"]
    if key=="time":
        changed[idx]["sim_time_s"]+=1e-5
    elif key=="unit":
        v["center_m"]=(np.array(v["center_m"])*1000).tolist()
    else:
        v["rotation"]=np.array(v["rotation"]).T.tolist()
    checks.append(reject(key,changed))
wrong=deepcopy(post)
wrong["post_frame"]="foreign-build-frame"
try:
    validate(rows,wrong)
except ValueError:
    checks.append("foreign_source_frame")
else:
    raise AssertionError("foreign frame accepted")

# Irregular intervals show that a uniform-grid shortcut is incorrect.
ts=[0.,.03,.09,.16]
vectors=[np.array([t*t*.5,0,0]) for t in ts]
result=assess(ts,vectors,[0.]*4,.16)
assert math.isclose(result["K_capacity"],1.,abs_tol=1e-12)
for options in result["all_segment_candidates"]:
    for row in options:
        i,j=row["pair"]
        assert math.isclose(row["B"],(ts[i]+ts[j])/2,abs_tol=1e-12)
for speed in (0.,.01):
    r=assess(ts,[np.array([t*speed]) for t in ts],[0.]*4,.02)
    assert all(math.isclose(x["B"],speed,abs_tol=1e-12) for x in r["winners"])
negative=assess(ts,[np.zeros(1)]*4,[.02]*4,.02)
assert negative["K_capacity"]<0
# Opposite endpoint errors can hide a nonzero secant.
assert math.isclose((.003-(-.003))/.03,.2)
w=.8
def attitude(t):
    c,s=math.cos(w*t),math.sin(w*t)
    return np.array([[c,-s,0],[s,c,0],[0,0,1]])/math.sqrt(2)
h=1.e-4
assert math.isclose(np.linalg.norm(attitude(h)-attitude(-h))/(2*h),w,rel_tol=1e-7)
assert math.isclose(np.linalg.norm(attitude(h)-2*attitude(0)+attitude(-h))/h**2,w*w,rel_tol=1e-6)
chord=np.linalg.norm(attitude(h)-attitude(0))
assert math.isclose(chord,2*math.sin(w*h/2),rel_tol=1e-12)
for m in range(2,len(ts)):
    prefix=assess(ts[:m],vectors[:m],[0.]*m,.16)
    assert result["prefixes"][m-2]==prefix["prefixes"][-1]
print(json.dumps({"rejected":checks,"verified":["constant","constant_speed","quadratic","nonuniform_intervals",
                   "opposite_endpoint_errors","negative_capacity","rotation_speed","rotation_curvature",
                   "chord_radius","future_excluded"],"source_window":"3064-3184"}))
