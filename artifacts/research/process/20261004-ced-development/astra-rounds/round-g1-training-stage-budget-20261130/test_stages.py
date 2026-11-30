"""No native calls. Exercise the full proposed budget and strict stage failures."""
import json
from pathlib import Path
import pytest
from cloud_edge_robot_arm.simulation.mujoco.training_slot_meter import TrainingSlotMeter, metered
from cloud_edge_robot_arm.simulation.mujoco.training_stage_budget import RESOURCES,CEILINGS

r=Path(__file__).resolve().parent
p=json.loads((r/'plan.json').read_bytes())
def setup(slot="fit-a"):
    rows={k:dict(zip(RESOURCES,v)) for k,v in p['per_slot'].items()}
    total=dict(zip(RESOURCES,p['per_slot_totals']))
    m=TrainingSlotMeter(slot,total,lambda:None);m.bind_stages(rows,120)
    return m

def drain(m,kind,n):
    for _ in range(n):m.take(kind)

@pytest.mark.parametrize('slot',['fit-a','fit-b'])
def test_entire_proposed_allowance(slot):
    m=setup(slot)
    for phase,expected in CEILINGS.items():
        if phase=='exit':break
        if phase in ('settle','bootstrap'):m.enter_stage(phase)
        if phase in ('move_above','approach'):m.enter_skill(phase.upper())
        if phase=='window':m.feedback(m._counts['physics'],.015)
        for i in range(expected[1]):
            if phase=='approach' and i%8==0:m.feedback(m._counts['physics'],.016)
            m.take('physics')
        for key,n in zip(('reset','capture','render'),(expected[0],expected[2],expected[3])):drain(m,key,n)
    m.stop('completed')
    assert m.receipt()['used']==dict(zip(RESOURCES,p['per_slot_totals']))
    assert m.receipt()['stages']=={k:dict(zip(RESOURCES,v)) for k,v in p['per_slot'].items()}
    for k in RESOURCES:
        with pytest.raises(RuntimeError):m.take(k)

@pytest.mark.parametrize('kind',['reset','capture','render','physics'])
def test_reset_cannot_borrow(kind):
    m=setup();drain(m,kind,CEILINGS['reset'][RESOURCES.index(kind)])
    with pytest.raises(RuntimeError):m.take(kind)
    assert not any(m.receipt()['stages']['window'].values())

def test_prefix_exhaustion_cannot_take_window_steps():
    m=setup();m.enter_stage('settle');drain(m,'physics',120)
    with pytest.raises(RuntimeError,match='settle/physics'):m.take('physics')
    assert m.receipt()['stages']['window']['physics']==0

def test_wrong_order_first_failure():
    m=setup()
    with pytest.raises(RuntimeError,match='order'):m.enter_skill('MOVE_ABOVE')
    with pytest.raises(RuntimeError):m.enter_stage('settle')

def test_wall_deadline_after_persistent_charge(monkeypatch):
    from cloud_edge_robot_arm.simulation.mujoco import training_slot_meter as mod
    now=[0];monkeypatch.setattr(mod,'monotonic',lambda:now[0]);m=setup()
    class Journal:
        def append(self,*a,**kw):now[0]=121
        def close(self):pass
    m._journal=Journal();calls=[]
    class Recorder:
        _training_slot_meter=m
        @metered('capture')
        def run(self):calls.append(True)
    with pytest.raises(RuntimeError,match='deadline'):Recorder().run()
    assert m.receipt()['used']['capture']==1 and not calls

def test_wall_deadline_after_slow_return(monkeypatch):
    from cloud_edge_robot_arm.simulation.mujoco import training_slot_meter as mod
    now=[0];monkeypatch.setattr(mod,'monotonic',lambda:now[0]);m=setup()
    class Recorder:
        _training_slot_meter=m
        @metered('capture')
        def run(self):now[0]=121
    with pytest.raises(RuntimeError,match='deadline'):Recorder().run()
    assert m.receipt()['used']['capture']==1

def test_recording_camera_draw_formula(monkeypatch):
    import importlib.util
    from types import SimpleNamespace as NS
    import numpy as np
    from cloud_edge_robot_arm.simulation.mujoco import camera
    source=r.parent/'round-g1-training-slot-resource-meter-20261130'/'test_meter.py'
    spec=importlib.util.spec_from_file_location('recording_fixtures',source)
    fixture=importlib.util.module_from_spec(spec);spec.loader.exec_module(fixture)
    m=setup();m.enter_stage('settle')
    c,d=fixture.camera_fixture();c._training_slot_meter=m;c._mujoco=NS(mjtObj=NS(mjOBJ_GEOM=5))
    original=c._renderer.render
    def draw():
        if getattr(c._renderer,'segment',False):
            c._renderer.draws+=1
            return np.zeros((2,2,2),dtype=np.int32)
        return original()
    c._renderer.render=draw
    c._renderer.enable_segmentation_rendering=lambda:setattr(c._renderer,'segment',True)
    c._renderer.disable_segmentation_rendering=lambda:setattr(c._renderer,'segment',False)
    for depth_source in (camera.DepthSource.DEDICATED,camera.DepthSource.COLOR_BUFFER):
        c._depth_source=depth_source
        monkeypatch.setattr(camera,'read_color_depth',lambda *args:np.ones((2,2),dtype=float))
        c.capture(d,rng=None,noise_std_m=0)
        c.capture_with_instances(d,rng=None,noise_std_m=0)
    assert c._renderer.draws==2+3+1+2
    assert m.receipt()['stages']['settle']==dict(reset=0,physics=0,capture=4,render=8)
