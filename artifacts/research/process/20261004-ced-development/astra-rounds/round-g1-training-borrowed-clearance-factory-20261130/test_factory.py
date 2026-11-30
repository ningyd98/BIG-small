from types import SimpleNamespace as Obj
from unittest.mock import Mock
import hashlib,json
from pathlib import Path
import pytest
from scripts.graduation.g1_training_clearance_factory import adopt_registered_handoff,finish_move_above,clearance_sources
from cloud_edge_robot_arm.research.training_measurement_contract import MeasurementReturn
tree=Path("experiments/results/g1-training-single-runtime-20261130/builds/511b159c390e5592383ee56575ae6c8e8841934f6c488c6654464275046d215b/runtime-source")
def test_real_unissued_sources():
    for slot in ("fit-a","fit-b"):
        f=tree/"training/issuance/batches/train-supervised-fit"/slot/"allocation.json"
        data=f.read_bytes()
        with pytest.raises(ValueError,match="does not bind actual runtime"):
            clearance_sources(tree,data,hashlib.sha256(data).hexdigest())
        with pytest.raises(ValueError,match="bytes differ"):clearance_sources(tree,data,"0"*64)

def fixture():
    def frame(name,t):return Obj(episode_id="test",scene_id="scene",frame_id=name,sim_time_s=t/240)
    boot,handoff,post=frame("boot",120),frame("handoff",120),frame("post",856)
    identity=Obj(episode_id="test",scene_id="scene",allocation_sha256="alloc",calibration_sha256="cal")
    cert=Obj(optical_identity=identity)
    e=Obj(current=(120,boot),certificate=cert,_borrowed_certificate=(cert,identity),alloc_sha="alloc",calibration_hash="cal",
          events=[dict(frame_id="boot",phase="STATIC_SELECTION",status="CLEAR")],clock_starts={},frames=[],last_handoff=None)
    recorder=Obj(current_training_exposure=Mock(return_value=(handoff,None,1)),current_capture=lambda:("post-id",))
    live=Obj(backend=Obj(total_physics_steps=120),recorder=recorder,tracker=Obj(_reference=handoff),registered_tracker=object(),grounding_evidence={})
    return e,live,handoff,post

def test_same_certificate_and_real_return_to_next_pre():
    e,live,handoff,post=fixture();adopt_registered_handoff(e,live,handoff)
    assert e.current==(120,handoff) and e.color is live.tracker and e.registered is live.registered_tracker
    r=MeasurementReturn("child","original","step","s","MOVE_ABOVE",120,856,856,"post-id")
    live.recorder.current_training_exposure.return_value=(post,None,2)
    live.backend.total_physics_steps=856;live.next_index=0;live.completed=[];live.registered_execution={"receipt":r}
    e.action_clock=Obj(returned=856,episode="test",binding="b",dispatched=True)
    e.action={"return_evidence":{"success":True}};e.record_role=Mock();e.admission=Mock();e.measurement_started=1
    binding=Obj(digest=lambda:"b");s=Obj(skill=Obj(value="MOVE_ABOVE"))
    live.backend.total_physics_steps=855
    with pytest.raises(ValueError,match="MOVE_ABOVE return"):finish_move_above(e,live,None,s,binding,r)
    live.backend.total_physics_steps=856
    e.admission.side_effect=ValueError("original post refused")
    with pytest.raises(ValueError,match="post refused"):finish_move_above(e,live,None,s,binding,r)
    assert e.action.get("status")!="PASS" and e.action_clock.returned==856
    # Independent valid fixture state here tests POST success, not a deployed retry.
    e.admission.side_effect=None
    finish_move_above(e,live,None,s,binding,r)
    assert e.current==(856,post) and e.action["end_step"]==856 and e.action_clock is None
    assert e.action["status"]=="PASS" and e.certificate is e._borrowed_certificate[0]

@pytest.mark.parametrize("change",["certificate","scene","clock","prior"])
def test_no_foreign_or_unobserved_handoff(change):
    e,live,f,_=fixture()
    if change=="certificate":e.certificate=Obj(optical_identity=e.certificate.optical_identity)
    if change=="scene":f.scene_id="other"
    if change=="clock":live.backend.total_physics_steps+=1
    if change=="prior":e.events=[]
    with pytest.raises(ValueError):adopt_registered_handoff(e,live,f)
    assert e.last_handoff is None

