"""Enforce current RGB-D clearance on the original grid-04 trajectory and retained drive."""
from dataclasses import asdict
import fcntl
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter_ns
from types import SimpleNamespace
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"round-g1-same-episode-held-dwell-20261129"))
from run import original,legacy,dense,identity_for,read,write,sha
from cloud_edge_robot_arm.simulation.mujoco.skill_robot import _DOWNWARD
from scripts.graduation.g1_complete_cv_carried_surface import CarriedSurface
from scripts.graduation.g1_complete_cv_clearance import LocalClearance
from scripts.graduation.g1_complete_worker import ClearanceEpisode

class Refused(RuntimeError):
    pass


def driver(base,plan,measure,calib,template,states):
    def work(b,arm,slot,aim,frames,labels,actions,timeline,module):
        folder=original.OUT/slot["id"]
        identity,g=identity_for(b._scenario.scenario_id,b._episode_id)
        cert=LocalClearance(g,Path(plan["xml"]),template["calibration_directory"],
            calibration_sha256=identity.calibration_sha256,isolated_scene=True,optical_identity=identity)
        owner=SimpleNamespace(backend=b,entry_command=None,report={})
        records=[]
        pending=None
        shot_start=None
        goal=None
        closed=None
        captured=b.capture_sensor_frame
        step=b.step
        command=b.apply_joint_targets
        append=module.append_frame
        grasp_target=[a+v for a,v in zip(slot["center_m"],aim,strict=True)]

        def take():
            nonlocal shot_start
            shot_start=perf_counter_ns()
            return captured()

        def boundary(kind):
            nonlocal pending
            if pending is None:
                return
            ts=perf_counter_ns()
            pending["next_boundary"]=kind
            pending["next_boundary_ns"]=ts
            if ts-pending["start_ns"]>100_000_000:
                raise Refused("feedback deadline before "+kind)
            pending["boundary_permitted"]=True
            pending=None

        def guarded_step(*args,**kwargs):
            boundary("physics")
            return step(*args,**kwargs)

        def guarded_command(*args,**kwargs):
            boundary("joint_target")
            return command(*args,**kwargs)

        def inspect(row,native,sensor,packets,truth):
            nonlocal pending,goal
            begin=shot_start
            im=append(row,native,sensor,packets,truth)
            m=packets[-1][1]
            stage,phase=row["skill"],row["phase"]
            t=m["physics_step"]
            assert begin and im.episode_id==identity.episode_id
            assert m["camera_encoder_sim_time_s"]==im.sim_time_s==b.get_sim_time()
            owner.report["actions"]=[dict(skill=a["skill"],status="PASS" if a.get("success") else "PENDING",
                                          end_step=a.get("end_step")) for a in actions]
            marker=measure(im,g)
            if phase=="POST":
                result=cert.observe_payload_frame(im,marker,m,stage,phase)
            else:
                m["handoff"]=ClearanceEpisode.command_handoff(owner,stage,phase,m,im)
                result=cert.check(im,marker,m,stage,grasp_target if stage=="GRASP" else goal,
                                  _DOWNWARD,phase=phase)
            record=dict(step=t,frame_id=im.frame_id,checksum=im.checksum_sha256,stage=stage,phase=phase,
                        command_seq=m["native_last_command_seq"],start_ns=begin,finish_ns=perf_counter_ns(),
                        verdict=legacy.plain(result),boundary_permitted=False)
            records.append(record)
            if phase=="POST":
                if result["relation"]!="held":
                    raise Refused("GRASP/POST "+result["relation"])
                tcp=b.get_tcp_pose()
                goal=[tcp.x,tcp.y,max(.16,tcp.z+.1)]
                inspect(row | dict(skill="LIFT",phase="PRE"),native,take(),packets,truth)
                return
            if result["status"]!="CLEAR":
                raise Refused(stage+"/"+phase+" "+result["status"]+" "+result["reason"])
            if phase in ("FEEDBACK","DWELL"):
                assert pending is None
                pending=record
            if phase=="FEEDBACK" and t==2104:
                seq=b.next_command_sequence
                for off,expected in enumerate(states):
                    if off:
                        b.step()
                    obs=json.loads(json.dumps(asdict(b.current_physics_observation())))
                    assert all(v==expected[k] for k,v in obs.items() if k!="episode_id"),off
                    assert b.next_command_sequence==seq
                    if off and off%8==0:
                        inspect(row|dict(phase="DWELL",dwell_tick=off),b,take(),packets,truth)
                boundary("registered_terminal")
        try:
            cert.carried_surface=CarriedSurface(Path(plan["xml"]))
            with (patch.object(b,"capture_sensor_frame",take),patch.object(b,"step",guarded_step),
                  patch.object(b,"apply_joint_targets",guarded_command),patch.object(module,"append_frame",inspect)):
                return base(b,arm,slot,aim,frames,labels,actions,timeline,module)
        except Refused as exc:
            closed=str(exc)
            return "isolated_gate_refusal"
        finally:
            write(folder/"actual-gates.json",dict(checks=records,first_refusal=closed))
            cert.close()
    return work


if __name__=="__main__":
    plan=read(HERE/"plan.json")
    assert subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()==plan["baseline"]
    for name,digest in plan["inputs"].items():
        assert sha(Path(name))==digest,name
    for f,h in read(original.RUNTIME/"runtime-build.json")["runtime_files_sha256"].items():
        assert sha(original.RUNTIME/f)==h,f
    cap=Path(plan["capture"])
    for f,h in read(cap/"capture-seal.json")["sealed_sha256"].items():
        assert sha(cap/f)==h,f
    template=read(original.T02/"allocation.json")
    calib=read(original.CV/"calibration-gpu-01/manifest.json")
    reg=read(cap/"registration.json")
    defaults=read(original.T02/"instance/reset-observed.json")[0]["parameters"]["requested"]
    states=[json.loads(line) for line in (Path(plan["mechanical"])/"04/hold.jsonl").read_bytes().splitlines()]
    slot,=[s for s in reg["cases"] if s["id"].endswith("-04")]
    camera=original.audit_inputs()
    measure,_=dense.native_marker(dense.SOURCE)
    legacy.cv2.setNumThreads(1)
    original.OUT=Path(plan["output"]).resolve()
    settings=original.PLAN | dict(max_lift_feedback_per_case=74,unlogged_pixel_caps_per_case=55,
                                  exclusive_physics_step_limit_per_case=2345)
    with original.LOCK.open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        original.OUT.mkdir(exist_ok=False)
        register=original.OUT/"registration.json"
        write(register,dict(plan=sha(HERE/"plan.json"),driver=sha(Path(__file__))))
        try:
            with (patch.object(original,"PLAN",settings),
                  patch.object(original,"scoped_capture",driver(original.scoped_capture,plan,measure,calib,template,states))):
                r=original.acquire_case(slot,Path(plan["xml"]).resolve(),reg["aim_offset_m"],defaults,calib,
                                       sha(register),camera,legacy)
                print(r["termination"],r["physics_steps"],len(r["camera_calls"]))
        finally:
            write(original.OUT/"seal.json",{str(f.relative_to(original.OUT)):sha(f)
                  for f in sorted(original.OUT.rglob("*")) if f.is_file()})
