"""Cold verification of native handoffs, perception, exposure clocks and terminal stop."""
import gzip
import json
from pathlib import Path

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
goal=[x,y,max(.16,z+.1)]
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
            if logged["boundary_permitted"]:
                ms=(logged["next_boundary_ns"]-logged["start_ns"])/1e6
                assert ms<=100 and v["status"]=="CLEAR"
                limits.append(ms)
    finally:
        cert.close()
last=r["checks"][-1]
assert receipt["termination"]=="isolated_gate_refusal" and receipt["native_emergency_stop"]
assert last["phase"]=="DWELL" and last["step"]==receipt["physics_steps"]==2112
assert not last["boundary_permitted"] and last["verdict"]["status"]=="BLOCKED"
assert [c["type"] for c in commands[last["command_seq"]:]]==["hold_current_joints","hold_current_joints","emergency_stop"]
assert all(c["physics_step"]==last["step"] for c in commands[last["command_seq"]:])
old=Path("cache/research/raw/20261129-g1-same-episode-held-dwell-01")
assert sha(old/"seal.json")==p["inputs"][str(old/"seal.json")]
oldfolder=old/case
oldseal=read(old/"seal.json")
def oldread(path):
    assert sha(path)==oldseal[str(path.relative_to(old))]
    return path
oldrow,=[x for x in read(oldread(oldfolder/"rgbd-index.json"))["rows"] if x["phase"]=="DWELL" and x["robot"]["physics_step"]==2112]
oldim=RGBDObservation.model_validate_json(gzip.decompress(oldread(oldfolder/oldrow["file"]).read_bytes()))
assert im.rgb_png_base64==oldim.rgb_png_base64 and im.valid_mask_base64==oldim.valid_mask_base64
assert im.episode_id!=oldim.episode_id
for k in ("camera_joint_positions_rad","camera_finger_positions_m","sim_time_s","native_last_command_seq"):
    assert m[k]==oldrow["robot"][k]
uv=last["verdict"]["depth"]["unmatched_pixels_uv"]
print(json.dumps(dict(seal_sha256=sha(out/"seal.json"),first_refusal=r["first_refusal"],
     actual_exposures=len(receipt["camera_calls"]),steps=last["step"],commands_before_refusal=last["command_seq"],
     feedback_released=len(limits),max_feedback_boundary_ms=max(limits),dwell_offset=last["step"]-2104,
     terminal_gate_ms=(last["finish_ns"]-last["start_ns"])/1e6,unknown_pixels=uv,
     previous_and_current_axial_m=[[float(axial(oldim)[v,u]),float(axial(im)[v,u])] for u,v in uv],
     terminal_relation=last["verdict"]["payload_observation"]["relation"]),indent=2))
