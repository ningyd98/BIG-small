"""Enforce current RGB-D clearance on the original grid-04 trajectory and retained drive."""
import fcntl
import json
from pathlib import Path
from scripts.graduation.g1_complete_cv_handoff_optics import directional_error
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

sys.path.insert(0,str(HERE.parent/"round-g1-grid04-native-retained-drive-return-20261129"))
import retained_servo
import transport_reference
from cloud_edge_robot_arm.simulation.mujoco import skill_robot, visual_servo
import numpy as np

class Refused(RuntimeError):
    pass


def driver(base,plan,measure,calib,template):
    def work(b,arm,slot,aim,frames,labels,actions,timeline,module):
        folder=original.OUT/slot["id"]
        identity,g=identity_for(b._scenario.scenario_id,b._episode_id)
        cert=LocalClearance(g,Path(plan["xml"]),template["calibration_directory"],
            calibration_sha256=identity.calibration_sha256,isolated_scene=True,optical_identity=identity)
        owner=SimpleNamespace(backend=b,entry_command=None,report={})
        records=[]
        pending=None
        shot_start=None
        base_pose=None
        goal=None
        closed=None
        captured=b.capture_sensor_frame
        step=b.step
        command=b.apply_joint_targets
        append=module.append_frame
        grasp_target=[a+v for a,v in zip(slot["center_m"],aim,strict=True)]

        reference = None
        class CoastingReference(visual_servo.CartesianMotionReference):
            def __init__(self, backend, start_m, target_m, orientation, **options):
                nonlocal reference
                assert reference is None and abs(target_m[2]-start_m[2]-plan["lift_m"])<1e-12
                super().__init__(backend,start_m,(start_m[0],start_m[1],max(.16,start_m[2]+.10)),orientation,**options)
                self.equilibrium=None
                self.last_prefix_step=plan["trigger"]-self.start_step
                reference=self

            def joint_target(self,elapsed_steps,control_steps):
                if self.equilibrium is not None:
                    return self.equilibrium.copy()
                if elapsed_steps>=self.last_prefix_step:
                    raise Refused("no certified reference transition on original prefix")
                return super().joint_target(elapsed_steps,control_steps)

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
            nonlocal pending,goal,base_pose
            begin=shot_start
            if row["phase"]=="POST" and pending is not None:
                terminal=actions[-1]
                assert terminal["success"] and terminal["skill"]==pending["stage"]==row["skill"]
                assert terminal["return_step"]==pending["step"]==b.total_physics_steps
                assert pending["command_seq"]==b.next_command_sequence-1
                boundary("native_success_return")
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
                current_goal=plan["region_target"] if stage=="MOVE_TO_REGION" else goal
                result=cert.check(im,marker,m,stage,grasp_target if stage=="GRASP" else current_goal,
                                  _DOWNWARD,phase=phase)
            record=dict(step=t,frame_id=im.frame_id,checksum=im.checksum_sha256,stage=stage,phase=phase,
                        command_seq=m["native_last_command_seq"],start_ns=begin,finish_ns=perf_counter_ns(),
                        verdict=legacy.plain(result),boundary_permitted=False)
            records.append(record)
            if phase=="POST":
                if result["relation"]!="held":
                    raise Refused("GRASP/POST "+result["relation"])
                if stage in ("LIFT","MOVE_TO_REGION"):
                    return
                tcp=b.get_tcp_pose()
                goal=[tcp.x,tcp.y,tcp.z+plan["lift_m"]]
                inspect(row | dict(skill="LIFT",phase="PRE"),native,take(),packets,truth)
                return
            if result["status"]!="CLEAR":
                raise Refused(stage+"/"+phase+" "+result["status"]+" "+result["reason"])
            if phase in ("FEEDBACK","DWELL"):
                assert pending is None
                pending=record
            if stage=="LIFT" and phase=="PRE":
                assert result["payload_observation"]["relation"]=="held"
                base_pose=result["payload_observation"]["pose"]
            if stage=="LIFT" and phase in ("FEEDBACK","DWELL"):
                current=result["payload_observation"]["pose"]
                assert base_pose and result["payload_observation"]["relation"]=="held"
                assert current["frame_id"]==im.frame_id and current["checksum_sha256"]==im.checksum_sha256
                lower=current["center_m"][2]-base_pose["center_m"][2]-current["center_error_m"]-base_pose["center_error_m"]
                record["scalar_lower_m"]=lower
                lower=current["center_m"][2]-base_pose["center_m"][2]-sum(
                    float(directional_error(p,[0,0,0],[0,0,1])[0]) for p in (current,base_pose))
                record["rise_lower_m"]=lower
                if reference.equilibrium is None and lower+plan["coast_m"]>.05:
                    if t!=plan["trigger"] or m["native_last_command_seq"]!=324:
                        raise Refused("unmatched optical reference transition")
                    reference.equilibrium=np.array(b.get_joint_command_state().positions_rad)
                    reference.duration_s=(t-reference.start_step)*b._config.physics_dt_s
                    record["reference_hold"]=reference.equilibrium.tolist()
        try:
            cert.carried_surface=CarriedSurface(Path(plan["xml"]))
            with (patch.object(skill_robot,"MuJoCoVisualServoController",retained_servo.MuJoCoVisualServoController),patch.object(retained_servo,"CartesianMotionReference",CoastingReference),patch.object(b,"capture_sensor_frame",take),patch.object(b,"step",guarded_step),
                  patch.object(b,"apply_joint_targets",guarded_command),patch.object(module,"append_frame",inspect)):
                return base(b,arm,slot,aim,frames,labels,actions,timeline,module)
        except Refused as exc:
            closed=str(exc)
            return "isolated_gate_refusal"
        finally:
            write(folder/"actual-gates.json",dict(checks=records,first_refusal=closed))
            cert.close()
    return work


