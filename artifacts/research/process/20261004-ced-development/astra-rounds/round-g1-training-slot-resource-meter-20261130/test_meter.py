"""Recording doubles only. No real reset, physics, cameras, jobs or grants."""
from types import SimpleNamespace as NS
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock
import numpy as np
import pytest
from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend
from cloud_edge_robot_arm.simulation.mujoco.camera import MuJoCoRGBDCamera, DepthSource
from cloud_edge_robot_arm.simulation.mujoco.training_slot_meter import TrainingSlotMeter
from cloud_edge_robot_arm.research.native_collection_resources import NativeResources

def make(**limits):
    return TrainingSlotMeter('fit-a',dict(reset=1,physics=12,capture=6,render=8)|limits,lambda: None)

def recording_backend(meter=None):
    b=MuJoCoPhysicsBackend()
    b._mujoco=Mock();b._model=Mock();b._data=Mock()
    if meter:b._training_slot_meter=meter
    return b

def test_actual_physics_leaf_and_ordinary_backend():
    m=make(physics=2);b=recording_backend(m)
    for i in range(2):b._advance_unobserved_physics_step()
    with pytest.raises(RuntimeError,match='exhausted'):b._advance_unobserved_physics_step()
    assert b._mujoco.mj_step.call_count==2 and m.receipt()['used']['physics']==2
    other=recording_backend();other._advance_unobserved_physics_step()
    assert other._mujoco.mj_step.call_count==1

def test_native_primitive_failure_and_no_replay():
    m=make();b=recording_backend(m);b._mujoco.mj_step.side_effect=OSError('recording failure')
    with pytest.raises(OSError):b._advance_unobserved_physics_step()
    with pytest.raises(RuntimeError):b._advance_unobserved_physics_step()
    assert b._mujoco.mj_step.call_count==1 and m.receipt()['used']['physics']==1

def test_reset_failure_debit_and_no_retry():
    m=make();b=recording_backend(m);b._mujoco.mj_resetData.side_effect=OSError('fake reset')
    with pytest.raises(OSError):b.reset(NS(seed=3))
    with pytest.raises(RuntimeError):b.reset(NS(seed=3))
    assert b._mujoco.mj_resetData.call_count==1 and m.receipt()['used']['reset']==1

def test_first_near_eight_and_no_grasp():
    m=make(physics=100)
    m.enter_skill('MOVE_ABOVE');m.enter_skill('APPROACH')
    for t,d in [(0,.018),(8,.015)]:
        m.feedback(t,d)
        for _ in range(8):m.take('physics')
    m.take('capture')   # The eighth post-step can still be recorded.
    with pytest.raises(RuntimeError,match='first training window complete'):m.enter_skill('GRASP')
    with pytest.raises(RuntimeError):m.take('physics')
    assert m.receipt()['used']['physics']==16
    m2=make();m2.enter_skill('MOVE_ABOVE');m2.enter_skill('APPROACH')
    with pytest.raises(RuntimeError,match='outside training prefix'):m2.enter_skill('GRASP')

def test_stale_frame_and_lost_owner():
    m=make();m.enter_skill('MOVE_ABOVE');m.enter_skill('APPROACH');m.feedback(0,.02)
    for _ in range(8):m.take('physics')
    with pytest.raises(RuntimeError,match='feedback'):m.take('physics')
    m=make()
    with ThreadPoolExecutor(1) as pool,pytest.raises(RuntimeError,match='thread'):
        pool.submit(m.take,'capture').result()
    assert not any(m.receipt()['used'].values())
    owner=Mock(side_effect=RuntimeError('lease revoked'))
    m=TrainingSlotMeter('fit-b',m.receipt()['limits'],owner)
    with pytest.raises(RuntimeError,match='lease revoked'):m.take('render')
    assert m.stop_reason=='training ownership lost'

class Renderer:
    def __init__(self):
        self.draws=0;self.depth=False
    def disable_depth_rendering(self):self.depth=False
    def disable_segmentation_rendering(self):pass
    def update_scene(self,*args,**kwargs):pass
    def enable_depth_rendering(self): self.depth=True
    def render(self):
        self.draws+=1
        return np.ones((2,2),dtype=np.float32) if self.depth else np.ones((2,2,3),dtype=np.uint8)

def camera_fixture():
    c=object.__new__(MuJoCoRGBDCamera);c._renderer=Renderer();c._depth_source=DepthSource.DEDICATED
    c._width=c._height=2;c._camera_id=0
    c._model=NS(cam_fovy=[45],vis=NS(map=NS(znear=.01,zfar=10.)),stat=NS(extent=1.))
    d=NS(time=0.,qpos=np.zeros(1),qvel=np.zeros(1),act=np.zeros(1),ctrl=np.zeros(1),
         cam_xpos=np.zeros((1,3)),cam_xmat=np.eye(3).reshape(1,9))
    return c,d

