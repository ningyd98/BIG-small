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
from read_dense_payload import SOURCE, bind_fixture, native_marker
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


def score(views,truth):
    output=[]
    for left,right in zip(views,views[1:]):
        if right["step"]-left["step"]!=8:
            continue
        row=compare(left,right)
        fast=any(v>.02 or w>.5 for v,w in (truth[k] for k in range(left["step"],right["step"]+1)))
        output.append(dict(start=left["step"],end=right["step"],optical=row,actual_fast=fast))
        assert compare(left,dict(right,episode="foreign")) is None and compare(left,left) is None
        assert compare(left,dict(right,mask=np.zeros(left["rgb"].shape[:2],bool))) is None
    return output


archive=load(rounds/"round-g1-release-terminal-rebound-20261125/terminal_rebound.py")
design=read(archive.HERE/"plan.json")
seals=read(archive.HERE/"terminal-rebound.public.json")["baselines"]
out={}
group=sys.argv[1]
if group=="fit":
    reader,detector=native_marker(SOURCE)
assert group in {"fit","torsion"}
for case in design["cases"] if group=="fit" else ():
    cid=case["id"]
    folder=Path(design["roots"]["fits"])/cid
    hashes=dict(zip(design["fit_file_order"],case["file_sha256"],strict=True))
    info=read(folder/"sensor-receipt.json",hashes["sensor-receipt.json"])
    idx=read(folder/"rgbd-index.json",hashes["rgbd-index.json"])
    identity,geometry=bind_fixture(folder,info)
    assert identity.episode_id==idx["episode_id"]
    views=[]
    for r in idx["rows"]:
        if (r["skill"],r["phase"])!=("LIFT","DWELL"):
            continue
        blob=(folder/r["file"]).read_bytes()
        assert hashlib.sha256(blob).hexdigest()==r["file_sha256"]
        f=RGBDObservation.model_validate_json(gzip.decompress(blob))
        robot=r["robot"]
        assert f.frame_id==robot["frame_id"] and f.checksum_sha256==robot["checksum_sha256"]
        views.append(view(f,robot["physics_step"],geometry,info["asset_sha256"],identity.episode_id,reader))
    assert len(views)==16
    rp,receipt,tr,rows=archive.load_trace(case,"A")
    assert archive.sha(tr)==seals[cid]["trace_sha256"] and archive.sha(rp)==seals[cid]["receipt_sha256"]
    truth={r["tick"]:(math.hypot(*r["object_qvel"][:3]),math.hypot(*r["object_qvel"][3:])) for r in rows}
    out[cid]=score(views,truth)

if group=="fit":
    print(json.dumps(out,indent=2,allow_nan=False))
    sys.exit(0)
import inspect
assert Path(inspect.getfile(RGBDObservation)).resolve()==(Path(plan["runtime"])/"src/cloud_edge_robot_arm/vision/observations.py").resolve()
alloc=read(Path(plan["case"])/"allocation.json")
records=read(rounds/"round-g1-torsion-shutter-pair-20261129/capture.public.json")
manifest=read(Path(plan["states"]))
from scripts.graduation.g1_visibility_vision import measure_frame as reader
assert Path(inspect.getfile(reader)).resolve()==(Path(plan["runtime"])/"scripts/graduation/g1_visibility_vision.py").resolve()
for b in ("control","x_-1_0.84"):
    views=[]
    for r in records:
        if r["branch"]!=b:
            continue
        f=RGBDObservation.model_validate(read(Path(r["file"]),r["sha256"]))
        assert f.frame_id==r["frame"]
        views.append(view(f,r["step"],alloc["geometry"],alloc["asset_sha256"],r["episode"],reader))
    states=read(Path(manifest["directory"])/(b+".json"),manifest["files"][b])["rows"]
    truth={r["step"]:(math.hypot(*r["object_velocity"][:3]),math.hypot(*r["object_velocity"][3:])) for r in states}
    out[b]=score(views,truth)
print(json.dumps(out,indent=2,allow_nan=False))
