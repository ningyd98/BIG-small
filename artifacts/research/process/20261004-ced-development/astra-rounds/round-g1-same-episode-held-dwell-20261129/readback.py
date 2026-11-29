"""Cold read of the sealed optical, actuator and physical acquisition records."""
import gzip
import json
from pathlib import Path

from run import HERE,dense,identity_for,observe,read,sha
from cloud_edge_robot_arm.vision.observations import RGBDObservation

plan=read(HERE/"plan.json")
out=Path(plan["output"])
sealed=read(out/"seal.json")
for name,h in sealed.items():
    assert sha(out/name)==h,name
assert read(out/"registration.json")==dict(plan_sha256=sha(HERE/"plan.json"),driver_sha256=sha(HERE/"run.py"))
measure,_=dense.native_marker(dense.SOURCE)
summary={}
for key,cut in plan["cutoffs"].items():
    case="g1-lift-grid-"+key
    folder=out/case
    source=Path(plan["capture"])/case
    rec=read(folder/"sensor-receipt.json")
    resets=read(folder/"native-resets.json")
    assert [r["phase"] for r in resets]==["BEGIN","END"]
    ep=resets[-1]["episode_id"]
    assert ep==rec["episode_id"] and resets[-1]["error"] is None
    assert rec["termination"]=="registered_feedback_cutoff" and rec["native_emergency_stop"]
    assert rec["physics_steps"]==cut+240 and rec["registration_sha256"]==sha(out/"registration.json")
    identity,g=identity_for(resets[-1]["parameters"]["requested"]["scenario_id"],ep)
    commands=read(folder/"native-commands.json")
    orig=read(source/"native-commands.json")
    physical=read(folder/"offline-physics.json")
    assert not physical["unexpected_step_events"]
    rows=read(folder/"rgbd-index.json")["rows"]
    old=read(source/"rgbd-index.json")["rows"]
    online=iter(read(folder/"online-relations.json"))
    counts={"POST":0,"FEEDBACK":0,"DWELL":0}
    history={}
    max_ms=0
    for i,(row,label) in enumerate(zip(rows,physical["frame_labels"],strict=True)):
        packet=row["robot"]
        t=packet["physics_step"]
        frame=RGBDObservation.model_validate_json(gzip.decompress((folder/row["file"]).read_bytes()))
        assert sha(folder/row["file"])==row["file_sha256"] and frame.episode_id==ep
        assert (label["frame_id"],label["physics_step"],label["checksum_sha256"])==(frame.frame_id,t,frame.checksum_sha256)
        if t<=cut:
            old_frame=RGBDObservation.model_validate_json(gzip.decompress((source/old[i]["file"]).read_bytes()))
            assert old_frame.episode_id!=ep and packet["native_last_command_seq"]==old[i]["robot"]["native_last_command_seq"]
            assert frame.rgb_png_base64==old_frame.rgb_png_base64 and frame.depth_float32_base64==old_frame.depth_float32_base64
            assert frame.valid_mask_base64==old_frame.valid_mask_base64
        if row["phase"]=="PRE":
            continue
        verdict=observe(frame,packet,identity,g,measure,history)
        actual=next(online)
        max_ms=max(max_ms,actual.pop("relation_ms"))
        assert verdict==actual and verdict["relation"]=="held"
        counts[row["phase"]]+=1
        assert packet["previous_native_successful_skill"]=="GRASP"
        assert packet["previous_native_return_step"]==rec["actions"][2]["return_step"]
        assert packet["last_accepted_gripper_open"] is False
        matching={tuple(sorted(p)) for p in label["touching"]}
        assert all(tuple(sorted((s+"_finger_geom","object_geom"))) in matching for s in ("left","right"))
        if t==cut:
            seq=packet["native_last_command_seq"]
        if t>cut:
            assert row["phase"]=="DWELL" and t-cut==8*counts["DWELL"] and packet["native_last_command_seq"]==seq
    assert next(online,None) is None and counts["DWELL"]==30
    trim=lambda c:{k:v for k,v in c.items() if k!="episode_id"}
    assert [trim(c) for c in commands[:seq]]==[trim(c) for c in orig[:seq]]
    assert all(c["physics_step"]==cut+240 for c in commands[seq:])
    assert [c["type"] for c in commands[seq:]]==["hold_current_joints","hold_current_joints","emergency_stop"]
    summary[key]=dict(held=counts,cut=cut,normal_commands=seq,physics_steps=rec["physics_steps"],
                  camera_calls=len(rec["camera_calls"]),max_relation_only_ms=max_ms,
                  scheduled_lift_terminal=rec["actions"][-1]["error"])
print(json.dumps(dict(seal_sha256=sha(out/"seal.json"),cases=summary),sort_keys=True,indent=2))
