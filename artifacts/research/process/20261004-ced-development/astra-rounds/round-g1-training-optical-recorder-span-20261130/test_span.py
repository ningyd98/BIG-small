"""Sealed camera inputs with explicit simulated owner boundaries. No native device calls."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
import time
import pytest
from scripts.graduation import g1_training_live_session as route,dynamic_vision
from cloud_edge_robot_arm.research.native_full_horizon_recorder import NativeFullHorizonRecorder
spec=importlib.util.spec_from_file_location('span_frames',Path(__file__).with_name('read.py'))
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)

@pytest.fixture(scope="module")
def both():return list(mod.inputs())

def test_historical_pixels_and_clock(both):
    a,b=both
    route._same_exposure(*a[:3])
    for frame,robot,row in ((b[0],a[1],a[2]),(a[0],b[1],a[2]),(a[0],a[1],{**a[2],"physics_step":0})):
        with pytest.raises(ValueError):route._same_exposure(frame,robot,row)

def test_borrowed_object_age_and_episode(both):
    frame,robot,row,_=both[0]
    source=Mock(return_value=(frame,robot,time.perf_counter_ns()))
    live=NS(recorder=NS(current_training_exposure=source))
    ep=NS(backend=NS(_episode_id=frame.episode_id,_scenario=NS(scenario_id=frame.scene_id)))
    route._require_recorder_sample(live,ep,row,frame)
    with pytest.raises(ValueError,match="pixel object"):
        route._require_recorder_sample(live,ep,row,frame.model_copy())
    source.return_value=(frame,robot,time.perf_counter_ns()-100_000_000)
    with pytest.raises(ValueError,match="100 ms"):route._require_recorder_sample(live,ep,row)
    ep.backend._episode_id="other"
    with pytest.raises(ValueError,match="episode"):route._require_recorder_sample(live,ep,row)

def test_feedback_single_recorder_acquisition_and_wrong_lease(both,monkeypatch):
    frame=both[0][0]; job=NS(job_id="j",lease_id="l")
    lease=NS(job_id="j",lease_id="l",worker_id="w",attempt=1)
    prepared=NS(handoff=object(),measurement_sha256="measure",verify_job=Mock())
    robot=NS(_training_approach_context=(object(),prepared))
    recorder=NS(_action_stack=[1],capture=Mock(return_value=frame),current_training_exposure=lambda:(frame,None,None))
    live=NS(recorder=recorder,job_id="j",repository=NS(get_job=lambda _:job),worker=NS(worker_id="w"),
            original=NS(contract=NS(metadata={"measurement_sha256":"measure"})),executor=object(),
            registered_execution=dict(index=1,binding_sha256="binding",dispatch_step=0))
    ep=NS(robot=robot,backend=NS(total_physics_steps=0),geometry={},frames=[],pending_binding="binding",original=live.original,
          executor=NS(executor=live.executor),owner=NS(_prepared=prepared,current=lambda:lease),phase="CONTROLLER",
          action_clock=NS(dispatched=True,returned=None,origin=0))
    monkeypatch.setattr(route,"_owner",lambda *_:live)
    monkeypatch.setattr(dynamic_vision,"validate_camera",lambda *_:None)
    assert dynamic_vision.Episode.capture(ep,"APPROACH/feedback") is frame
    lease.job_id="other"
    with pytest.raises(ValueError,match="lease"):dynamic_vision.Episode.capture(ep,"APPROACH/feedback")
    recorder.capture.assert_called_once()
    assert len(ep.frames)==1

def test_original_feedback_bridge_rejects_repeat_and_revokes(both,monkeypatch):
    frame,robot,row,_=both[0]
    row={**row,"skill":"APPROACH","phase":"FEEDBACK","status":"CLEAR","reason":None,"gate_ms":1}
    b=NS(total_physics_steps=row["physics_step"],get_sim_time=lambda:row["sim_time_s"],_training_slot_meter=NS(stop=Mock()))
    e=NS(events=[]);clock=NS(origin=b.total_physics_steps,last_feedback=b.total_physics_steps)
    bridge=route._Feedback(e,None,NS(robot=NS(),backend=b),lambda _:e.events.append(row),clock,{"frame_id":frame.frame_id},None)
    monkeypatch.setattr(bridge,"check",lambda:b)
    with pytest.raises(ValueError,match="replayed"):bridge.sample(None)
    b._training_slot_meter.stop.assert_called_once()
    assert bridge.latest is None

def test_recorder_rejects_replaced_capture_and_allows_original(both):
    import json
    f,robot,row,_=both[0]
    rec=NS(application=NS(check_active=lambda:None),captured_feedback=lambda:{"physics_step":row["physics_step"]},
           last_captured_frame=NS(observation=f),current_capture=lambda:"A",
           _training_optical_sample=(f,"A",123,json.dumps(robot)),backend=NS(_episode_id=f.episode_id,get_sim_time=lambda:f.sim_time_s))
    assert NativeFullHorizonRecorder.current_training_exposure(rec)==(f,robot,123)
    rec.current_capture=lambda:"B"
    with pytest.raises(RuntimeError,match="unavailable"):NativeFullHorizonRecorder.current_training_exposure(rec)

def test_borrowed_pre_never_captures(both,monkeypatch):
    frame=both[0][0];job=NS(job_id="j",lease_id="l")
    prepared=NS(handoff=object(),verify_job=Mock());app=object()
    lease=NS(job_id="j",lease_id="l",worker_id="w",attempt=1)
    rec=NS(current_training_exposure=lambda:(frame,None,None),capture=Mock())
    live=NS(repository=NS(get_job=lambda _:job),job_id="j",original=object(),worker=NS(worker_id="w"),recorder=rec)
    ep=NS(robot=NS(_training_approach_context=(app,prepared)),original=live.original,
          owner=NS(_prepared=prepared,current=lambda:lease))
    monkeypatch.setattr(route,"_owner",lambda *_:live)
    assert route.retained_worker_pre(ep,frame) is frame
    with pytest.raises(ValueError,match="retained optical PRE"):route.retained_worker_pre(ep,frame.model_copy())
    lease.lease_id="other"
    with pytest.raises(ValueError,match="lease"):route.retained_worker_pre(ep,frame)
    rec.capture.assert_not_called()
