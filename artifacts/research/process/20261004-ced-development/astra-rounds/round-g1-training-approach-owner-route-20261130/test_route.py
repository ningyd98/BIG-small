"""Synthetic owner/clock fixtures; real skill leaf, no live application registration or actions."""
from contextlib import contextmanager
from datetime import UTC,datetime,timedelta
import hashlib,json,sys
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
import pytest
from cloud_edge_robot_arm.contracts import Pose
from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend
from cloud_edge_robot_arm.simulation.mujoco.skill_robot import MuJoCoSkillRobot
from cloud_edge_robot_arm.simulation.mujoco.training_slot_meter import TrainingSlotMeter
from scripts.graduation import g1_training_live_session as route
from scripts.graduation.g1_training_verified_owner import _RegisteredOwner

R=Path(__file__).resolve().parent.parent

def test_default_and_move_prefix_are_original(monkeypatch):
    b=MuJoCoPhysicsBackend();robot=MuJoCoSkillRobot(b)
    move=Mock(return_value='normal');monkeypatch.setattr(robot,'_move',move)
    assert robot.approach('object')=='normal' and move.call_args.args[0]=='APPROACH'
    robot._training_approach_context=(None,None)
    assert robot.move_above('object')=='normal' and move.call_args.args[0]=='MOVE_ABOVE'

def setup_fixture(monkeypatch):
    for folder in ('round-g1-training-approach-dispatch-20261130','round-g1-training-visual-reference-update-20261130'):
        monkeypatch.syspath_prepend(str(R/folder))
    import entry_v2
    b=MuJoCoPhysicsBackend();b._episode_id='fixture';b._scenario=NS(seed=90101)
    robot=MuJoCoSkillRobot(b);app=object();logs=[]
    m=TrainingSlotMeter('fit-a',dict(reset=1,physics=30,capture=5,render=10),lambda:logs.append('owner'))
    b._training_slot_meter=m
    entry=Path(entry_v2.__file__).resolve()
    doc=dict(runtime_source_roles=dict(training_entry=entry.name),sources_sha256={entry.name:hashlib.sha256(entry.read_bytes()).hexdigest()},case={'id':'fit-a'})
    handoff=NS(runtime_root=entry.parent,allocation_bytes=json.dumps(doc).encode())
    prepared=NS(handoff=handoff,verify_job=lambda j:logs.append('job'))
    robot._training_approach_context=(app,prepared)
    job=NS(job_id='j',lease_id='l');frame=NS(frame_id='f',checksum_sha256='sha',episode_id='fixture')
    live=NS(backend=b,robot=robot,repository=NS(get_job=lambda id:job),job_id='j',worker=NS(worker_id='w'),executor=object(),
            registered_execution=dict(index=1,dispatch_step=0,binding_sha256='bind',pre_capture=7),registered_dispatch=None,
            recorder=NS(_action_stack=[1],last_captured_frame=NS(observation=frame),current_capture=lambda:7),progress={})
    monkeypatch.setattr(route.collection,'_live',lambda a:live)
    owner=object.__new__(_RegisteredOwner);owner._borrowed=NS(_app=app);owner._prepared=prepared
    owner.current=lambda:NS(job_id='j',lease_id='l',worker_id='w',attempt=1)
    episode=object.__new__(route.g1_complete_worker.ClearanceEpisode)
    episode.owner=owner;episode.executor=NS(executor=live.executor)
    episode.stage_source=lambda:frame;episode.pending_dispatch=(frame,datetime.now(UTC)+timedelta(seconds=30))
    episode.pending_binding='bind';episode.backend=b
    def closure(self):
        def sample(value):return self
        return sample
    robot._visual_servo_session=NS(sample=closure(episode))
    @contextmanager
    def fixture_binding(*args):
        logs.append('fixture bound')
        try:yield robot._visual_servo_session,lambda:None
        finally:logs.append('fixture closed')
    monkeypatch.setattr(route,'bind_approach',fixture_binding)
    def call():
        return robot.approach('object',timeout_ms=10000,resolved_target=Pose(x=.447,y=0,z=.045),tcp_velocity=.15,acceleration=.5)
    return call,robot,episode,live,logs,entry_v2

@pytest.mark.parametrize('bad,reason',[('missing','same-action optical'),('owner','another worker'),('lease','lease fence'),
    ('expiry','expired'),('frame','sources differ'),('span','active collection')])
def test_refusals(monkeypatch,bad,reason):
    call,robot,e,live,logs,_=setup_fixture(monkeypatch)
    if bad=='missing':robot._visual_servo_session=None
    if bad=='owner':e.owner._borrowed._app=object()
    if bad=='lease':e.owner.current=lambda:NS(job_id='j',worker_id='w',lease_id='other',attempt=1)
    if bad=='expiry':e.pending_dispatch=(e.pending_dispatch[0],datetime.now(UTC)-timedelta(seconds=1))
    if bad=='frame':e.pending_binding='different'
    if bad=='span':live.registered_dispatch={'pending':True}
    with pytest.raises(ValueError,match=reason):call()
    assert 'fixture bound' not in logs and reason in live.progress['training_approach_result']['first_stop']

def test_real_v2_type_refusal_on_uninitialized_resource(monkeypatch):
    call,robot,e,live,logs,_=setup_fixture(monkeypatch)
    with pytest.raises(ValueError,match='not registered for physical dispatch'):call()
    assert logs[-2:]==['fixture bound','fixture closed']
    assert robot._backend._model is None
    assert live.progress['training_approach_result']['window']['status']=='NO_FIRST_WINDOW'

def test_recorded_window_stops_without_full_horizon(monkeypatch):
    call,robot,e,live,logs,v2=setup_fixture(monkeypatch)
    m=robot._backend._training_slot_meter
    def fixture_run(backend,*,trace,**kwargs):
        m.enter_skill('MOVE_ABOVE');m.enter_skill('APPROACH');m.feedback(0,.015)
        for n in range(9):
            if n:m.take('physics')
            trace.states.append(dict(episode_id='fixture',physics_step=n,sim_time_s=n/240))
        return NS(success=True,error_code=None)
    monkeypatch.setattr(v2,'run_registered_approach',fixture_run)
    with pytest.raises(RuntimeError,match='bounded training APPROACH returned'):call()
    record=live.progress['training_approach_result']
    assert record['window']['status']=='NINE_ROWS_RECORDED' and not record['execution_admitted']
    assert logs[-1]=='fixture closed'
    with pytest.raises(RuntimeError):m.enter_skill('GRASP')
    trace=NS(states=record['trace']['states'][1:],evidence_errors=[])
    assert route.window_observation(m,trace,'fixture')['status']=='INCOMPLETE'
