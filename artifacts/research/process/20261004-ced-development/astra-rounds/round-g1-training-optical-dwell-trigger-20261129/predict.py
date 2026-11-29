"""Chronological shadow trigger from the original online estimates; no truth input."""
import copy
import hashlib
import json
import math
from pathlib import Path

here=Path(__file__).parent
plan=json.loads((here/"plan.json").read_bytes())
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    return json.loads(p.read_bytes())
for n,h in plan["inputs"].items():
    assert sha(Path(n))==h,n

def height(row, m, frame, bundle, expected_step):
    if (row["status"]!="CLEAR" or not m["usable"] or m["selected_id"] not in m["usable_ids"]
        or row["frame_id"]!=m["frame_id"] or m["observation_id"]!=frame["frame_id"]
        or row["checksum_sha256"]!=m["checksum"] or m["checksum"]!=frame["checksum_sha256"]
        or m["scene_id"]!=bundle["scene"] or m["episode_id"]!=bundle["episode"]
        or row["physics_step"]!=expected_step or frame["physics_step"]!=expected_step
        or abs(row["sim_time_s"]-m["sim_time_s"])>1e-10):
        raise ValueError("current optical or gate source invalid")
    z=m["object_center_world_m"][2]
    if not math.isfinite(z):
        raise ValueError("nonfinite center")
    return z

def replay(p):
    idx=read(p/"pixel-index.json"); src=read(p/"online-vision.json")
    vis=read(p/"online-vision-seal.json"); gate=read(p/"local-clearance-seal.json")
    assert sha(p/"pixel-index.json")==read(p/"acquisition-seal.json")["index_sha256"]
    assert sha(p.parent/"attempt.json")==src["attempt_sha256"]==vis["attempt_sha256"]==gate["attempt_sha256"]
    assert sha(p/"acquisition-seal.json")==gate["acquisition_seal_sha256"]==vis["acquisition_sha256"]
    assert sha(p/"online-vision.json")==vis["online_vision_sha256"]
    assert sha(p/"local-clearance.json")==gate["local_clearance_sha256"]
    assert sha(p.parent/"allocation.json")==idx["allocation_sha256"]
    allocation=read(p.parent/"allocation.json")
    assert idx["scene"]==allocation["case"]["scene_id"]
    frames={r["frame_id"]:r for r in idx["frames"]}
    assert len(frames)==len(idx["frames"])
    rows=[r for r in read(p/"local-clearance.json")["rows"] if r["skill"]=="LIFT"]
    first=rows[0]["physics_step"]
    trace=[]; controls=[]; trigger=None; reason=None
    for i,r in enumerate(rows):
        assert r["phase"]==("FEEDBACK" if i else "PRE")
        step=first+max(0,i-1)*8
        f=frames[r["frame_id"]]; m=src["frames"][r["frame_id"]]["measurement"]
        assert sha(p/f["file"])==f["file_sha256"]
        if r["status"]!="CLEAR":
            reason=dict(step=step,reason=r["reason"]);break
        assert m["asset_sha256"]==allocation["asset_sha256"]
        z=height(r,m,f,idx,step)
        if i==0:
            reference=z
            for k,v in (("episode_id","foreign"),("checksum","0"*64),("step",step+8),("status","UNKNOWN")):
                row, est=copy.copy(r),copy.copy(m)
                if k=="status":row[k]=v
                elif k!="step":est[k]=v
                try:height(row,est,f,idx,v if k=="step" else step)
                except ValueError:controls.append(k)
                else:raise AssertionError(k)
        delta=(z-reference)*1000
        trace.append(dict(step=step,phase=r["phase"],frame_id=r["frame_id"],delta_mm=delta))
        if i and delta>65:
            trigger=step;break
    assert len(controls)==4
    return dict(reference_z_m=reference,trigger_step=trigger,stop=reason,negative_controls=controls,trace=trace)

root=Path("experiments/results/g1-complete-cv-repair-20261125/batches/train-full-04")
print(json.dumps({slot:replay(root/slot/"instance") for slot in ("cvfix-t01","cvfix-t02")},indent=2))
