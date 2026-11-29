import base64
import hashlib
import io
import json
import struct
import time
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from cloud_edge_robot_arm.simulation.models import SensorFrame
from cloud_edge_robot_arm.vision.observations import RGBDObservation, current_native_pixels, observation_from_sensor_frame
from scripts.graduation.g1_visibility_vision import measure_frame

def read(p,digest=None):
    data=p.read_bytes()
    assert not digest or hashlib.sha256(data).hexdigest()==digest
    return json.loads(data)
plan=read(Path(__file__).with_name("plan.json"))
case=Path(plan["case"]).parents[1]/plan["old_label"]/"cvfix-t01"
raw=case/"instance"
receipt=read(raw/"receipt.json")
a=read(case/"allocation.json",receipt["allocation_sha256"])
s=read(raw/"acquisition-seal.json",receipt["capture_sha256"])
idx=read(raw/"pixel-index.json",s["index_sha256"])["frames"]
vision=read(raw/"online-vision-seal.json")
assert vision["acquisition_sha256"]==receipt["capture_sha256"]
measurements=read(raw/"online-vision.json",vision["online_vision_sha256"])["frames"]
durations=[[],[]]
matched=0
for i,row in enumerate(idx):
    f=RGBDObservation.model_validate(read(raw/row["file"],row["file_sha256"]))
    data=base64.b64decode(f.rgb_png_base64)
    with Image.open(io.BytesIO(data)) as image:
        rgb=image.tobytes()
    dep=base64.b64decode(f.depth_float32_base64)
    sensor=SensorFrame(**{k:getattr(f,k) for k in ("frame_id","sim_time_s","width","height","intrinsics","camera_to_world","captured_at","scene_id","episode_id","calibration_version")},
                       rgb=rgb,depth=struct.unpack(f"<{f.width*f.height}f",dep),valid_mask=f.valid_mask_bytes())
    obs=observation_from_sensor_frame(sensor,source=f.source,png_compress_level=1)
    assert obs==f and obs.checksum_sha256==row["checksum_sha256"]
    assert current_native_pixels(f,f) is None
    assert current_native_pixels(obs,obs.model_copy(update={"depth_float32_base64":""})) is None
    original,depth=current_native_pixels(obs,RGBDObservation.model_validate(obs.model_dump()))
    assert original==rgb and depth==dep
    assert np.array_equal(cv2.imdecode(np.frombuffer(data,np.uint8),cv2.IMREAD_COLOR)[:,:,::-1],np.frombuffer(original,np.uint8).reshape(f.height,f.width,3))
    results={}
    for mode in ((0,1) if i%2==0 else (1,0)):
        start=time.perf_counter()
        results[mode]=measure_frame(obs,a["geometry"],native_source=obs if mode else None)
        durations[mode].append(time.perf_counter()-start)
    assert results[0]==results[1]
    if f.frame_id in measurements:
        assert results[1]==measurements[f.frame_id]["measurement"]
        matched+=1
print(json.dumps(dict(frames=len(idx),registered_measurements=matched,original_decoder_s=sum(durations[0]),
    reuse_decoder_s=sum(durations[1]),foreign_source="miss",changed_channel="miss"),indent=2))
