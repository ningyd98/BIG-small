from types import SimpleNamespace as NS
from unittest.mock import Mock
import importlib.util
from pathlib import Path
import pytest
from cloud_edge_robot_arm.research.training_measurement_contract import execute_measurement_step
from cloud_edge_robot_arm.simulation.mujoco.training_slot_meter import TrainingSlotMeter
from cloud_edge_robot_arm.simulation.mujoco.training_stage_budget import RESOURCES,CEILINGS
spec=importlib.util.spec_from_file_location("measurement_inputs",Path(__file__).with_name('read.py'))
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
def scenario(index=0):
    _,rules,h,prepared,contract=next(mod.contracts());step=contract.steps[index]
    limits={k:dict(zip(RESOURCES,v)) for k,v in CEILINGS.items()}
    m=TrainingSlotMeter('fit-a',{k:sum(x[k] for x in limits.values()) for k in RESOURCES},lambda:None);m.bind_stages(limits,120)
    m.enter_stage('settle');m.enter_stage('bootstrap');m.enter_skill('MOVE_ABOVE')
    if index:m.enter_skill('APPROACH')
    m.bind_measurement_action(rules['stages'][index])
    backend=NS(total_physics_steps=120,_training_slot_meter=m)
    calls=[];ids=[];r=NS(allocated_acquisition_ids=ids)
    def run(**kwargs):
        calls.append('controller');backend.total_physics_steps+=736
        return NS(success=True,action_result=object(),task_id=contract.task_id,step_id=step.step_id,skill=step.skill.value,attempt=1)
    r.execute_attempt=run
    r.capture=lambda:(calls.append('capture'),ids.append('terminal'))
    r._write_original=lambda *a:calls.append('persist')
    live=NS(robot=NS(_training_approach_context=(None,prepared)),recorder=r,backend=backend,
            original=NS(digest=lambda:'original'),next_index=index)
    live.executor=NS(_robot=live.robot)
    live.robot._backend=backend
    backend._execution_guard=object()
    backend._execution_guard_closed=False
    backend._step_capture_active=True
    backend._config=NS(physics_dt_s=1/240)
    r.backend,r.executor,r._original=backend,live.executor,live.original
    r.current_capture=lambda:("pre",1,2)
    live.registered_execution=dict(pre_capture=r.current_capture(), dispatch_step=120,
                                   binding_sha256="binding",index=index,original_sha256="original")
    return live,contract,step,calls

def test_native_recorder_returns_immediately_at_recorded_tick():
    live,c,s,calls=scenario()
    receipt=execute_measurement_step(live=live,contract=c,step=s,binding=NS(digest=lambda:"binding"),check_active=lambda:None)
    assert calls==['controller','capture','persist'] and receipt.controller_return_step==receipt.terminal_step==856
    assert receipt.schema_version=='training.measurement.return.v1'

def test_index_and_commitment_fences():
    a,b=list(mod.contracts())
    with pytest.raises(ValueError):a[3].for_measurement(b[2])
    live,c,s,calls=scenario();live.next_index=2
    with pytest.raises(ValueError,match='index'):execute_measurement_step(live=live,contract=c,step=s,binding=NS(digest=lambda:"binding"),check_active=lambda:None)
    assert not calls

def test_real_refusal_is_terminal_no_capture():
    live,c,s,calls=scenario()
    live.recorder.execute_attempt=Mock(side_effect=RuntimeError('original PRE refused'))
    with pytest.raises(RuntimeError,match='original PRE refused'):
        execute_measurement_step(live=live,contract=c,step=s,binding=NS(digest=lambda:"binding"),check_active=lambda:None)
    assert not calls

def test_no_successful_approach_falls_into_grasp():
    live,c,s,calls=scenario(1)
    with pytest.raises(RuntimeError,match='bounded APPROACH returned'):
        execute_measurement_step(live=live,contract=c,step=s,binding=NS(digest=lambda:"binding"),check_active=lambda:None)
    assert calls==['controller'] and live.backend._training_slot_meter.stop_reason

def test_prior_eight_second_outer_guard(monkeypatch):
    from cloud_edge_robot_arm.simulation.mujoco import training_slot_meter as tm
    now=[0];monkeypatch.setattr(tm,'monotonic',lambda:now[0])
    live,c,s,calls=scenario(1);now[0]=8
    with pytest.raises(RuntimeError,match='action deadline'):
        execute_measurement_step(live=live,contract=c,step=s,binding=NS(digest=lambda:"binding"),check_active=lambda:None)
    assert not calls

def test_first_window_cannot_extend_action_past_1920():
    live,c,s,calls=scenario(1);m=live.backend._training_slot_meter
    for t in range(0,1920,8):
        m.feedback(t,.02)
        for _ in range(8):m.take('physics')
    m.feedback(1920,.015)
    with pytest.raises(RuntimeError,match='action physics ceiling'):m.take('physics')

def test_same_pre_and_sampling_owner_required_before_dispatch():
    for changed in ("pre", "guard"):
        live,c,s,calls=scenario()
        if changed=="pre":live.registered_execution["pre_capture"]=("other",1,2)
        else:live.backend._execution_guard_closed=True
        with pytest.raises(RuntimeError):
            execute_measurement_step(live=live,contract=c,step=s,binding=NS(digest=lambda:"binding"),check_active=lambda:None)
        assert calls==[]

def test_deadline_cannot_be_rebound():
    live,c,s,calls=scenario()
    with pytest.raises((RuntimeError,ValueError)):
        live.backend._training_slot_meter.bind_measurement_action(s.metadata["training_measurement"])

@pytest.mark.parametrize("slot_index",[0,1])
def test_normal_builder_selects_child_for_original_worker_compiler(monkeypatch,slot_index,tmp_path):
    from dataclasses import replace
    import json
    from cloud_edge_robot_arm.research import native_collection_grounding as builder
    from cloud_edge_robot_arm.vision import worker_owner
    row,_,_,prepared,expected=list(mod.contracts())[slot_index]
    # Isolated test of the boundary before the original worker signs anything.
    parent=json.loads(prepared.protocol_bytes)
    p=mod.tree.parents[1]/"batches"/"train-supervised-fit"/row["case"]/"allocation.json"
    prepared=replace(prepared,handoff=NS(allocation_path=p,allocation_bytes=p.read_bytes()))
    monkeypatch.setattr(builder,"validate_camera",lambda *_:None)
    captured=[]
    def stop(**fields):
        captured.append(fields["contract"])
        raise LookupError("stop before compiling live source")
    monkeypatch.setattr(worker_owner,"compile_worker_original_plan_v2",stop)
    owner=dict(task_id=expected.task_id,issued_at=expected.issued_at,deadline_at=expected.valid_until,
               plan_id=parent["fixed"]["plan_id"],role_sha256="fixture",lease=NS(identity=lambda **k:k))
    args=dict(assignment={},geometry={},current_owner=owner,source_hashes={},observation=NS(episode_id="fixture"))
    for settings in ({"timeout_basis":"physics_steps"},{"timeout_basis":"physics_steps","measurement_task":prepared}):
        with pytest.raises(LookupError,match="stop before"):builder.build_collection_contract_v2(**args,protocol_settings=settings)
    assert len(captured[0].steps)==8 and captured[1]==expected
    owner["task_id"]="foreign"
    with pytest.raises(ValueError,match="source task differs"):
        builder.build_collection_contract_v2(**args,protocol_settings=settings)
