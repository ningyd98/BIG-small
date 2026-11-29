"""Reconcile every RK4 clock, evaluation pose and final translation with its derivatives."""
import json
import hashlib
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np

here=Path(__file__).resolve().parent
plan=json.loads((here/"plan.json").read_bytes())
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
out=Path(plan["private_output"])
r=json.loads((out/"receipt.json").read_bytes())
assert r["driver_sha256"]==sha(here/"measure.py") and r["stage_sha256"]==sha(out/"stages.jsonl")
rows=[json.loads(line) for line in (out/"stages.jsonl").read_bytes().splitlines()]
assert [v["step"] for v in rows]==list(range(121,2521))
t=np.array([[x[0] for x in v["stages"]] for v in rows])
p=np.array([[x[1] for x in v["stages"]] for v in rows])
v=np.array([[x[2] for x in row["stages"]] for row in rows])
gap=np.array([[x[3] for x in row["stages"]] for row in rows])
start=np.array([row["before"] for row in rows])
end=np.array([row["after"] for row in rows])
dt=r["dt"]
assert np.array_equal(start[1:],end[:-1]) and np.array_equal(p[:,0],start)
assert np.max(abs((t-t[:,:1])-dt*np.array([0,.5,.5,1])))<1e-12
expected=start[:,None,:]+dt*np.array([.5,.5,1.])[None,:,None]*v[:,:3,:3]
residual=float(abs(p[:,1:]-expected).max())
weighted=v[:,:,:3]*np.array([1,2,2,1])[None,:,None]
closure=float(abs(end-(start+dt*weighted.sum(1)/6)).max())
assert max(residual,closure)<1e-14
poly=np.stack((v[:,0,:3],v[:,1,:3]+v[:,2,:3]-.5*(v[:,0,:3]+v[:,3,:3]),v[:,3,:3]),axis=1)
assert np.max(abs(end-start-dt*poly.mean(1)))<1e-14
def per_phase(sl):
    speed=np.linalg.norm(v[sl,:,:3],axis=-1)
    return dict(max_stage_linear_speed_m_s=float(speed.max()),max_stage_angular_speed_rad_s=float(np.linalg.norm(v[sl,:,3:],axis=-1).max()),
        min_stage_robot_object_separation_m=float(gap[sl].min()),max_dense_extension_center_speed_m_s=float(np.linalg.norm(poly[sl],axis=-1).max()),
        maximum_stage_center_excursion_m=float(np.linalg.norm(p[sl]-start[0],axis=-1).max()))
result=dict(stage_count=int(t.size),source_sha256=r["stage_sha256"],receipt_sha256=sha(out/"receipt.json"),physics_dt_s=dt,delay_s=1200*dt,
    delay=per_phase(slice(0,1200)),hover_and_hold=per_phase(slice(1200,None)),overall=per_phase(slice(None)),
    stage_translation_residual_m=residual,rk4_weighted_translation_residual_m=closure,
    original_target_return_step=r["return_step"],skill_details=r["skill"]["details"],formal_trials=0)
print(json.dumps(result,indent=2,allow_nan=False))
