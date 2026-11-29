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
assert read(out/"registration.json")==dict(plan=sha(HERE/"plan.json"),driver=sha(HERE/"live.py"))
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
                v=cert.check(im,marker,m,stage,target if stage=="GRASP" else goal,_DOWNWARD,phase=phase)
                a=legacy.plain(v);b=dict(logged["verdict"])
                a.pop("check_ms");b.pop("check_ms")
                assert a==b
                if stage=="LIFT" and phase=="PRE":
                    baseline_pose=v["payload_observation"]["pose"]
                if phase in ("FEEDBACK","DWELL") and v["status"]=="CLEAR":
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
assert actions[-1]["skill"]=="LIFT" and all(a["success"] for a in actions[:-1])
if termination=="isolated_gate_refusal":
    assert r["first_refusal"] and last["step"]==receipt["physics_steps"] and not last["boundary_permitted"]
    assert tail and tail[-1]["type"]=="emergency_stop" and all(c["type"] in ("hold_current_joints","emergency_stop") for c in tail)
elif termination=="native_lift_return":
    assert not r["first_refusal"]
    if actions[-1]["success"]:
        assert last["phase"]=="POST" and last["step"]==actions[-1]["return_step"]
        assert actions[-1]["details"]["contact_hold_s"]>=.5 and actions[-1]["details"]["measured_tcp_lift_m"]>=.05
else:
    raise ValueError(termination)
critical = [dict(step=v["step"],phase=v["phase"],status=v["verdict"].get("status",v["verdict"].get("relation")),
                 reason=v["verdict"].get("reason"), pixels=v["verdict"].get("depth",{}).get("unmatched_pixels_uv"),
                 command_seq=v["command_seq"],measured_lower_m=v.get("rise_lower_m")) for v in r["checks"] if v is last]
print(json.dumps(dict(seal_sha256=sha(out/"seal.json"),termination=receipt["termination"],
    action=actions[-1],first_refusal=r["first_refusal"],critical=critical,final_step=last["step"],final_phase=last["phase"],
    exposures=len(receipt["camera_calls"]),feedback_boundaries=len(limits),
    max_feedback_ms=max(limits,default=None),post_refusal_commands=[c["type"] for c in tail]),indent=2))