import time
SKILLS=(*original.SKILLS,"MOVE_TO_REGION")
require=original.require
PhysicalLimit=original.PhysicalLimit

def scoped_capture(backend, arm, slot, aim, frames, truth, actions, timeline, legacy):
    from cloud_edge_robot_arm.contracts import Pose
    from cloud_edge_robot_arm.edge.safety.clearance import VerticalClearancePath
    from cloud_edge_robot_arm.simulation.mujoco.visual_servo import VisualServoSession

    feedback, stage, previous = 0, "SETTLE", None
    cap = PLAN["max_lift_feedback_per_case"]
    motion = {
        "tcp_velocity": PLAN["tcp_velocity_m_s"],
        "acceleration": PLAN["tcp_acceleration_m_s2"],
        "timeout_ms": PLAN["motion_timeout_ms"],
    }
    target = Pose(
        **dict(
            zip(
                ("x", "y", "z"),
                (c + o for c, o in zip(slot["center_m"], aim, strict=True)),
                strict=True,
            )
        )
    )
    high_target = Pose(x=target.x, y=target.y, z=max(0.16, target.z + 0.10))

    def guard(snapshot):
        illegal = [legacy.plain(c) for c in backend.get_contacts() if c.illegal]
        if illegal:
            timeline.append({"step": snapshot.physics_step, "stage": stage, "illegal": illegal})
            raise PhysicalLimit("native step detected forbidden contact")
        require(
            snapshot.physics_step < PLAN["exclusive_physics_step_limit_per_case"],
            "registered physics budget exhausted",
        )

    def take(phase):
        accepted = [
            cmd for cmd in backend.command_records if cmd["type"] == "gripper" and cmd["accepted"]
        ]
        last_jaw = accepted[-1] if accepted else {}
        last_stage = previous or {}
        begin = time.monotonic_ns()
        native_frame = backend.capture_sensor_frame()
        exposure = (time.monotonic_ns() - begin) / 1e6
        legacy.append_frame(
            {
                "skill": stage,
                "phase": phase,
                "dwell_tick": None,
                "capture_ms": exposure,
                "terminal_budget_sample": phase == "FEEDBACK" and feedback == cap,
                "last_accepted_gripper_open": last_jaw.get("target_open"),
                "last_accepted_gripper_command_step": last_jaw.get("physics_step"),
                "previous_native_successful_skill": last_stage.get("skill"),
                "previous_native_return_step": last_stage.get("return_step"),
                "previous_native_terminal_step": last_stage.get("end_step"),
            },
            backend,
            native_frame,
            frames,
            truth,
        )
        robot = frames[-1][1]
        require(
            robot["sim_time_s"] == robot["camera_encoder_sim_time_s"],
            "sampled encoder and shutter clock differ",
        )
        if phase == "FEEDBACK":
            require(exposure <= PLAN["maximum_feedback_ms"], "camera alone exceeded feedback cap")

    with backend.observe_physics_steps(guard):
        with backend.sensor_capture_on_demand():
            backend.step(PLAN["settle_steps"])
        for stage in SKILLS:
            start = backend.total_physics_steps
            record = {"skill": stage, "start_step": start}
            actions.append(record)
            session = None
            if stage == "GRASP":
                take("PRE")
                result = arm.grasp("object", timeout_ms=PLAN["grasp_timeout_ms"])
            elif stage == "MOVE_TO_REGION":
                take("PRE")
                region=Pose(x=plan["region_target"][0],y=plan["region_target"][1],z=plan["region_target"][2])
                def transport_feedback(target):
                    take("FEEDBACK")
                    return target
                session=VisualServoSession(transport_feedback)
                with patch.object(retained_servo,"CartesianMotionReference",transport_reference.CartesianMotionReference), arm.visual_servo(session):
                    result=arm.move_to_region("target_region",resolved_target=region,**motion)
            elif stage == "LIFT":
                current = backend.get_tcp_pose()
                vertical = Pose(x=current.x, y=current.y, z=current.z+0.060)
                vertical_guard = VerticalClearancePath(
                    task_id=slot["id"],
                    step_id="LIFT",
                    skill="LIFT",
                    start_m=(current.x, current.y, current.z),
                    target_m=(vertical.x, vertical.y, vertical.z),
                    minimum_height_m=0.08,
                )

                def retain(measured_target):
                    nonlocal feedback
                    require(feedback < cap, "feedback can no longer be sampled after cutoff")
                    feedback += 1
                    take("FEEDBACK")
                    if feedback == cap:
                        raise ValueError(PLAN["halt_marker"])
                    return measured_target

                session = VisualServoSession(retain, vertical_clearance=vertical_guard)
                with arm.visual_servo(session):
                    result = arm.lift(vertical.z - current.z, resolved_target=vertical, **motion)
            else:
                session = VisualServoSession(lambda measured_target: measured_target)
                with arm.visual_servo(session):
                    if stage == "MOVE_ABOVE":
                        result = arm.move_above("object", resolved_target=high_target, **motion)
                    else:
                        result = arm.approach("object", resolved_target=target, **motion)
            now = backend.total_physics_steps
            record.update(
                return_step=now,
                end_step=now,
                success=result.success,
                error=result.error_code,
                details=legacy.plain(result.details),
            )
            if session:
                record.update(
                    feedback_and_ik_ms=[
                        1000 * r["sample_and_ik_s"]
                        for r in session.records
                        if r.get("sample_and_ik_s") is not None
                    ],
                    native_session_terminal=session.terminal_reason,
                )
            if stage == "LIFT":
                if result.success:
                    previous = record
                    take("POST")
                controlled = feedback == cap
                if controlled:
                    require(
                        not result.success
                        and result.error_code == "VISUAL_SERVO_REJECTED"
                        and result.details.get("reason") == PLAN["halt_marker"],
                        "native call chain did not close at the registered cutoff",
                    )
                if not result.success:
                    return "registered_feedback_cutoff" if controlled else "native_lift_return"
                continue
            if stage=="MOVE_TO_REGION":
                if result.success:
                    previous=record
                    take("POST")
                return "native_transport_return"
            if not result.success:
                return "native_prefix_stop"
            previous = record
            if stage == "GRASP":
                take("POST")
    raise PhysicalLimit("native route returned without a recorded terminal condition")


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
    slot,=[s for s in reg["cases"] if s["id"].endswith("-04")]
    camera=original.audit_inputs()
    measure,_=dense.native_marker(dense.SOURCE)
    legacy.cv2.setNumThreads(1)
    original.OUT=Path(plan["output"]).resolve()
    settings=original.PLAN | dict(max_lift_feedback_per_case=420,unlogged_pixel_caps_per_case=30,
                                  exclusive_physics_step_limit_per_case=4601)
    PLAN=settings
    with original.LOCK.open("rb") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        original.OUT.mkdir(exist_ok=False)
        register=original.OUT/"registration.json"
        write(register,dict(plan=sha(HERE/"plan.json"),driver=sha(Path(__file__)),controller=sha(Path(retained_servo.__file__)),transport=sha(HERE/"transport_reference.py")))
        try:
            with (patch.object(original,"PLAN",settings),
                  patch.object(original,"scoped_capture",driver(scoped_capture,plan,measure,calib,template))):
                r=original.acquire_case(slot,Path(plan["xml"]).resolve(),reg["aim_offset_m"],defaults,calib,
                                       sha(register),camera,legacy)
                print(r["termination"],r["physics_steps"],len(r["camera_calls"]))
        finally:
            write(original.OUT/"seal.json",{str(f.relative_to(original.OUT)):sha(f)
                  for f in sorted(original.OUT.rglob("*")) if f.is_file()})
