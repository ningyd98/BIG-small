from datetime import UTC,datetime,timedelta
from types import SimpleNamespace as N
from unittest.mock import Mock
import time
import pytest
from scripts.graduation import dynamic_vision as vision,guarded_clock as clock,g1_training_live_session as route
from cloud_edge_robot_arm.simulation.mujoco.skill_robot import MuJoCoSkillRobot
from cloud_edge_robot_arm.edge.runtime.skill_executor import StepExecutionResult
from cloud_edge_robot_arm.research.native_full_horizon_recorder import NativeFullHorizonRecorder
from cloud_edge_robot_arm.contracts import TaskStep

@pytest.mark.parametrize('failure',[None,'PRE','controller'])
def test_native_recorder_shared_session_and_one_original_clock(monkeypatch,failure):
    events=[]
    e=object.__new__(route.g1_complete_worker.ClearanceEpisode)
    backend=N(total_physics_steps=16,command_records=[])
    robot=MuJoCoSkillRobot(backend);prepared=N(measurement_sha256="child",handoff=object());robot._training_approach_context=(object(),prepared)
    frame=N(frame_id="pre",checksum_sha256="sha",captured_at=datetime.now(UTC),episode_id="ep")
    binding=N(digest=lambda:"binding")
    contract=N(task_id="job",plan_version=1,command_seq=1,metadata={"measurement_sha256":"child"})
    step=TaskStep(step_id="two",skill="APPROACH",timeout_ms=8000,expected_duration_ms=8000,retry_limit=0,parameters={"target_pose":dict(x=.4,y=0,z=.045)})
    sole=N(_robot=robot)
    backend._training_slot_meter=N(stop=Mock())
    recorder=N(backend=backend,executor=sole,_action_stack=['span'],_optical_episode=e,current_capture=lambda:"capture",
               current_training_exposure=lambda:(frame,{},time.perf_counter_ns()))
    e.original=object();e.action_clock=None;e.color=e.evidence=None;e.audit=[];e.report={"actions":[{},{"skill":"APPROACH"}]}
    e.backend,e.robot=backend,robot;e.executor=clock.RecordedExecutor(e,sole)
    e.stage_source=lambda:frame;e.active=lambda:None
    def admission(f,phase,c,s,b,*rest):
        events.append(phase);assert f is frame
        if failure=="PRE":raise RuntimeError("original PRE refusal")
        e.pending_dispatch=(f,datetime.now(UTC)+timedelta(seconds=1));e.pending_binding=b.digest()
        e.action_clock=clock.ActionClock(clock.action_identity(c,s),f.episode_id,b.digest(),f.frame_id,f.checksum_sha256,16)
    e.admission=admission
    e.capture=lambda label:events.append(label) or N()
    monkeypatch.setattr(vision,"OpenCVServoFeedback",lambda *a,**k:N(records=[]))
    def execute(**kwargs):
        events.append("executor")
        assert e.action_clock.dispatched and robot._visual_servo_session is not None
        if failure=="controller":raise RuntimeError("original controller refusal")
        return StepExecutionResult("job","two","APPROACH",1,False,None,None,0,datetime.now(UTC))
    sole.execute_attempt=execute
    ex=dict(index=1,binding_sha256="binding",pre_capture="capture",dispatch_step=16)
    live=N(registered_execution=ex,registered_dispatch=None,backend=backend,recorder=recorder,next_index=1,original=e.original)
    monkeypatch.setattr(route,"_owner",lambda *args:live)
    def run():return NativeFullHorizonRecorder._invoke_executor(recorder,contract=contract,step=step,attempt=1,grounding=binding)
    if failure:
        with pytest.raises(RuntimeError,match="original"):run()
    else:
        assert not run().success and e.action_clock.returned==16 and e.action["return_evidence"]["elapsed_steps"]==0
    assert events==(["PRE"] if failure=="PRE" else ["PRE","APPROACH/servo_reference","executor"])
    assert robot._visual_servo_session is None and recorder._optical_dispatch_pre is None
    assert sum(r.get("phase")=="actual_command_records" for r in e.audit)==int(failure!="PRE")

def test_missing_owner_before_physical_dispatch():
    recorder=N(backend=N(_training_slot_meter=N(stop=Mock())),executor=N(_robot=N(_training_approach_context=(None,N(measurement_sha256="child"))),execute_attempt=Mock()))
    with pytest.raises(ValueError,match="owner not attached"):
        NativeFullHorizonRecorder._invoke_executor(recorder,contract=None,step=N(skill=N(value="APPROACH")),attempt=1,grounding=None)
    recorder.executor.execute_attempt.assert_not_called()
    recorder.backend._training_slot_meter.stop.assert_called_once()

def test_default_recorder_delegates_exactly_once():
    recorder=object.__new__(NativeFullHorizonRecorder)
    recorder.executor=N(_robot=N(),execute_attempt=Mock(return_value="ordinary"))
    step=N(skill=N(value="MOVE_ABOVE"))
    assert recorder._invoke_executor(contract="parent",step=step,attempt=1,grounding=object())=="ordinary"
    recorder.executor.execute_attempt.assert_called_once_with(contract="parent",step=step,attempt=1)

@pytest.mark.parametrize("refuse",[True,False])
def test_original_episode_dispatch_and_post_order(monkeypatch,refuse):
    e=object.__new__(vision.Episode);events=[]
    e.backend=N(total_physics_steps=120);e.registered=e.original=object();e.color=e.evidence=None
    e.robot=MuJoCoSkillRobot(e.backend);e.robot.get_state=lambda:None
    e.report={"actions":[{},{"skill":"APPROACH"}]};e.audit=[]
    e.active=lambda:None;e.capture=lambda label:events.append(label) or N()
    step=TaskStep(step_id="two",skill="APPROACH",timeout_ms=8000,expected_duration_ms=8000,retry_limit=0,parameters={"target_pose":dict(x=.4,y=0,z=.045)})
    monkeypatch.setattr(vision,"registered_collection_step_v2",lambda *a,**k:(object(),step,object(),None,None))
    monkeypatch.setattr(vision,"OpenCVServoFeedback",lambda *a,**k:N(records=[]))
    def admit(frame,phase,*rest):
        events.append(phase)
        if refuse:raise RuntimeError("original ordinary PRE")
    e.admission=admit
    def dispatch(**kwargs):
        assert e.robot._visual_servo_session is not None
        events.append("dispatch")
        return StepExecutionResult("job","two","APPROACH",1,True,None,None,0,datetime.now(UTC))
    e.executor=N(execute_attempt=dispatch)
    if refuse:
        with pytest.raises(RuntimeError,match="ordinary PRE"):e.execute(1)
        assert events==["APPROACH/PRE","PRE"]
    else:
        e.execute(1)
        assert events==["APPROACH/PRE","PRE","APPROACH/servo_reference","dispatch","APPROACH/POST","POST"]
        assert e.action["controller_return_step"]==120 and e.action["status"]=="PASS"
    assert e.robot._visual_servo_session is None
