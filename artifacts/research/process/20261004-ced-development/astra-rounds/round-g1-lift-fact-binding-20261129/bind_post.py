"""Evaluate two development optical facts through the frozen condition evaluator."""
import hashlib
import json
import math
import sys
from datetime import datetime, timedelta
from pathlib import Path

def read(path, digest=None):
    data = path.read_bytes()
    if digest is not None:
        assert hashlib.sha256(data).hexdigest() == digest, path
    return json.loads(data)

plan = read(Path(__file__).with_name("plan.json"))
for name, digest in plan["inputs"].items():
    assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == digest
rt = Path(plan["runtime"]).resolve()
lock = read(rt/"runtime-build.json", rt.parent.name)
for name, digest in lock["runtime_files_sha256"].items():
    assert hashlib.sha256((rt/name).read_bytes()).hexdigest() == digest
sys.path[:0] = [str(rt), str(rt/"src")]
from cloud_edge_robot_arm.contracts import RobotState
from cloud_edge_robot_arm.edge.evidence.conditions import (
    ConditionSpec, OnlineEvidenceSnapshot, evaluate_registered_conditions_v2,
)
from cloud_edge_robot_arm.vision.observations import RGBDObservation

case = Path(plan["case"])
receipt = read(case/"receipt.json")
alloc = read(case.parent/"allocation.json", receipt["allocation_sha256"])
geo = alloc["geometry"]
assert alloc["runtime_build_sha256"] == rt.parent.name
seal = read(case/"acquisition-seal.json", receipt["capture_sha256"])
index = {i["frame_id"]: i for i in read(case/"pixel-index.json", seal["index_sha256"])["frames"]}
post = read(case/"run.json", seal["run_sha256"])["actions"][3]["post"]
audit, = [a for a in read(case/"online-audit.json", seal["audit_sha256"])
          if a.get("phase") == "POST" and a.get("preview",{}).get("destination_observation_id") == post["frame_id"]]
vis = read(case/"online-vision-seal.json")
loc = read(case/"local-clearance-seal.json")
assert vis["acquisition_sha256"] == loc["acquisition_seal_sha256"] == receipt["capture_sha256"]
markers = read(case/"online-vision.json", vis["online_vision_sha256"])["frames"]
clearance = read(case/"local-clearance.json", loc["local_clearance_sha256"])
entry, = [s for s in clearance["passive_payload_samples"] if s["label"] == "GRASP/POST"]
end, = [s for s in clearance["passive_payload_samples"] if s["label"] == "LIFT/POST"]
def frame(sample):
    i = index[sample["frame_id"]]
    f = RGBDObservation.model_validate(read(case/i["file"], i["file_sha256"]))
    assert f.checksum_sha256 == sample["checksum_sha256"] == i["checksum_sha256"]
    assert i["physics_step"] == sample["physics_step"]
    return f

def current_pixel(f, sample, marker):
    pose = sample["evidence"]["pose"]
    if not (f.scene_id == marker["scene_id"] == alloc["case"]["scene_id"]
            and f.episode_id == marker["episode_id"] == receipt["physical_reset"]["episode_id"]
            and f.frame_id == marker["frame_id"] == sample["frame_id"] == pose["frame_id"]
            and f.checksum_sha256 == marker["checksum"] == sample["checksum_sha256"] == pose["checksum_sha256"]
            and f.sim_time_s == marker["sim_time_s"] == sample["robot"]["camera_encoder_sim_time_s"]
            and marker["registration_id"] == geo["registration_id"]
            and marker["asset_sha256"] == alloc["asset_sha256"] and marker["usable"] is True
            and marker["selected_id"] in marker["usable_ids"] and marker["selected_id"] in pose["ids"]):
        raise ValueError("frame or registered identity differs")
    m = marker["by_id"][str(marker["selected_id"])]
    if not m["usable"] or m["marker_id"] != marker["selected_id"]:
        raise ValueError("selected marker unusable")
    cell = next(s for s in m["depth_samples"] if s["valid"])
    x,y = cell["pixel"]
    if not (type(x) is type(y) is int and 0 <= x < f.width and 0 <= y < f.height
            and 0 < cell["optical_z_m"] == f.depth_values()[y*f.width+x]):
        raise ValueError("marker depth differs")
    return [x,y]

def lift_lower(a,b):
    assert all(math.isfinite(v["center_error_m"]) and v["center_error_m"] >= 0 for v in (a,b))
    return b["center_m"][2] - a["center_m"][2] - a["center_error_m"] - b["center_error_m"]

