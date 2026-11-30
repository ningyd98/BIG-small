"""One excluded local MuJoCo failure, one remote assistance slot, and cold terminal readback."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import time
import uuid
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit

from cloud_edge_robot_arm.contracts import ExecutionCheckpoint, LocalReplanningRequest, LocalReplanningResponse, TaskContract, TaskStep
from cloud_edge_robot_arm.edge.event_mode.controller import EventTriggeredModeController
from cloud_edge_robot_arm.edge.events.models import DetectionContext
from cloud_edge_robot_arm.edge.runtime.demo_contracts import build_pick_place_contract
from cloud_edge_robot_arm.research.sol_molmo_single_episode import _ReadOnlyProfileRepository
from cloud_edge_robot_arm.simulation.mujoco.episode_evaluator import (
    CompletionCriteria, PhysicalSample, _inside_region, evaluate_evidence, sample_physical_observation,
)

ROOT = Path(__file__).resolve().parents[2]
ROUND = ROOT/"artifacts/research/process/20261004-ced-development/astra-rounds"
ALLOCATION = ROUND/"round-proposal-fault-recoverability-20261124/allocation.public.json"
PLAN = ROUND/"round-g3-one-cloud-assist-development-20261130/plan.json"
CLOCK_PLAN = ROUND/"round-g3-assist-shield-clocks-20261130/plan.json"
CRITERIA = CompletionCriteria("object","target_region")


def utc():
    return datetime.now(UTC)


def write(path, value):
    with path.open("x", encoding="utf-8") as f:
        json.dump(value, f, indent=2, allow_nan=False, default=str)
        f.write("\n")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def selected(database, profile_id):
    from cloud_edge_robot_arm.model_control.secret_store import create_secret_store
    repo = _ReadOnlyProfileRepository(database)
    profile = repo.get_profile(profile_id)
    require(repo.get_active_profile_id()==profile_id and profile.enabled and
            profile.provider_kind.value=="OPENAI_COMPATIBLE","inactive or incompatible profile")
    base = profile.base_url.rstrip("/")
    route = profile.chat_completions_path
    require(route in ("/chat/completions","/v1/chat/completions"),"unsupported configured chat path")
    if base.endswith("/v1") and route.startswith("/v1/"):
        route=route[3:]
    url=base+route
    parsed=urlsplit(url)
    require(parsed.scheme=="https" and parsed.hostname and not parsed.username and
            not parsed.password and not parsed.query and not parsed.fragment,"invalid HTTPS origin")
    store=create_secret_store(database)
    # EncryptedFileSecretStore.has_secret decrypts; prepare uses metadata only.
    require(profile.secret_present,"selected profile has no registered secret")
    return profile,store,url


def contract_for(task):
    base=build_pick_place_contract(task_id=task,local_retry_limit=0,valid_ms=120000)
    body=base.model_dump(mode="json")
    body["task_target"].update(object_id="object",target_region_id="target_region")
    body["user_instruction"]="Place the cube into the target region."
    body["steps"]=body["steps"][3:8]
    for step in body["steps"]:
        if "object_id" in step["parameters"]: step["parameters"]["object_id"]="object"
        if "region_id" in step["parameters"]: step["parameters"]["region_id"]="target_region"
        step["retry_limit"]=0
    body["current_step_id"]=body["steps"][0]["step_id"]
    return TaskContract.model_validate(body)


def failure_request(controller, contract, result, state):
    step=contract.steps[0]
    ctx=DetectionContext(task_id=contract.task_id,plan_version=contract.plan_version,
        command_seq=contract.command_seq,step=step,step_result=result,robot_state=state,
        scene_version=contract.scene_version,contract=contract,robot_id="robot-unknown")
    decision=controller.on_step_result(result,ctx,contract)
    messages=[m for m in controller.repository.list_pending_outbox(contract.task_id)
              if m.message_type=="LOCAL_REPLAN_REQUEST"]
    require(decision.event and decision.event.event_type.value=="GRASP_FAILED" and
            len(messages)==1 and messages[0].event_id==decision.event.event_id and
            messages[0].summary_id==decision.summary.summary_id,"no natural grasp-failure outbox")
    request=LocalReplanningRequest.model_validate(messages[0].payload)
    controller.repository.save_execution_checkpoint(ExecutionCheckpoint(
        checkpoint_id="stopped-"+contract.task_id,task_id=contract.task_id,plan_id=request.plan_id,
        plan_version=contract.plan_version,command_seq=contract.command_seq,robot_id=request.robot_id,
        failed_step_id=step.step_id,current_step_id=step.step_id,pending_step_ids=[s.step_id for s in contract.steps],
        step_attempts={step.step_id:1},scene_version=contract.scene_version,robot_state=state.model_dump(mode="json"),
        execution_state="FAILED"))
    return request


def inspect_inputs(args):
    profile,_,url=selected(args.model_control_db,args.profile_id)
    plan=json.loads(PLAN.read_bytes())
    require(all(sha(ROOT/name)==value for name,value in plan["inputs_sha256"].items()),"plan source drift")
    return {"schema":"g3.one-assist.dev.v1","plan_sha256":sha(PLAN),"script_sha256":sha(Path(__file__)),
            "clock_plan_sha256":sha(CLOCK_PLAN),"allocation_sha256":sha(ALLOCATION),"profile_id":args.profile_id,"model":profile.model_name,
            "endpoint_sha256":hashlib.sha256(url.encode()).hexdigest(),"post_cap":1}


class SingleRemote:
    planner_name="selected_profile_one_post"
    def __init__(self,profile,store,url,path):
        self.profile,self.store,self.url,self.path=profile,store,url,path

    def replan(self,request,context):
        import httpx
        require(context is not None and context.checkpoint is not None,"missing source checkpoint")
        facts={"task":"place cube in target region","failed_skill":"GRASP","failure":"NO_GRASP_CONTACT",
               "completed_steps":request.completed_step_ids,"robot_settled":True,
               "scope":request.requested_replan_scope,"failed_step_id":request.failed_step_id,
               "bilateral_contact":False,"current_target_pose_evidence":"unavailable"}
        prompt=("Advise this simulated local arm after its failed grasp. Return a JSON object with outcome "
                "(REPLANNED, MORE_OBSERVATION_REQUIRED or NO_REPLAN_SAFETY_STOP), reason, new_steps. "
                "If evidence is insufficient request observation. For REPLANNED provide registered high-level "
                "TaskStep objects scoped to the failed step, with step_id, skill, parameters, timeout_ms, "
                "expected_duration_ms, preconditions, success_conditions, retry_limit. No invented coordinates. "
                +json.dumps(facts,separators=(",",":")))
        body={"model":self.profile.model_name,"messages":[{"role":"user","content":prompt}],
              "max_completion_tokens":2048,"reasoning_effort":"low"}
        secret=self.store.get_secret(self.profile.profile_id)
        require(bool(secret),"secret unavailable at send")
        write(self.path/"request-reserved.json",{"id":request.request_id,"at":utc(),"body":body})
        with httpx.Client(timeout=45,follow_redirects=False) as client:
            with client.stream("POST",self.url,json=body,headers={"Authorization":"Bearer "+secret}) as resp:
                write(self.path/"wire-status.json",{"status":resp.status_code,"at":utc(),"id":resp.headers.get("x-request-id")})
                resp.raise_for_status()
                raw=bytearray()
                for chunk in resp.iter_bytes():
                    raw.extend(chunk)
                    require(len(raw)<=262144,"response limit")
        reply=json.loads(raw)
        content=reply["choices"][0]["message"]["content"]
        write(self.path/"provider-reply.json",{"id":reply.get("id"),"model":reply.get("model"),"usage":reply.get("usage"),
              "content":content,"sha256":hashlib.sha256(raw).hexdigest(),"at":utc()})
        from cloud_edge_robot_arm.cloud.replanning.adapters import OpenAICompatibleReplannerAdapter
        parsed=OpenAICompatibleReplannerAdapter._extract_json(content)
        outcome=parsed["outcome"]
        require(outcome in {"REPLANNED","MORE_OBSERVATION_REQUIRED","NO_REPLAN_SAFETY_STOP"},"unknown outcome")
        return LocalReplanningResponse(request_id=request.request_id,outcome=outcome,reason=parsed["reason"],
            new_steps=[TaskStep.model_validate(s) for s in parsed.get("new_steps",[])],
            new_plan_version=request.current_plan_version+1,new_command_seq=request.current_command_seq+1,
            planner_name=self.profile.model_name,created_at=utc())


def software_probe():
    from cloud_edge_robot_arm.contracts import RobotState
    from cloud_edge_robot_arm.cloud.replanning.service import LocalReplanningService
    c=contract_for("cpu-probe")
    controller=EventTriggeredModeController()
    controller.initialize_task(c)
    result=SimpleNamespace(success=False,error=None,attempt=1,duration_ms=1)
    request=failure_request(controller,c,result,RobotState(connected=True))
    called=[]
    def replan(req,context):
        called.append(req.request_id)
        return LocalReplanningResponse(request_id=req.request_id,outcome="MORE_OBSERVATION_REQUIRED",
            reason="cpu fixture",new_plan_version=1,new_command_seq=1)
    adapter=SimpleNamespace(replan=replan,planner_name="CPU")
    service=LocalReplanningService(adapter=adapter,repository=controller.repository)
    for _ in range(2):
        service.process(request,c,apply=False,dispatch=False)
    require(called==[request.request_id],"controller source or single-send idempotency failed")
    return {"natural_outbox":True,"calls_to_recording_adapter":1,"remote_posts":0}


def shield_check(shield, contract, step, state, backend, scene_at, telemetry_at,
                 task_start, step_start):
    params = step.parameters
    velocity = float(params.get("tcp_velocity", 0.0))
    context = shield.context_builder.build(
        contract=contract, step=step, robot_state=state,
        scene_version=contract.scene_version, physics_step=backend.total_physics_steps,
        scene_updated_at=scene_at, telemetry_timestamp=telemetry_at, wall_clock_now=utc(),
        task_started_at_mono=task_start, step_started_at_mono=step_start,
        monotonic_now=time.monotonic(), requested_velocity=velocity,
        requested_acceleration=float(params.get("acceleration", 0.0)),
        requested_joint_velocities=[*[abs(v) for v in backend.get_joint_state().velocities],
                                    velocity / 0.3],
    )
    return shield.pre_check(context)


def local_review(reply, capture, robot, contract, path, task_start, request, repo):
    from cloud_edge_robot_arm.cloud.replanning.apply_service import ReplanApplyService
    from cloud_edge_robot_arm.vision.action_evidence import native_action_contract
    from cloud_edge_robot_arm.edge.evidence.conditions import OnlineEvidenceSnapshot
    from cloud_edge_robot_arm.edge.evidence.validator import validate_evidence
    from cloud_edge_robot_arm.edge.safety.shield import SafetyShield

    applied = ReplanApplyService(repository=repo).apply(request=request, response=reply, dispatch=False)
    report = {"provider_outcome": reply.outcome, "apply_status": applied.record.status,
              "apply_reason": applied.record.reason, "completed_repair_actions": 0}
    if reply.outcome in {"REQUEST_MORE_OBSERVATION", "MORE_OBSERVATION_REQUIRED"}:
        require(applied.record.status == "REJECTED", "observation branch unexpectedly activated")
        obs = capture.capture()
        report.update(decision="OBSERVED_AND_HELD", frame=obs.evidence(), observed_at=utc())
    elif reply.outcome == "NO_REPLAN_SAFETY_STOP":
        capture._backend.hold_current_joints()
        report.update(decision="MAINTAINED_STOP")
    elif applied.contract is None:
        report.update(decision="REFUSED_BY_LOCAL_SERVICE", errors=applied.errors)
    else:
        candidate = applied.contract
        step = candidate.steps[len(request.completed_step_ids)]
        step_start = time.monotonic()
        obs = capture.capture()
        state = robot.get_state()
        now = utc()
        context_hash = hashlib.sha256(candidate.model_dump_json().encode()).hexdigest()
        online = OnlineEvidenceSnapshot(obs, state, {}, candidate.plan_version,
                                        candidate.command_seq, context_hash)
        action = native_action_contract(online, candidate, step)
        verdict = validate_evidence(action, now, context_hash, obs.calibration_version or "",
                                    online_evidence=online)
        safety = shield_check(SafetyShield(), candidate, step, state, capture._backend,
                              obs.captured_at, now, task_start, step_start)
        report.update(frame=obs.evidence(), native_status=verdict.status, native_reasons=list(verdict.reasons),
                      shield_decision=safety.decision.value, step_id=step.step_id)
        if verdict.status != "VALID":
            report["decision"] = "REFUSED_BY_NATIVE_EVIDENCE"
        elif not safety.allowed:
            report["decision"] = "REFUSED_BY_SAFETY_SHIELD"
        else:
            # Only an original activation + edge start receipt permits a physical action.
            # The above apply result is preparation only in this maintenance runner.
            report["decision"] = "AWAITING_GUARDED_EDGE_ACTIVATION"
    write(path/"local-review.json", {**report, "at":utc()})


def physical(args,metadata):
    from cloud_edge_robot_arm.cloud.replanning.service import LocalReplanningService
    from cloud_edge_robot_arm.datasets.rgbd.models import SceneSpec
    from cloud_edge_robot_arm.edge.runtime.skill_executor import SkillExecutor
    from cloud_edge_robot_arm.edge.runtime.skill_registry import SkillRegistry
    from cloud_edge_robot_arm.edge.safety.shield import SafetyShield
    from cloud_edge_robot_arm.repositories.event_autonomy.sqlite import SQLiteEventAutonomyRepository
    from cloud_edge_robot_arm.simulation.config import SimulatorConfig
    from cloud_edge_robot_arm.simulation.models import PhysicalFault,PhysicalFaultType
    from cloud_edge_robot_arm.simulation.mujoco.skill_robot import MuJoCoSkillRobot
    from cloud_edge_robot_arm.vision.capture import MuJoCoCaptureSession

    require(args.allow_paid and os.environ.get("MUJOCO_GL")=="egl","explicit payment and EGL required")
    require(args.output.name=="attempt-1" and args.preflight.resolve()==args.output.resolve().parent/"prepare",
            "single sibling attempt required")
    require(json.loads((args.preflight/"preflight.json").read_bytes())==metadata,"preflight drift")
    profile,store,url=selected(args.model_control_db,args.profile_id)
    args.output.mkdir(exist_ok=False)
    path=args.output
    task_start=time.monotonic()
    task="g3-dev-"+uuid.uuid4().hex
    write(path/"identity.json",{"task_id":task,"preflight":metadata,"at":utc()})
    alloc=json.loads(ALLOCATION.read_bytes())
    repo=SQLiteEventAutonomyRepository(path/"event.sqlite")
    controller=EventTriggeredModeController(repository=repo)
    terminal={"task_id":task,"terminal_window_complete":False}
    try:
        with MuJoCoCaptureSession(SimulatorConfig(**alloc["config"])) as capture:
            capture.apply_scene(SceneSpec.model_validate(alloc["source_assignment"]["scene"]))
            backend=capture._backend
            robot=MuJoCoSkillRobot(backend)
            dt=alloc["config"]["physics_dt_s"]
            with (path/"samples.jsonl").open("x") as journal:
                def collect(snapshot):
                    row=asdict(sample_physical_observation(snapshot,CRITERIA))
                    journal.write(json.dumps(row,separators=(",",":"),allow_nan=False)+"\n")
                collect(backend.current_physics_observation())
                with backend.observe_physics_steps(collect):
                    try:
                        backend.step(steps=alloc["settle_steps"])
                        params=dict(alloc["original_fault"]["parameters"],direction_y=1.)
                        backend.inject_fault(PhysicalFault(PhysicalFaultType.TARGET_MOTION,params))
                        for _ in range(math.ceil(params["duration_s"]/dt)+1):
                            if any(e["event"]=="TARGET_MOTION_FINISHED" for e in backend.fault_records): break
                            backend.step(steps=1)
                        require(any(e["event"]=="TARGET_MOTION_FINISHED" for e in backend.fault_records),"fault not finished")
                        contract=contract_for(task)
                        controller.initialize_task(contract)
                        first=contract.steps[0]
                        step_start=time.monotonic()
                        frame=capture.capture()
                        state=robot.get_state()
                        safety=shield_check(SafetyShield(),contract,first,state,backend,frame.captured_at,utc(),task_start,step_start)
                        write(path/"initial-shield.json",{"decision":safety.decision.value,"at":utc(),
                            "all_rules":[asdict(rule) for rule in safety.evaluated_rules]})
                        require(safety.allowed and not safety.limited_parameters,"initial GRASP lacks unmodified safety clearance")
                        result=SkillExecutor(robot=robot,registry=SkillRegistry.default()).execute_attempt(
                            contract=contract,step=first,attempt=1)
                        write(path/"grasp.json",{"success":result.success,"error_code":result.error_code,
                            "step":backend.total_physics_steps,"at":utc(),"action":
                            result.action_result.model_dump(mode="json") if result.action_result else None})
                        require(result.action_result is not None and result.error_code=="NO_GRASP_CONTACT","expected real contact failure absent")
                        backend.hold_current_joints()
                        settled_start=None
                        speeds=[]
                        for _ in range(480):
                            backend.step(steps=1)
                            snapshot=backend.current_physics_observation()
                            speed=max(map(abs,snapshot.joint_velocities_rad_s))
                            speeds.append(speed)
                            state=robot.get_state()
                            require(not state.estop_engaged and not state.collision_detected,"hard stop")
                            if speed<=0.01:
                                if settled_start is None: settled_start=snapshot.sim_time_s
                                if snapshot.sim_time_s-settled_start>=.25: break
                            else: settled_start=None
                        else: raise ValueError("settle window unavailable")
                        write(path/"settled.json",{"start_s":settled_start,"end_s":snapshot.sim_time_s,
                            "at":utc(),"step":snapshot.physics_step,"max_joint_speed_series":speeds})
                        details=result.action_result.details
                        stop_contacts=robot._grasp_contacts()
                        require(result.action_result.success is False and
                                details.get("physical_evidence")=="bilateral_finger_object_contact" and
                                not (details["left_contact_count"]>0 and details["right_contact_count"]>0)
                                and not (stop_contacts["left"]>0 and stop_contacts["right"]>0)
                                and state.holding_object_id is None,"failed grasp and stopped contacts disagree")
                        write(path/"contact-crosscheck.json",{"failed_left":details["left_contact_count"],
                            "failed_right":details["right_contact_count"],"settled":stop_contacts})
                        req=failure_request(controller,contract,result,state)
                        write(path/"outbox-request.json",req.model_dump(mode="json"))
                        require(utc()<contract.valid_until,"contract expired before request")
                        reply=LocalReplanningService(adapter=SingleRemote(profile,store,url,path),repository=repo,
                            max_repair_attempts=0).process(req,contract,apply=False,dispatch=False)
                        write(path/"service-response.json",reply.model_dump(mode="json"))
                        local_review(reply,capture,robot,contract,path,task_start,req,repo)
                    finally:
                        state=robot.get_state()
                        terminal["episode_id"]=backend.current_physics_observation().episode_id
                        if not state.estop_engaged and not state.collision_detected:
                            backend.hold_current_joints()
                            backend.step(steps=math.ceil(CRITERIA.placed_stable_s/dt)+1)
                            terminal["terminal_window_complete"]=True
                        terminal["last_step"]=backend.total_physics_steps
                        write(path/"fault-events.json",backend.fault_records)
                        write(path/"commands.json",backend.command_records)
    except BaseException as exc:
        terminal["error_type"]=type(exc).__name__
        raise
    finally:
        repo.close()
        write(path/"terminal.json",terminal)
        write(path/"manifest.json",{f.name:sha(f) for f in sorted(path.iterdir()) if f.is_file()})


def readback(path):
    manifest=json.loads((path/"manifest.json").read_bytes())
    require(all(Path(k).name==k and sha(path/k)==v for k,v in manifest.items()),"source hash drift")
    terminal=json.loads((path/"terminal.json").read_bytes())
    samples=[]
    for line in (path/"samples.jsonl").read_text().splitlines():
        row=json.loads(line)
        row["self_collision_checked_pairs"]=tuple(tuple(pair) for pair in row["self_collision_checked_pairs"])
        samples.append(PhysicalSample(**row))
    require(samples and all(s.episode_id==terminal.get("episode_id") for s in samples),"episode identity")
    require(samples[-1].physics_step==terminal["last_step"],"terminal step differs")
    outcome=evaluate_evidence(samples,CRITERIA)
    last=samples[-1]
    inside=_inside_region(last)
    window=[s for s in samples if s.sim_time_s>=last.sim_time_s-CRITERIA.placed_stable_s-.005]
    stable=all(_inside_region(s) and s.gripper_open and not (s.left_finger_contact or s.right_finger_contact)
        and abs(s.object_bottom_z_m-s.table_height_m)<=.005 and s.object_linear_speed_m_s<=CRITERIA.max_stable_linear_speed_m_s
        and s.object_angular_speed_rad_s<=CRITERIA.max_stable_angular_speed_rad_s for s in window)
    qualified=terminal["terminal_window_complete"] and outcome.status!="INCOMPLETE" and window[-1].sim_time_s-window[0].sim_time_s>=CRITERIA.placed_stable_s
    return {"task_id":terminal["task_id"],"episode_id":last.episode_id,"samples":len(samples),
        "wire_response_observed":(path/"provider-reply.json").is_file(),"local_review_observed":(path/"local-review.json").is_file(),
        "final_inside_region":inside,"final_placed":stable if qualified else None,"physical_outcome":asdict(outcome),
        "last_physical_sample":asdict(last),"terminal":terminal,"manifest_sha256":sha(path/"manifest.json")}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="mode",required=True)
    for mode in ("prepare","run","readback"):
        p=sub.add_parser(mode)
        p.add_argument("--output",type=Path,required=True)
        if mode in ("prepare","run"):
            p.add_argument("--model-control-db",type=Path,required=True)
            p.add_argument("--profile-id",required=True)
        if mode=="run":
            p.add_argument("--allow-paid",action="store_true")
            p.add_argument("--preflight",type=Path,required=True)
        if mode=="readback": p.add_argument("--attempt",type=Path,required=True)
    args=parser.parse_args()
    if args.mode=="readback":
        write(args.output,readback(args.attempt))
    elif args.mode=="prepare":
        meta=inspect_inputs(args)
        cpu=software_probe()
        args.output.mkdir(parents=True,exist_ok=False)
        write(args.output/"preflight.json",meta)
        write(args.output/"cpu.json",cpu)
    else: physical(args,inspect_inputs(args))


if __name__=="__main__":
    main()
