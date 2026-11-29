"""Bind both native attempts and compare rendered arrays to the saved sensor observations."""
import base64
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image

here=Path(__file__).resolve().parent
plan=json.loads((here/"plan.json").read_bytes())
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p,h=None):
    if h:
        assert sha(p)==h,p
    return json.loads(p.read_bytes())
for f,h in plan["inputs"].items():
    assert sha(Path(f))==h
def capture(case):
    raw=case/"instance"
    receipt=read(raw/"receipt.json")
    a=read(case/"allocation.json",receipt["allocation_sha256"])
    acq=read(raw/"acquisition-seal.json",receipt["capture_sha256"])
    idx=read(raw/"pixel-index.json",acq["index_sha256"])
    return raw,receipt,a,idx,read(raw/"run.json",acq["run_sha256"])
def packet(archive,k,role="LIFT/feedback"):
    raw,receipt,a,idx,run=archive
    item,=[f for f in idx["frames"] if f["physics_step"]==k and f["label"]==role]
    data=read(raw/item["file"],item["file_sha256"])
    assert item["frame_id"]==data["frame_id"] and item["checksum_sha256"]==data["checksum_sha256"]
    arrays=[np.array(Image.open(io.BytesIO(base64.b64decode(data["rgb_png_base64"]))).convert("RGB"))]
    for field,dtype in (("depth_float32_base64","<f4"),("valid_mask_base64","uint8")):
        arrays.append(np.frombuffer(base64.b64decode(data[field]),dtype=dtype).reshape(240,320))
    return item,arrays,data["sim_time_s"]
old_case=Path(plan["case"])
old=capture(old_case)
current=capture(old_case.parents[1]/plan["label"]/"cvfix-t01")
assert current[3]["episode"]!=old[3]["episode"]
out=Path(plan["output"])
results=[]
for k in (1776,1784):
    if current[1]["actual_physics_steps"]<k:
        continue
    a,x,clock=packet(old,k)
    b,y,new_clock=packet(current,k)
    assert clock==new_clock
    records=[]
    for archive in sorted(out.glob(f"{k}-*.npz")):
        with np.load(archive,allow_pickle=False) as z:
            assert float(z["time"])==clock
            raw,final=z["raw"],z["final"]
            terminal_match = False
            if k==1784:
                _,terminal,terminal_clock=packet(current,k,"terminal")
                terminal_match=terminal_clock==clock and all(np.array_equal(z[f],v) for f,v in zip(("rgb","final","valid"),terminal,strict=True))
            records.append(dict(matches_terminal=terminal_match,file=archive.name,sha256=sha(archive),matches_saved_rgb=np.array_equal(z["rgb"],y[0]),
                matches_saved_depth=np.array_equal(final,y[1]),matches_saved_mask=np.array_equal(z["valid"],y[2]),
                mismatched_depth_pixels=int(np.count_nonzero(final!=y[1])),
                returned_depth_m=float(raw[120,187]),post_noise_m=float(final[120,187]),
                noise_std_m=float(z["noise_std_m"]),noise_delta_mm=float(1000*(final[120,187]-raw[120,187]))))
    results.append(dict(step=k,prior_frame=a["file_sha256"],new_frame=b["file_sha256"],
        equal_historical_rgb_depth_mask=[np.array_equal(u,v) for u,v in zip(x,y,strict=True)],
        saved_depth_m=float(y[1][120,187]),stages=records))
print(json.dumps(dict(receipt=sha(current[0]/"receipt.json"),build=current[2]["runtime_build_sha256"],
    prior_stop=old[4]["stop"],new_stop=current[4]["stop"],saved_frames=len(current[3]["frames"]),
    steps=current[1]["actual_physics_steps"],camera_requests=read(current[0].parent/"qualification-native-camera.json")["native_camera_requests"],
    safe_stop_steps=current[4]["safe_stop"]["details"]["physics_steps"],frames=results,formal=0,hardware=0,remote=0),indent=2))