def test_reset_cache_fill_and_explicit_capture_share_slot(monkeypatch):
    from cloud_edge_robot_arm.simulation.mujoco import backend as mod
    c,d=camera_fixture();m=make(capture=1);b=recording_backend(m);b._data=d
    monkeypatch.setattr(mod,'MuJoCoRGBDCamera',lambda *a,**kw:c)
    b._config=NS(render_rgb=True,render_depth=True,camera_width=2,camera_height=2,depth_source=DepthSource.DEDICATED)
    b._scenario=NS(scenario_id='recording')
    b._update_sensor_frame()
    assert c._renderer.draws==2 and m.receipt()['used']['capture']==1
    with pytest.raises(RuntimeError,match='capture'):b.capture_sensor_frame_with_instances()
    assert c._renderer.draws==2 and m.receipt()['used']['render']==2

def test_partial_exposure_and_scope_exit():
    c,d=camera_fixture();m=make(render=1);c._training_slot_meter=m
    with pytest.raises(RuntimeError,match='render'):c.capture(d,rng=None,noise_std_m=0)
    assert m.receipt()['used']==dict(reset=0,physics=0,capture=1,render=1)
    assert c._renderer.draws==1
    with pytest.raises(RuntimeError):c.capture(d,rng=None,noise_std_m=0)
    ordinary,d=camera_fixture();ordinary.capture(d,rng=None,noise_std_m=0)
    assert ordinary._renderer.draws==2

def test_dispatch_fence_before_guard_authorization_and_scope_recovery():
    m=make();m.enter_skill('MOVE_ABOVE');m.enter_skill('APPROACH')
    b=recording_backend(m)
    with pytest.raises(RuntimeError,match='feedback'):b.apply_joint_targets(object())
    assert b.command_records==[]
    with pytest.raises(RuntimeError):m.take('physics')
    normal=NativeResources(None,None,None,'task','plan')
    normal.require_execution_release({})
    issued=NativeResources(None,None,None,'task','plan',{'training_resource_limits':m.receipt()['limits']},Mock())
    with pytest.raises(ValueError,match='prepare-only'):issued.require_execution_release({})

def test_first_gripper_denial_and_settled_hold_does_not_refund():
    from cloud_edge_robot_arm.simulation.models import GripperCommand
    m=make();b=recording_backend(m);m.take('physics')
    with pytest.raises(RuntimeError,match='closure'):b.apply_gripper_command(GripperCommand(open=False))
    assert b.command_records==[] and m.receipt()['used']['physics']==1
    m.stop('later cleanup')
    assert m.stop_reason=='gripper closure outside training prefix'

def test_failed_draw_consumes_attempt():
    c,d=camera_fixture();m=make();c._training_slot_meter=m
    c._renderer.render=Mock(side_effect=OSError('test renderer failure'))
    with pytest.raises(OSError):c.capture(d,rng=None,noise_std_m=0)
    assert m.receipt()['used']['capture']==1 and m.receipt()['used']['render']==1
    with pytest.raises(RuntimeError):c.capture(d,rng=None,noise_std_m=0)
    assert c._renderer.render.call_count==1

def test_original_stop_control_without_another_step_or_image():
    m=make();b=recording_backend(m);m.stop("optical refusal")
    b._data=NS(qpos=np.zeros(9),qfrc_bias=np.zeros(9),ctrl=np.zeros(9),time=0.)
    b._model=NS(actuator_gainprm=np.ones((9,1)),actuator_ctrlrange=np.tile([-2.,2.],(9,1)))
    b._perform_emergency_stop()
    assert [c['type'] for c in b.command_records]==['hold_current_joints','emergency_stop']
    assert not any(m.receipt()['used'].values()) and b._mujoco.mj_step.call_count==0
    assert getattr(b._guard_stop_context,'control_active',False) is False
    with pytest.raises(RuntimeError,match='optical refusal'):b._apply_control()

def test_closed_slot_does_not_lend_limits_or_refund_another():
    a=make();b=TrainingSlotMeter('fit-b',a.receipt()['limits'],lambda:None)
    a.take('reset');a.stop('slot-a complete')
    b.take('reset')
    with pytest.raises(RuntimeError):a.take('capture')
    assert a.receipt()['used']['reset']==b.receipt()['used']['reset']==1
    with pytest.raises(RuntimeError,match='reset'):b.take('reset')
    assert a.receipt()['stop']=='slot-a complete'
