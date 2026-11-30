"""Join sealed online estimates to their native object_geom state, without image or controller input."""
import hashlib,json,sys
from pathlib import Path
from collections import Counter
import numpy as np
r=Path(__file__).resolve().parent
def read(p,h=None):
    raw=p.read_bytes()
    if h:assert hashlib.sha256(raw).hexdigest()==h
    return json.loads(raw)
def top_of(s,x):
    if (s["episode_id"],s["physics_step"],s["sim_time_s"])!=(x["episode"],x["step"],x["time"]):raise ValueError("truth/exposure episode, step or clock differs")
    if s["object_half_extent_m"]!=[.035]*3:raise ValueError("not the registered cube geom")
    return np.array(s["object_geom_position_m"])+np.array(s["object_geom_rotation_row_major"]).reshape(3,3)[:,2]*s["object_half_extent_m"][2]
digest=(r/"predictions.sha256").read_text().split()[0]
pred=read(r/("prediction-"+sys.argv[1]+".json"),digest)
base=Path("experiments/results/g1-complete-cv-repair-20261125/batches/train-full-04")
scope=read(r/"plan.json")["inputs"];batch=read(base/"allocation.json",scope[str(base/"allocation.json")])
out={};stages=["MOVE_ABOVE","APPROACH","GRASP","LIFT","MOVE_TO_REGION","PLACE","RELEASE","RETREAT","reset","bootstrap","registration-handoff","terminal"]
for c in batch["cases"]:
    case=c["id"];d=base/case/"instance";seal=read(d/"acquisition-seal.json",scope[str(d/"acquisition-seal.json")]);truth=read(d/"offline-truth.json",seal["truth_sha256"])
    assert (truth["scene"],truth["asset_sha256"],truth["allocation_sha256"])==(c["scene_id"],c["asset_sha256"],c["allocation_sha256"])
    states={s["physics_step"]:s for s in truth["samples"]};assert len(states)==len(truth["samples"])
    rows=[x for x in pred if x["case"]==case];assert all(x["stage"] in stages and x["episode"]==truth["episode"] for x in rows)
    scores={};result=[]
    for x in rows:
        state=states.get(x["step"]);target=top_of(state,x) if state else None
        err=float(np.linalg.norm(target-np.array(x["point"]))*1000) if target is not None and x["point"] is not None else None
        result.append(dict(frame_id=x["frame_id"],stage=x["stage"],step=x["step"],error_mm=err,truth_available=state is not None))
    for stage in stages:
        sub=[x for x in rows if x["stage"]==stage];er=[x["error_mm"] for x in result if x["stage"]==stage and x["error_mm"] is not None]
        scores[stage]=dict(total=len(sub),online_calls=sum(bool(x["callers"]) for x in sub),selected=sum(x["point"] is not None for x in sub),matched=len(er),p90_mm=None if not er else float(np.percentile(er,90,method="linear")),within_10mm=sum(v<=10 for v in er),refusals=dict(Counter(x["reason"] for x in sub if x["point"] is None)))
    x=next(x for x in rows if x["point"] is not None and x["step"] in states);s=states[x["step"]]
    for bad in (dict(s,episode_id="wrong"),dict(s,physics_step=x["step"]+1),dict(s,sim_time_s=x["time"]+.001),dict(s,object_half_extent_m=[.035,.035,.05])):
        try: top_of(bad,x)
        except ValueError:pass
        else:raise AssertionError("invalid truth association accepted")
    out[case]=dict(stages=scores,per_exposure=result,truth_sha256=seal["truth_sha256"],steps=len(states),pending_feedback=read(d/"local-clearance.json")["failed_feedback"],actions=[(a["skill"],a["status"]) for a in read(d/"run.json")["actions"]])
print(json.dumps(out,sort_keys=True,separators=(",",":")))
