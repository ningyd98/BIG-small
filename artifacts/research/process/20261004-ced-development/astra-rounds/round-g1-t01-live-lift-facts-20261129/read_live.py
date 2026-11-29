"""Verify the first native outcome independently of whether the new hook was reached."""
import hashlib
import json
from pathlib import Path

def read(p,expected=None):
    blob=p.read_bytes()
    assert expected is None or hashlib.sha256(blob).hexdigest()==expected
    return json.loads(blob)
plan=read(Path(__file__).with_name("plan.json"))
root=Path(plan["case"]).parents[1]/plan["label"]
case=root/"cvfix-t01"
raw=case/"instance"
receipt=read(raw/"receipt.json")
slot=read(case/"allocation.json",receipt["allocation_sha256"])
assert read(case/"attempt.json",receipt["claim_sha256"])["attempt"]==1
seal=read(raw/"acquisition-seal.json",receipt["capture_sha256"])
run=read(raw/"run.json",seal["run_sha256"])
idx=read(raw/"pixel-index.json",seal["index_sha256"])["frames"]
for i in idx:
    frame=read(raw/i["file"],i["file_sha256"])
    assert frame["frame_id"]==i["frame_id"] and frame["checksum_sha256"]==i["checksum_sha256"]
    assert frame["episode_id"]==receipt["physical_reset"]["episode_id"]
a=run["actions"][3]
w=a.get("development_lift_facts")
if w and "applied" in w:
    assert a["post"]["frame_id"]==w["frame_id"] and a["post"]["checksum_sha256"]==w["checksum"]
    end=next(i for i in idx if i["frame_id"]==w["frame_id"])
    begin=next(i for i in idx if i["frame_id"]==w["origin_id"])
    assert begin["physics_step"]==a["dispatch_step"] and end["physics_step"]==a["end_step"]
    vis=read(raw/"online-vision-seal.json")
    assert vis["acquisition_sha256"]==receipt["capture_sha256"]
    marker=read(raw/"online-vision.json",vis["online_vision_sha256"])["frames"][w["frame_id"]]["measurement"]
    assert marker["checksum"]==w["checksum"] and marker["usable"] and marker["episode_id"]==receipt["physical_reset"]["episode_id"]
assert run["safe_stop"]["success"] and not any(x.get("dispatched") for x in run["actions"][4:])
print(json.dumps(dict(generation=slot["runtime_build_sha256"],acquisition=receipt["capture_sha256"],
    reset=receipt["physical_reset"]["episode_id"],steps=receipt["actual_physics_steps"],frames=len(idx),
    camera=read(case/"qualification-native-camera.json"),actions=[(x["skill"],x["status"]) for x in run["actions"]],
    stop=receipt["stop"],controller=a.get("return_evidence"),facts=w,post=a.get("post",{}).get("conditions"),
    safe_stop=run["safe_stop"]["details"],remote=0,hardware=0,formal=0),indent=2))