def lift_value(a,b):
    lower = lift_lower(a,b)
    upper = b["center_m"][2] - a["center_m"][2] + a["center_error_m"] + b["center_error_m"]
    if lower >= 0.05:
        return True
    if upper < 0.05:
        return False
    return None

initial, final = frame(entry), frame(end)
assert initial.calibration_version == final.calibration_version
assert initial.scene_id == final.scene_id and initial.episode_id == final.episode_id
assert initial.sim_time_s < final.sim_time_s and final.frame_id == post["frame_id"]
current_pixel(initial, entry, markers[initial.frame_id]["measurement"])
marker = markers[final.frame_id]["measurement"]
pixel = current_pixel(final, end, marker)
feedback = [r for r in clearance["rows"] if (r["skill"],r["phase"]) == ("LIFT","FEEDBACK")]
dwell = [s for s in clearance["passive_payload_samples"] if s["label"].startswith("LIFT/dwell-")]
chain = [(r,r["evidence"]["payload_observation"]) for r in feedback] + [(s,s["evidence"]) for s in dwell]
assert feedback[0]["physics_step"] == entry["physics_step"]
assert dwell[-1]["frame_id"] == end["frame_id"] and dwell[-1]["evidence"] == end["evidence"]
assert all(0 <= b[0]["physics_step"]-a[0]["physics_step"] <= 8 for a,b in zip(chain,chain[1:]))
assert all(e["relation"]=="held" and e["evidence"]["compatible_with_bilateral_holding"] is True
           and e["pose"]["frame_id"]==r["frame_id"] and e["pose"]["checksum_sha256"]==r["checksum_sha256"]
           for r,e in chain)
lower = lift_lower(entry["evidence"]["pose"],end["evidence"]["pose"])
envelope = dict(source="rgbd_estimate", observation_id=final.frame_id,
                target_id=geo["object_id"], identity_confirmed=True, pixel=pixel)
facts = {"object_held":dict(envelope,value=True), "object_lifted":dict(envelope,value=lift_value(entry["evidence"]["pose"],end["evidence"]["pose"]))}
state = RobotState.model_validate(audit["state"])
now = datetime.fromisoformat(audit["preview"]["evaluated_at"])
requirements = [ConditionSpec(**s) for s in audit["requirements"]]
def evaluate(data, robot=state, when=now):
    verdicts = evaluate_registered_conditions_v2(requirements, OnlineEvidenceSnapshot(final,robot,data),
                                                grounding_inputs=None,now=when)
    return {v.condition_name:v.status.value for v in verdicts}
v = evaluate(facts)
assert list(v.values()) == ["PASS","PASS","PASS","PASS","UNKNOWN"]
controls = {}
for k,bad in (("scene",dict(marker,scene_id="other")), ("frame",dict(marker,frame_id=initial.frame_id))):
    try:
        current_pixel(final,end,bad)
    except ValueError:
        controls[k]="rejected"
    else:
        raise AssertionError(k)
from copy import deepcopy
bad=deepcopy(marker)
for cell in bad["by_id"][str(bad["selected_id"])]["depth_samples"]:
    cell["optical_z_m"]=0
try:
    current_pixel(final,end,bad)
except ValueError:
    controls["depth"]="rejected"
else:
    raise AssertionError("depth")
controls["open"]=evaluate(facts,state.model_copy(update={"gripper_open":True,"holding_object_id":None}))["object_held"]
controls["stale"]=evaluate(facts,when=now+timedelta(seconds=10))["object_lifted"]
a=entry["evidence"]["pose"]
small=lift_value(a,a)
controls["small_lift"]=evaluate({**facts,"object_lifted":dict(envelope,value=small)})["object_lifted"]
overlap=dict(a,center_m=[*a["center_m"][:2],a["center_m"][2]+0.05])
controls["overlap"]=evaluate({**facts,"object_lifted":dict(envelope,value=lift_value(a,overlap))})["object_lifted"]
assert controls["overlap"] == "UNKNOWN"
assert [controls[k] for k in ("open","stale","small_lift")] == ["FAIL","UNKNOWN","FAIL"]
print(json.dumps(dict(frame=final.frame_id,pixel=pixel,lower_lift_m=lower,feedback=len(feedback),dwell=len(dwell),
    recorded_conditions=post["conditions"],development_replay=v,negative_controls=controls,dispatches=0),indent=2))
