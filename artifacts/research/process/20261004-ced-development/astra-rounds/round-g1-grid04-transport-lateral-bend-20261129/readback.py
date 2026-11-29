"""Cold verification of native handoffs, perception, exposure clocks and terminal stop."""
import gzip
import json
from pathlib import Path
from scripts.graduation.g1_complete_cv_handoff_optics import directional_error

from live import HERE,LocalClearance,CarriedSurface,_DOWNWARD,dense,identity_for,read,sha,legacy
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from scripts.graduation.g1_visibility_trials import device
from scripts.graduation.g1_complete_cv_calibrate import axial

p=read(HERE/"plan.json")
out=Path(p["output"])
for f,h in read(out/"seal.json").items():
    assert sha(out/f)==h,f
assert read(out/"registration.json")==dict(plan=sha(HERE/"plan.json"),driver=sha(HERE/"live.py"),controller=sha(HERE.parent/"round-g1-grid04-native-retained-drive-return-20261129"/"retained_servo.py"),transport=sha(HERE/"transport_reference.py"))
case="g1-lift-grid-04"
folder=out/case
resets=read(folder/"native-resets.json")
receipt=read(folder/"sensor-receipt.json")
r=read(folder/"actual-gates.json")
assert [x["phase"] for x in resets]==["BEGIN","END"] and resets[-1]["episode_id"]==receipt["episode_id"]
identity,g=identity_for(resets[-1]["parameters"]["requested"]["scenario_id"],receipt["episode_id"])
measure,_=dense.native_marker(dense.SOURCE)
idx=read(folder/"rgbd-index.json")["rows"]
labels=read(folder/"offline-physics.json")["frame_labels"]
commands=read(folder/"native-commands.json")
x,y,z=next(row["robot"]["tcp_position_m"] for row in idx if row["skill"]=="LIFT")
goal=[x,y,z+p["lift_m"]]
target=[a+b for a,b in zip(receipt["slot"]["center_m"],receipt["aim_offset_m"],strict=True)]
limits=[]
with device(Path("experiments/results/g1-visibility-pose-repair-20261124")):
    cert=LocalClearance(g,Path(p["xml"]),dense.ROOT/dense.PRIVATE/"calibration-gpu-01",
              calibration_sha256=identity.calibration_sha256,isolated_scene=True,optical_identity=identity)
    try:
        cert.carried_surface=CarriedSurface(Path(p["xml"]))
        for row,lab,logged in zip(idx,labels,r["checks"],strict=True):
            m=row["robot"]
            f=folder/row["file"]
            assert sha(f)==row["file_sha256"]
            im=RGBDObservation.model_validate_json(gzip.decompress(f.read_bytes()))
            assert im.frame_id==logged["frame_id"]==lab["frame_id"]==m["frame_id"]
            assert im.checksum_sha256==logged["checksum"]==lab["checksum_sha256"]
            assert im.sim_time_s==m["camera_encoder_sim_time_s"]==m["sim_time_s"]
            phase=row["phase"]
            stage=row["skill"]
            marker=measure(im,g)
            if phase=="POST":
                v=cert.observe_payload_frame(im,marker,m,stage,phase)
                assert v["relation"]==logged["verdict"]["relation"]=="held"
            else:
                h=m["handoff"]
                assert h["current_step"]==logged["step"]==m["physics_step"]==lab["physics_step"]
                assert h["last_command_seq"]==logged["command_seq"]==m["native_last_command_seq"]
                assert h["prior_end_step"]==h["entry_step"]==m["previous_native_return_step"]
                if phase=="PRE":
                    assert im.frame_id==h["entry_frame_id"] and h["entry_step"]==h["current_step"]
                current_goal=p["region_target"] if stage=="MOVE_TO_REGION" else goal
                v=cert.check(im,marker,m,stage,target if stage=="GRASP" else current_goal,_DOWNWARD,phase=phase)
                a=legacy.plain(v);b=dict(logged["verdict"])
                a.pop("check_ms");b.pop("check_ms")
                assert a==b
                if stage=="LIFT" and phase=="PRE":
                    baseline_pose=v["payload_observation"]["pose"]
                if stage=="LIFT" and phase in ("FEEDBACK","DWELL") and v["status"]=="CLEAR":
                    pose=v["payload_observation"]["pose"]
                    lower=pose["center_m"][2]-baseline_pose["center_m"][2]-pose["center_error_m"]-baseline_pose["center_error_m"]
                    assert lower==logged["scalar_lower_m"]
                    lower=pose["center_m"][2]-baseline_pose["center_m"][2]-sum(
                        float(directional_error(p,[0,0,0],[0,0,1])[0]) for p in (pose,baseline_pose))
                    assert lower==logged["rise_lower_m"]

            if logged["boundary_permitted"]:
                ms=(logged["next_boundary_ns"]-logged["start_ns"])/1e6
                assert ms<=100 and v["status"]=="CLEAR"
                limits.append(ms)
    finally:
        cert.close()
last=r["checks"][-1]
assert receipt["native_emergency_stop"] and receipt["physics_steps"] <= p["limits"]["normal_steps"]
assert len(receipt["camera_calls"]) <= p["limits"]["sensor_exposures"]
termination=receipt["termination"]
assert last["step"]<=receipt["physics_steps"]
tail=commands[last["command_seq"]:]
actions=receipt["actions"]
assert all(a["success"] for a in actions[:-1])
lift=next(a for a in actions if a["skill"]=="LIFT")
if termination=="isolated_gate_refusal":
    assert r["first_refusal"] and last["step"]==receipt["physics_steps"] and not last["boundary_permitted"]
    assert tail and tail[-1]["type"]=="emergency_stop" and all(c["type"] in ("hold_current_joints","emergency_stop") for c in tail)
