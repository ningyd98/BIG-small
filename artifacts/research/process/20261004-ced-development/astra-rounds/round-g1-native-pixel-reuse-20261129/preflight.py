import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

from scripts.graduation.g1_complete_worker import ClearanceEpisode
from cloud_edge_robot_arm.vision.observations import RGBDObservation

def read(p,sha=None):
    data=p.read_bytes()
    assert sha is None or hashlib.sha256(data).hexdigest()==sha
    return json.loads(data)
plan=read(Path(__file__).with_name("plan.json"))
case=Path(plan["case"])
p=case/"instance"
r=read(p/"receipt.json")
seal=read(p/"acquisition-seal.json",r["capture_sha256"])
ep=ClearanceEpisode.__new__(ClearanceEpisode)
ep.alloc=read(case/"allocation.json",r["allocation_sha256"])
ep.geometry=ep.alloc["geometry"]
loc=read(p/"local-clearance-seal.json")
vis=read(p/"online-vision-seal.json")
assert loc["acquisition_seal_sha256"]==vis["acquisition_sha256"]==r["capture_sha256"]
rows=read(p/"local-clearance.json",loc["local_clearance_sha256"])
ep.payload_samples=rows["passive_payload_samples"]
ep.events=rows["rows"]
ep.measurements=read(p/"online-vision.json",vis["online_vision_sha256"])["frames"]
ep.action=read(p/"run.json",seal["run_sha256"])["actions"][3]
wanted={s["frame_id"] for s in ep.payload_samples if s["label"] in ("LIFT/POST","GRASP/POST")}
ep.frames=[(i["physics_step"],i["label"],RGBDObservation.model_validate(read(p/i["file"],i["file_sha256"])))
           for i in read(p/"pixel-index.json",seal["index_sha256"])["frames"] if i["frame_id"] in wanted]
assert len(ep.frames)==2
step=SimpleNamespace(skill=SimpleNamespace(value="LIFT"))
ep.color=SimpleNamespace(facts=lambda *args:{})
def facts(frame):
    return ep.visual_facts(frame,None,"POST",step)
f=ep.frames[-1][2]
positive=facts(f)
assert {k:v["value"] for k,v in positive.items()}=={"object_held":True,"object_lifted":True}
witness=ep.action["development_lift_facts"]
assert not facts(ep.frames[0][2])
ep.color=SimpleNamespace(facts=lambda *args:{"object_held":{"value":False}})
assert facts(f)["object_held"]=={"value":False}
ep.color=SimpleNamespace(facts=lambda *args:{})
ep.events=[r for r in ep.events if r["physics_step"]!=1640]
assert not facts(f)
print(json.dumps(dict(witness=witness,wrong_frame="rejected",missing_feedback="rejected",negative_fact="preserved"),indent=2))
