import base64
import hashlib
import io
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image
from scripts.graduation.g1_visibility_vision import measure_frame
from cloud_edge_robot_arm.vision.observations import RGBDObservation

here=Path(__file__).resolve().parent
plan=json.loads((here/"plan.json").read_bytes())
a=json.loads((Path(plan["case"])/"allocation.json").read_bytes())
records=json.loads((here/"capture.public.json").read_bytes())
assert len(records)==len({r["frame"] for r in records})==8
assert len({r["episode"] for r in records})==2
assert records==json.loads((Path(records[0]["file"]).parent/"index.json").read_bytes())
def pose_rate(old,cur,dt):
    a=np.array(old["rotation_object_to_world"])
    b=np.array(cur["rotation_object_to_world"])
    return math.acos(float(np.clip((a@b-1)/2,-1,1)))/dt
pairs=[]
last={}
for k in [3120,3128,3136,3184]:
    group=[r for r in records if r["step"]==k]
    assert [r["branch"] for r in group]==["control","x_-1_0.84"] and group[0]["seed"]==group[1]["seed"]
    rgb=[];depth=[];mask=[];poses=[];rates=[];temporal=[]
    for r in group:
        data=Path(r["file"]).read_bytes()
        assert hashlib.sha256(data).hexdigest()==r["sha256"]
        f=RGBDObservation.model_validate_json(data)
        assert (f.frame_id,f.episode_id)==(r["frame"],r["episode"]) and abs(f.sim_time_s-k/240)<1e-9
        rgb.append(np.asarray(Image.open(io.BytesIO(base64.b64decode(f.rgb_png_base64)))))
        depth.append(np.frombuffer(base64.b64decode(f.depth_float32_base64),"<f4"))
        mask.append(np.frombuffer(f.valid_mask_bytes(),np.uint8).astype(bool))
        m=measure_frame(f,a["geometry"])
        assert m["usable"] and m["selected_id"]==8
        poses.append(np.array(m["by_id"]["8"]["ordered_corners_px"]))
        b=r["branch"]
        if b in last:
            tick,old,old_rgb,old_corners=last[b]
            temporal.append(dict(rgb_changed=int(np.any(rgb[-1]!=old_rgb,axis=2).sum()),
                                 corner_shift_px=float(np.linalg.norm(poses[-1]-old_corners,axis=1).max())))
            rates.append(pose_rate(old,m,(k-tick)/240))
        last[b]=(k,m,rgb[-1],poses[-1])
    delta=np.abs(depth[0][mask[0]&mask[1]].astype(float)-depth[1][mask[0]&mask[1]])
    pairs.append(dict(step=k,rgb_changed=int(np.any(rgb[0]!=rgb[1],axis=2).sum()),
                      mask_changed=int((mask[0]!=mask[1]).sum()),common_valid=len(delta),
                      depth_changed=int(np.count_nonzero(delta)),max_delta_mm=float(delta.max()*1000),
                      max_corner_shift_px=float(np.linalg.norm(poses[0]-poses[1],axis=1).max()),
                      optical_angular_rates=rates,within_branch=temporal,baseline_rmse_mm=group[0]["depth_rmse_mm"]))
print(json.dumps(pairs,indent=2,allow_nan=False))
