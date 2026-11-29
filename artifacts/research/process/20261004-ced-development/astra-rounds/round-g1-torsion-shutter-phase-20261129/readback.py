"""Compare successive images in the interior of the same registered print."""
import base64
import gzip
import hashlib
import importlib.util
import io
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

here=Path(__file__).resolve().parent
rounds=here.parent
plan=json.loads((here/"plan.json").read_bytes())
for name,digest in plan["inputs"].items():
    assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest
sys.path.insert(0,str(rounds/"round-g1-continuous-payload-observation-20261125"))
from fractions import Fraction
from scripts.graduation.g1_visibility_vision import measure_frame
from cloud_edge_robot_arm.vision.observations import RGBDObservation


def load(path):
    spec=importlib.util.spec_from_file_location(path.stem,path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read(path,digest=None):
    data=path.read_bytes()
    if digest and hashlib.sha256(data).hexdigest()!=digest:
        raise ValueError(str(path))
    return json.loads(data)


depth=load(rounds/"round-g1-print-depth-motion-20261129/read_depth.py")


def view(f,step,geometry,asset,episode,measure):
    assert f.episode_id==episode and abs(f.sim_time_s-step/240)<1e-9
    mask=depth.pixels(f.model_dump(),measure(f,geometry),episode,asset,geometry["registration_id"])
    return dict(episode=episode,scene=f.scene_id,calibration=f.calibration_version,frame=f.frame_id,
                step=step,mask=None if mask is None else mask[0],
                rgb=np.array(Image.open(io.BytesIO(base64.b64decode(f.rgb_png_base64)))))


def compare(left,right):
    if (any(left[k]!=right[k] for k in ["episode","scene","calibration"])
            or right["step"]-left["step"]!=8 or left["frame"]==right["frame"]
            or left["mask"] is None or right["mask"] is None):
        return None
    mask=left["mask"]&right["mask"]
    if mask.sum()<9:
        return None
    delta=np.max(np.abs(left["rgb"].astype(int)-right["rgb"]),axis=2)
    count=int(np.count_nonzero(delta[mask]))
    return dict(start=left["step"],end=right["step"],common=int(mask.sum()),changed=count,
                peak_code_delta=int(delta[mask].max()),full_changed=int(np.count_nonzero(delta)),alarm=count>0)


fit=read(rounds/"round-g1-print-rgb-motion-20261129/fit.public.json")
def ratio(row):
    return Fraction(row["changed"],row["common"])
threshold=Fraction(*plan["threshold"])
assert threshold==max(ratio(x["optical"]) for g in fit.values() for x in g)
cases=read(here/"capture.public.json")
assert cases==read(Path(cases[0]["file"]).parent/"index.json")
assert len({c["frame"] for c in cases})==42 and len({c["episode"] for c in cases})==14
alloc=read(Path(plan["case"])/"allocation.json")
manifest=read(here/"manifest.json")
results={}
for name in sorted({c["branch"] for c in cases}):
    shots=[c for c in cases if c["branch"]==name]
    assert [c["step"] for c in shots]==[3120,3128,3136]
    views=[]
    for c in shots:
        f=RGBDObservation.model_validate(read(Path(c["file"]),c["sha256"]))
        assert f.frame_id==c["frame"] and f.scene_id==alloc["case"]["scene_id"]
        views.append(view(f,c["step"],alloc["geometry"],alloc["asset_sha256"],c["episode"],measure_frame))
    trajectory=read(Path(manifest["directory"])/(name+".json"),manifest["files"][name])
    assert name==f"x_{trajectory['sign']}_offset_{trajectory['offset']}"
    rows=trajectory["rows"]
    intervals=[]
    for i in (0,1):
        optical=compare(views[i],views[i+1])
        assert optical is not None
        fraction=ratio(optical)
        start=shots[i]["step"]
        states=[r for r in rows if start<=r["step"]<=start+8]
        assert [r["step"] for r in states]==list(range(start,start+9))
        fast=[r["step"] for r in states if math.hypot(*r["object_velocity"][:3])>.02 or math.hypot(*r["object_velocity"][3:])>.5]
        wrist=any(r["arm"][0]>.02 or r["arm"][1]>.5 for r in states)
        high=all(r["clearance"]>=.05 and r["lever"]<=.1 and r["bilateral_only"] for r in states)
        intervals.append(dict(start=start,print_fraction=str(fraction),changed=optical["changed"],common=optical["common"],
                              print_alarm=fraction>threshold,wrist_alarm=wrist,alarm=fraction>threshold or wrist,
                              fast=fast,all_high_bilateral=high))
    results[name]=intervals
assert set(results)=={f"x_{sign}_offset_{k}" for k in plan["offsets"] for sign in (1,-1)}
print(json.dumps(dict(threshold=str(threshold),intervals=results),indent=2))
