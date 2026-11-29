"""Read historical and new episodes separately through the unchanged optical relation."""
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import sys

from cloud_edge_robot_arm.vision.observations import RGBDObservation
from scripts.graduation.g1_complete_cv_handoff_optics import rigid_pose
from scripts.graduation.g1_complete_cv_optical_identity import bind_allocation
from scripts.graduation.g1_complete_cv_payload_observation import payload_observation

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"round-g1-continuous-payload-observation-20261125"))
import read_dense_payload as dense


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


plan = read(HERE/"plan.json")
for name,digest in plan["inputs"].items():
    assert sha(Path(name))==digest,name
raw = Path(plan["raw"])
capture = Path(plan["capture"])
oldseal = read(capture/"capture-seal.json")["sealed_sha256"]
newseal = read(raw/"seal.json")
template, = [Path(k) for k in plan["inputs"] if k.endswith("/cvfix-t02/allocation.json")]
measure, detector = dense.native_marker(dense.SOURCE)


def packet(path, expected):
    assert sha(path)==expected
    return RGBDObservation.model_validate_json(gzip.decompress(path.read_bytes()))


def relation(image, robot, identity, geometry, history, skill, phase):
    marker = measure(image,geometry)
    step = robot["physics_step"]
    assert identity.matches(image,marker,geometry,step)
    pose = rigid_pose(image,marker,geometry,identity=identity,physics_step=step)
    result = payload_observation(image,marker,geometry,robot,skill,phase,identity=identity,
                                 physics_step=step,optical=pose,history=history)
    e = result["evidence"]
    return dict(step=step,frame_id=image.frame_id,skill=skill,phase=phase,pose=pose is not None,
                relation=result["relation"],reason=e.get("reason"),
                gaps_m=e.get("actual_inner_face_gaps_m"),pad_gaps_m=e.get("finger_box_gap_m"))


result = {}
for slot,cut in plan["cutoffs"].items():
    case = "g1-lift-grid-"+slot
    source = capture/case
    for name in ("sensor-receipt.json","rgbd-index.json","native-resets.json","native-commands.json"):
        assert sha(source/name)==oldseal[case+"/"+name]
    receipt = read(source/"sensor-receipt.json")
    identity,geometry = dense.bind_fixture(source,receipt)
    history = {}
    prior = []
    for row in read(source/"rgbd-index.json")["rows"]:
        if row["robot"]["physics_step"]>cut:
            break
        robot = row["robot"]
        assert oldseal[case+"/"+row["file"]]==row["file_sha256"]
        image = packet(source/row["file"],row["file_sha256"])
        prior.append(relation(image,robot,identity,geometry,history,row["skill"],row["phase"]))
    assert prior[-1]["step"]==cut and prior[-1]["phase"]=="FEEDBACK"
    without_history=relation(image,robot,identity,geometry,{},"LIFT","FEEDBACK")
    assert without_history["relation"]=="unknown"
    folder = raw/("frames-"+slot)
    assert sha(folder/"reset.json")==newseal[str((folder/"reset.json").relative_to(raw))]
    reset = read(folder/"reset.json")
    assert reset["episode"]!=identity.episode_id and reset["scene"]==identity.scene_id
    # The original allocation template is adapted to the same disclosed fixture scene.
    # Only the independent reset episode changes, as verified by the previous capture seal.
    base=read(template)
    base["case"]["scene_id"]=reset["scene"]
    data=json.dumps(base,sort_keys=True).encode()
    new_id=bind_allocation(data,allocation_sha256=hashlib.sha256(data).hexdigest(),
        generation_sha256=identity.generation_sha256,calibration_sha256=identity.calibration_sha256,
        asset_sha256=identity.asset_sha256,reset_scene_id=reset["scene"],reset_episode_id=reset["episode"])
    fresh=[]
    new_history={}
    for offset in range(0,241,8):
        file=folder/f"{offset:03}.json.gz"
        image=packet(file,newseal[str(file.relative_to(raw))])
        robot=dict(physics_step=cut+offset,sim_time_s=image.sim_time_s,frame_id=image.frame_id,
                   checksum_sha256=image.checksum_sha256)
        fresh.append(relation(image,robot,new_id,geometry,new_history,"LIFT","FEEDBACK"))
    lifts=[r for r in prior if r["skill"]=="LIFT"]
    result[slot]=dict(original=prior,new=fresh,old_lift_counts=dict(Counter(r["relation"] for r in lifts)),
                      first_unknown=next((r["step"] for r in lifts if r["relation"]!="held"),None),
                      new_reasons=dict(Counter(r["reason"] for r in fresh)),new_first=fresh[0]["step"],
                      cut_without_history=without_history["relation"])
print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False))