@pytest.mark.parametrize("refuse",[False,True])
def test_borrow_factory_reuses_resources_and_closes_only_certificate(monkeypatch,refuse):
    from contextlib import contextmanager
    from scripts.graduation import g1_training_clearance_factory as factory,g1_training_live_session as route
    from scripts.graduation import g1_training_verified_owner as owner_module
    from cloud_edge_robot_arm.vision import native_calibration
    d=Path("experiments/results/g1-complete-cv-repair-20261125/batches/train-full-04/cvfix-t02").resolve()
    p=d/"allocation.json";doc=json.loads(p.read_bytes());raw=d/"instance"
    ix=json.loads((raw/"pixel-index.json").read_bytes());epid,scene=ix["episode"],ix["scene"]
    backend=object.__new__(factory.g1_dual_trials.RegisteredAssemblyBackend);backend.directory=raw;backend.view="nominal"
    asset=Path(doc["geometry"]["asset_path"]).resolve()
    backend._config=Obj(domain_randomization=False,model_path=str(asset));backend._total_physics_steps=120
    backend._episode_id=epid;backend._scenario=Obj(scenario_id=scene)
    observation=Obj(frame_id="fixture-boot",scene_id=scene,episode_id=epid,world_point=lambda _:Obj(model_dump=lambda:{}))
    rec=Obj(_training_clean_reset=(epid,scene,doc["asset_sha256"]),current_training_exposure=lambda:(observation,{},100),
            _write_original=Mock())
    act=Obj(skill=Obj(value="MOVE_ABOVE"))
    live=Obj(original=Obj(contract=Obj(steps=[act])),recorder=rec,backend=backend,output=raw,tracker=Obj(_reference=observation),
             grounding_evidence={"original_pixel_destination":(2,4)},registered_tracker=None,robot=object(),executor=object())
    marks=[]
    @contextmanager
    def owner_scope(*args,**kwargs):
        marks.append("owner-enter")
        try:yield object()
        finally:marks.append("owner-exit")
    @contextmanager
    def attachment(app,prepared,e):
        assert e.robot is live.robot and e.backend is backend and e.executor.executor is live.executor
        marks.append("attach")
        try:yield
        finally:marks.append("detach")
    handoff=Obj(runtime_root=Path.cwd(),allocation_bytes=p.read_bytes(),allocation_path=p)
    prepared=Obj(handoff=handoff,borrow_owner=owner_scope)
    monkeypatch.setattr(route.collection,"_live",lambda _:live)
    monkeypatch.setattr(owner_module,"verify_owner_runtime",lambda _:None)
    monkeypatch.setattr(factory,"clearance_sources",lambda *_:(doc["runtime_build_sha256"],asset,Path(doc["calibration_directory"])))
    monkeypatch.setattr(factory,"sha",lambda p:doc["calibration_sha256"] if p.name=="manifest.json" else doc["asset_sha256"] if p==asset else hashlib.sha256(p.read_bytes()).hexdigest())
    monkeypatch.setattr(native_calibration,"NativeGeometryRegistration",lambda g:Obj(marker_family_id=g["marker_family"]))
    monkeypatch.setattr(factory,"LocalClearance",lambda *a,**k:Obj(optical_identity=k["optical_identity"],close=lambda:marks.append("certificate-close")))
    monkeypatch.setattr(factory,"attach_optical_episode",attachment)
    monkeypatch.setattr(factory.dynamic_vision,"resolved_step",lambda *_:Obj(parameters={"target_pose":{"x":0}}))
    def selection(self,frame,*args):
        marks.append("static")
        if refuse:raise ValueError("static refusal")
    monkeypatch.setattr(factory.g1_complete_worker.ClearanceEpisode,"check_current",selection)
    def run():
        with factory.borrow_clearance(object(),prepared,live,observation,object(),{}) as e:
            assert e.certificate is e._borrowed_certificate[0]
            marks.append("body")
    if refuse:
        with pytest.raises(ValueError,match="static refusal"):run()
    else:run()
    assert marks==["owner-enter","attach","static"]+([] if refuse else ["body"])+["detach","certificate-close","owner-exit"]
    rec._write_original.assert_called_once()