elif termination=="native_transport_return":
    assert not r["first_refusal"] and actions[-1]["skill"]=="MOVE_TO_REGION"
    if actions[-1]["success"]:
        assert last["phase"]=="POST" and last["verdict"]["relation"]=="held"
elif termination=="native_lift_return":
    assert not r["first_refusal"]
    if actions[-1]["success"]:
        assert last["phase"]=="POST" and last["step"]==actions[-1]["return_step"]
        assert actions[-1]["details"]["contact_hold_s"]>=.5 and actions[-1]["details"]["measured_tcp_lift_m"]>=.05
else:
    raise ValueError(termination)
old=Path(p["old_live"])
key="g1-lift-grid-04/native-commands.json"
assert sha(old/key)==read(old/"seal.json")[key]
registered=read(old/key)
prefix=[c for c in commands if c["type"] in ("joint_target","gripper","hold_current_joints") and c["command_seq"]<=324]
for actual,previous in zip(prefix,registered):
    assert {k:v for k,v in actual.items() if k!="episode_id"}=={k:v for k,v in previous.items() if k!="episode_id"}
transitions=[g for g in r["checks"] if "reference_hold" in g]
if transitions:
    switch,=transitions
    assert len(prefix)==324 and switch["step"]==1960 and switch["command_seq"]==324
    assert switch["reference_hold"]==commands[323]["applied_target_positions_rad"] and switch["rise_lower_m"]+p["coast_m"]>.05
entry=[(row,check) for row,check in zip(idx,r["checks"],strict=True) if row["skill"]=="MOVE_TO_REGION" and row["phase"]=="PRE"]
if entry:
    (row,g),=entry
    h=row["robot"]["handoff"]
    post,=[v for v in r["checks"] if v["stage"]=="LIFT" and v["phase"]=="POST"]
    assert lift["success"] and post["verdict"]["relation"]=="held"
    assert post["step"]==g["step"]==lift["return_step"]==h["prior_end_step"]==2200
    assert post["frame_id"]!=g["frame_id"] and post["command_seq"]==g["command_seq"]==h["entry_command_seq"]==325
    assert h["source_skill"]=="LIFT" and h["destination_skill"]=="MOVE_TO_REGION" and not any(h["entry_native_arm_velocity_rad_s"])
duplicates=[c for c in commands[324:] if c["type"]=="joint_target" and c["physics_step"]<2200]
assert len(duplicates)<=1
if lift.get("success"):
    duplicate,=duplicates
    assert duplicate["applied_target_positions_rad"]==commands[323]["applied_target_positions_rad"]
    assert duplicate["physics_step"]+120==lift["return_step"]
returns=[g for g in r["checks"] if g.get("next_boundary")=="native_success_return"]
if entry:
    terminal,=[g for g in returns if g["stage"]=="LIFT"]
    assert terminal["step"]==lift["return_step"] and terminal["boundary_permitted"] and terminal["command_seq"]==325
lateral=[c for c in commands if c["type"]=="joint_target" and c["command_seq"]>325]
from math import dist
def travel(rows):
    transport=[r["robot"]["tcp_position_m"] for r in rows if r["skill"]=="MOVE_TO_REGION"]
    return None if not transport else dict(horizontal_mm=1000*dist(transport[0][:2],transport[-1][:2]),vertical_mm=1000*(transport[-1][2]-transport[0][2]))
prior=Path(p["prior_transport"]); key="g1-lift-grid-04/rgbd-index.json"
assert sha(prior/key)==read(prior/"seal.json")[key]
old_rows=read(prior/key)["rows"]
cmdkey="g1-lift-grid-04/native-commands.json"
assert sha(prior/cmdkey)==read(prior/"seal.json")[cmdkey]
def prefix_rows(cs):
    return [{k:v for k,v in c.items() if k!="episode_id"} for c in cs if c["physics_step"]<=2256 and c["type"]=="joint_target"]
assert prefix_rows(commands)==prefix_rows(read(prior/cmdkey))
critical = [dict(step=v["step"],phase=v["phase"],status=v["verdict"].get("status",v["verdict"].get("relation")),
                 reason=v["verdict"].get("reason"), pixels=v["verdict"].get("depth",{}).get("unmatched_pixels_uv"),
                 command_seq=v["command_seq"],measured_lower_m=v.get("rise_lower_m")) for v in r["checks"] if v is last or v["step"] in (2240,2248,2256,2368)]
print(json.dumps(dict(seal_sha256=sha(out/"seal.json"),termination=receipt["termination"],
    prefix_matched=len(prefix),reference_switch=[g["step"] for g in transitions],final_duplicate_steps=[c["physics_step"] for c in duplicates],entry=[dict(step=g["step"],status=g["verdict"]["status"],reason=g["verdict"].get("reason"),handoff=g["verdict"].get("short_motion")) for _,g in entry],travel=travel(idx),prior_travel=travel(old_rows),transport_joint_commands=len(lateral),actual_final_step=receipt["physics_steps"],action=actions[-1],first_refusal=r["first_refusal"],critical=critical,final_step=last["step"],final_phase=last["phase"],
    exposures=len(receipt["camera_calls"]),feedback_boundaries=len(limits),
    max_feedback_ms=max(limits,default=None),post_refusal_commands=[c["type"] for c in tail]),indent=2))
