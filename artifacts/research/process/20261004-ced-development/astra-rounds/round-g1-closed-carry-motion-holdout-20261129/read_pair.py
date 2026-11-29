import gzip
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

here=Path(__file__).resolve().parent
d=here.parent
j=json.loads((here/"plan-amendment.json").read_bytes())
for p,h in j["inputs"].items():
    assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
sys.path.insert(0,str(d/"round-g1-continuous-payload-observation-20261125"))
from read_dense_payload import SOURCE, RGBDObservation, bind_fixture, native_marker
from scripts.graduation.perception_io import pinned, read

path=d/"round-g1-print-depth-motion-20261129/read_depth.py"
spec=importlib.util.spec_from_file_location("paired_depth",path)
depth=importlib.util.module_from_spec(spec)
spec.loader.exec_module(depth)
plan=read(d/"round-g1-release-terminal-rebound-20261125/plan.json")
case=plan["cases"][0]
folder=Path(plan["roots"]["fits"])/case["id"]
hashes=dict(zip(plan["fit_file_order"],case["file_sha256"],strict=True))
receipt=pinned(folder/"sensor-receipt.json",hashes["sensor-receipt.json"])
identity,geometry=bind_fixture(folder,receipt)
idx=pinned(folder/"rgbd-index.json",hashes["rgbd-index.json"])
step=read(here/"result.public.json")[case["id"]]["first_high_miss"]["tick"]
shots=[r for r in idx["rows"] if r["skill"]=="PLACE" and r["phase"]=="FEEDBACK"]
a,b=next((a,b) for a,b in zip(shots,shots[1:]) if a["robot"]["physics_step"]<=step<b["robot"]["physics_step"])
measure,detector=native_marker(SOURCE)
inputs=[]
for r in (a,b):
    data=(folder/r["file"]).read_bytes()
    assert hashlib.sha256(data).hexdigest()==r["file_sha256"]
    f=RGBDObservation.model_validate_json(gzip.decompress(data))
    robot=r["robot"]
    assert f.frame_id==robot["frame_id"] and f.checksum_sha256==robot["checksum_sha256"]
    assert f.episode_id==identity.episode_id==idx["episode_id"]
    assert abs(f.sim_time_s-robot["physics_step"]/240)<1e-9 and f.sim_time_s==robot["camera_encoder_sim_time_s"]
    m=measure(f,geometry)
    inputs.append(depth.pixels(f.model_dump(),m,f.episode_id,receipt["asset_sha256"],geometry["registration_id"]))
steps=[r["robot"]["physics_step"] for r in (a,b)]
assert steps[1]-steps[0]==8
value=depth.speed(*inputs)
print(json.dumps(dict(steps=steps,detector_sha256=detector,common_pixels=value[0] if value else 0,
                      signed_axial_m_s=value[1] if value else None,
                      alarm=abs(value[1])>.02 if value else None),indent=2))
