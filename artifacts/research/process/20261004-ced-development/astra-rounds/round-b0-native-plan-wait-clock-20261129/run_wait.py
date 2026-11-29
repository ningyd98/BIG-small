"""Measure the actual initial planning clock with one fixed-period development owner."""
import fcntl
import json
import sys
import time
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from OpenGL.GL import GL_RENDERER, glGetString
from cloud_edge_robot_arm.vision import planner as planner_api
from cloud_edge_robot_arm.vision.tracking import OpenCVTargetTracker

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/"round-b0-development-owner-cloud-return-20261126"))
import run_owner as o
o.PLAN_PATH=here/"plan.json"
o.PLAN=o.read(o.PLAN_PATH)
o.check_inputs()
sys.addaudithook(o.forbid_network)
out=Path(o.PLAN["private_output"]+"-registered").resolve()
out.mkdir(exist_ok=False)
reg=o.read(o.SCENE/"registration.json")
prior=o._registered_observation(o.SCENE/"capture/step-0120")
planner,binding,limits=o.role()
period=1.0
from cloud_edge_robot_arm.datasets.rgbd.models import SceneSpec
scene=SceneSpec.model_validate(reg["scene"])
assignment=dict(assignment_id="b0-development-native-plan-wait",group_id=reg["scene"]["group_id"],physics_seed=reg["scene"]["seed"],
    scene_hash=scene.scene_hash,role_bundle_hash=binding.bundle.digest(),period_s=period,stratum_id="STATIC_RTT0",
    network_schedule=None,base_assignment=dict(scene=reg["scene"],perturbation={}))
steps=[]; frames=[]; calls=[]; issued=[]
with o.LOCK.open("rb") as lock, o.PilotWorkerAttempt(planner=planner,binding=binding,assignment=assignment,
        directory=out,runtime_directory=out/"worker-runtime",timeout_s=120) as owner:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    backend=o.MuJoCoPhysicsBackend()
    assert o.hashlib.sha256(owner.model_xml.encode()).hexdigest()==reg["compiled_xml_sha256"]
    backend.initialize(owner.config,model_xml=owner.model_xml)
    backend._sensor_noise_std_m=0
    native_step=backend.step
    native_capture=o.MuJoCoRGBDCamera._capture
    grounding=planner_api.ground_observation
    bind=OpenCVTargetTracker._binding_reason
    def step(*args,**kwargs):
        n=kwargs.get("steps",args[0] if args else 1)
        assert n>0 and backend.total_physics_steps+n<=1320
        steps.append(n)
        return native_step(*args,**kwargs)
    def camera(cam,data,**kwargs):
        assert len(frames)<64
        frames.append(backend.total_physics_steps)
        return native_capture(cam,data,**kwargs)
    def fixture(messages,schema):
        assert not calls
        calls.append(o.FIXTURE_SHA256)
        time.sleep(.125)
        return {"choices":[{"message":{"content":o.FIXTURE.read_text()}}]}
    def measured(request,obs,**kwargs):
        result=grounding(request,obs,**kwargs)
        assert not issued and obs.episode_id!=prior.episode_id
        for k in ("scene_id","camera_to_world","intrinsics","rgb_png_base64","depth_float32_base64","valid_mask_base64","sim_time_s","calibration_version"):
            assert getattr(obs,k)==getattr(prior,k),k
        assert result.evidence["original_pixel_target"]==[167,112] and result.evidence["original_pixel_destination"]==[128,67]
        result.evidence["depth_error_bound_m"]=.0001
        issued.append((obs.observation_id,obs.checksum_sha256,obs.episode_id))
        return result
    def bound(t,obs):
        why=bind(t,obs)
        if not why and t.depth_error_bound_m is not None and (obs.observation_id,obs.checksum_sha256,obs.episode_id) not in issued:
            return "outside_registered_frame"
        return why
    try:
        with ExitStack() as s:
            s.enter_context(patch.object(backend,"step",step))
            s.enter_context(patch.object(o.MuJoCoRGBDCamera,"_capture",camera))
            for n in ("apply_joint_targets","apply_gripper_command","hold_current_joints","inject_fault","emergency_stop"):
                s.enter_context(patch.object(backend,n,side_effect=o.ProbeBoundary("budget: "+n)))
            s.enter_context(patch.object(o.SkillExecutor,"execute_attempt",side_effect=o.ProbeBoundary("budget: skill")))
            s.enter_context(patch.object(owner.planner,"_request_visual",fixture))
            s.enter_context(patch.object(planner_api,"ground_observation",measured))
            s.enter_context(patch.object(OpenCVTargetTracker,"_binding_reason",bound))
            robot=o.MuJoCoSkillRobot(backend)
            capture=s.enter_context(o.MuJoCoCaptureSession(owner.config,backend=backend))
            recorder=s.enter_context(o.VisualRawRecorderV3(backend,capture,o.SkillExecutor(robot=robot,registry=o.SkillRegistry.default()),
                directory=out/"raw_episode_v3",source_root=binding.root,source_hashes=owner.source.source_hashes))
            backend.reset(owner.scenario)
            with recorder.purpose("SETTLE"):
                backend.step(steps=120)
            assert glGetString(GL_RENDERER).decode()==o.read(o.SCENE/"capture/receipt.json")["renderer"]
            runtime=o.runtime_for(owner,backend._episode_id,limits)
            policy=o.ExecutionPolicy(instruction=owner.instruction,model_snapshot_hash=planner.model_snapshot.digest(),
                output_dir=out,timeout_s=owner.remaining_s(),supervision_period_s=period,advance_physics_during_wait=True,
                verification_budget=limits,device_pipeline="OPENCV",role_binding=binding,worker_runtime=runtime,
                raw_recorder=recorder,cancelled=owner.cancelled)
            episode=o._VisualEpisode(planner,robot,capture,policy)
            initial_capture=episode.recapture
            def once(*args,**kwargs):
                if episode.observation is not None:
                    raise o.ProbeBoundary("DEVELOPMENT_NEXT_CAPTURE")
                return initial_capture(*args,**kwargs)
            s.enter_context(patch.object(episode,"recapture",once))
            s.enter_context(patch.object(episode,"prepare_worker_step",side_effect=o.ProbeBoundary("DEVELOPMENT_NEXT_GROUNDING")))
            try:
                with episode.supervision,backend.observe_physics_steps(lambda _: episode.monitor_physics_state()):
                    episode.run_online()
            except Exception as ex:
                terminal=dict(type=type(ex).__name__,reason=str(ex),cause=str(ex.__cause__))
            else:
                raise AssertionError("unexpected successful episode")
            gates=[r for r in episode.records if r["layer"]=="ACTION_EVIDENCE_GATE"]
            routes=[r for r in episode.records if r["layer"]=="WORKER_CANONICAL_VERIFICATION"]
            o.write(out/"clock.json",dict(terminal=terminal,period_s=period,steps=steps,frames=frames,calls=calls,issued=issued,
                final_step=backend.total_physics_steps,mapping=episode.wait_clock.mapping(),gates=gates,routes=routes,
                commands=backend.command_records,adopted=runtime.is_adopted))
            o.mark_failed(owner,terminal["reason"])
    finally:
        backend.shutdown()
