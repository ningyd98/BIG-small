"""Exercise the worker entry and independent witness replay using prior local evidence."""
import copy
import hashlib
import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from cloud_edge_robot_arm.cloud.planning.models import PlannerDraft
from cloud_edge_robot_arm.contracts import RobotState,TaskContract
from cloud_edge_robot_arm.edge.recovery.verification_router import VerificationBudget
from cloud_edge_robot_arm.research.freeze_evidence import _registered_observation
from cloud_edge_robot_arm.vision.execution import _VisualEpisode, _EpisodeStopped, DecisionAction

def digest(obj):
    return hashlib.sha256(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

case=Path("cache/research/raw/20261129-b0-static-bound-cloud-return-01/B")
b=json.loads((case/"runtime-boundary.json").read_bytes())
assert hashlib.sha256((case/"runtime-boundary.json").read_bytes()).hexdigest()=="40a65094a05d12ebb7e94ca14dac40b31ed687a8d3bcc055cbf043397f91dae2"
(dbpath,)=(case/"worker-runtime").glob("*/events.sqlite")
with sqlite3.connect(dbpath.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
    boot=json.loads(db.execute("select payload_json from visual_bootstraps").fetchone()[0])
    r=json.loads(db.execute("select payload_json from visual_verification_routes").fetchone()[0])
assert r==b["routes"][0]["source_record"]
i=r["input"]
contract=TaskContract.model_validate(i["execution_contract"])
draft=PlannerDraft.model_validate(boot["draft"])
obs=_registered_observation(case/"frames/001")
role=i["original"]["role_bundle_hash"]
pub=i["publication"]
class Done(Exception):
    pass

def run(dx=0,dt=0,wrong_owner=False,accepted=False):
    events=[]
    episode=_VisualEpisode.__new__(_VisualEpisode)
    episode.records=[]
    episode.observation=obs
    episode.policy=SimpleNamespace(role_binding=SimpleNamespace(bundle=SimpleNamespace(digest=lambda:role)),
        raw_recorder=None,supervision_period_s=2.0,advance_physics_during_wait=False,
        device_pipeline="OPENCV",scope="VISION_CLOSED_LOOP",timeout_s=120.,model_snapshot_hash="a"*64,
        verification_budget=VerificationBudget(2,0,3,120.))
    def call(name,result=None):
        def function(*args,**kwargs):
            events.append(name)
            return result
        return function
    episode.worker_runtime=SimpleNamespace(adopt_plan=call("adopt",(contract,SimpleNamespace(to_payload=lambda:pub))),
        initialize_supervision=call("init_period"))
    episode.worker_call=lambda f:f()
    state=RobotState.model_validate(i["online"]["robot_state"])
    changed=state.model_copy(update={"tcp_pose":state.tcp_pose.model_copy(update={"x":state.tcp_pose.x+dx})})
    states=iter([state,state,state,changed])
    def get_state():
        events.append("state")
        return next(states)
    episode.robot=SimpleNamespace(get_state=get_state)
    episode.check_active=call("active")
    episode.check_native_hard_stop=call("hard_stop")
    episode.validate_role_boundary=call("role")
    route_record=copy.deepcopy(r)
    if wrong_owner:
        route_record["input"]["publication"]["owner_revision"]+=1
    def route(*args):
        events.append("route")
        episode.records.append({"layer":"WORKER_CANONICAL_VERIFICATION","source_record":route_record})
        return DecisionAction.CONTINUE if accepted else DecisionAction.STOP
    episode.worker_route=route
    episode._state_version=0
    def verified(*args):
        raise Done
    episode.verify_worker=verified
    now=datetime.fromisoformat(r["created_at"])+timedelta(seconds=dt)
    class Clock(datetime):
        @classmethod
        def now(cls,tz=None):
            events.append("clock")
            return now
    from contextlib import ExitStack
    with ExitStack() as stack:
        stack.enter_context(patch("cloud_edge_robot_arm.vision.execution.datetime",Clock))
        stack.enter_context(patch("cloud_edge_robot_arm.vision.execution.make_target_tracker",
            return_value=SimpleNamespace(facts=call("facts",i["online"]["visual_facts"]))))
        if accepted:
            stack.enter_context(patch("cloud_edge_robot_arm.edge.evidence.validator.validate_evidence",
                return_value=SimpleNamespace(status="VALID",reasons=[],bound_at_completion_m=0.001)))
        try: episode.run_worker_online(draft)
        except _EpisodeStopped as exc:
            assert not accepted and str(exc)=="ACTION_EVIDENCE_UNKNOWN"
        except Done: assert accepted
        else: raise AssertionError("unexpected terminal")
    assert events==["state","adopt","state","init_period","active","role","hard_stop","state","state","facts","clock","route"]
    gate=episode.records[1].copy()
    w=gate.pop("first_call_witness")
    assert w["action_state"]==state.model_dump(mode="json") and w["facts_state"]==changed.model_dump(mode="json")
    assert w["states_match"]==(dx==0) and w["route_owner_matches"]==(not wrong_owner)
    assert w["evaluated_at"]==now.isoformat() and w["facts_sha256"]==digest(i["online"]["visual_facts"])
    assert w["draft_reply_sha256"]==hashlib.sha256(draft.raw_text.encode()).hexdigest() and w["draft_frame_sha256"]==obs.checksum_sha256 and w["adopted_publication_sha256"]==digest(pub)
    assert w["route_call_matches"] and w["route_input_hash"]==r["input_hash"]
    assert w["role_bundle_hash"]==role and w["step_sha256"]==digest(i["execution_contract"]["steps"][0])
    assert w["contract_sha256"]==digest(i["execution_contract"]) and w["observation_sha256"]==obs.checksum_sha256
    if not accepted: assert gate==b["gates"][0]
    return digest(w)

baseline=run()
outcomes={"baseline":baseline,"clock_only":run(dt=.001),"second_state_only":run(dx=.001),
          "owner_changed":run(wrong_owner=True),"software_valid":run(accepted=True)}
assert len({outcomes[k] for k in ("baseline","clock_only","second_state_only","owner_changed")})==4
assert outcomes["software_valid"]==baseline
print(json.dumps(outcomes,indent=2))
