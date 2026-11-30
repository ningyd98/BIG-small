"""Cold source geometry and actual local route/shield branches; no MuJoCo/HTTP."""
import json, math, tempfile, time, xml.etree.ElementTree as ET
from pathlib import Path
from types import SimpleNamespace
from datetime import timedelta
from unittest.mock import patch
import numpy as np

from scripts.graduation import g3_one_cloud_assist as g
from cloud_edge_robot_arm.contracts import RobotState,Pose,LocalReplanningResponse
from cloud_edge_robot_arm.edge.safety.shield import SafetyShield
from cloud_edge_robot_arm.edge.event_mode.controller import EventTriggeredModeController
from cloud_edge_robot_arm.cloud.replanning.service import LocalReplanningService
from cloud_edge_robot_arm.research.freeze_evidence import _registered_observation

first=Path("cache/research/raw/20261130-g3-one-cloud-assist-01/attempt-1")
command,=json.loads((first/"commands.json").read_bytes())
assert command["physics_step"]==361 and command["type"]=="hold_current_joints"
q=command["target_positions_rad"]
node=ET.parse("assets/robots/franka_panda/scene.xml").find(".//body[@name='panda_link0']")
xyz=np.zeros(3);rot=np.eye(3);j=0
while True:
    xyz+=rot@np.fromstring(node.attrib["pos"],sep=" ")
    joint=node.find("joint")
    if joint is not None:
        assert joint.attrib["name"]==f"joint{j+1}"
        x,y,z=np.fromstring(joint.attrib["axis"],sep=" ")
        skew=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
        rot=rot@(np.eye(3)+math.sin(q[j])*skew+(1-math.cos(q[j]))*skew@skew)
        j+=1
    site=node.find("site[@name='tcp']")
    if site is not None:
        xyz+=rot@np.fromstring(site.attrib["pos"],sep=" ");break
    node=node.find("body")
assert j==7
state=RobotState(connected=True,tcp_pose=Pose(**dict(zip("xyz",xyz,strict=True))))
contract=g.contract_for("test-assist-clock")
backend=SimpleNamespace(total_physics_steps=361,get_joint_state=lambda:SimpleNamespace(velocities=[0.]*7))
clock=time.monotonic()
now=g.utc()
s=SafetyShield()
ctx=s.context_builder.build(contract=contract,step=contract.steps[0],robot_state=state,
    scene_version=1,scene_updated_at=now,telemetry_timestamp=now)
assert {"STEP_START_MISSING","WATCHDOG_MISSING"} <= {r.reason_code for r in s.pre_check(ctx).evaluated_rules}
def check(task_at,step_at,scene_at):
    return g.shield_check(s,contract,contract.steps[0],state,backend,scene_at,g.utc(),task_at,step_at)
valid=check(clock,clock,now)
print(json.dumps({"derived_tcp_m":list(xyz),"full_rules":{r.rule_id:r.reason_code for r in valid.evaluated_rules}}))
assert valid.allowed and not valid.limited_parameters
assert not check(clock,clock-2,now).allowed
assert not check(clock-31,clock,now).allowed
assert not check(clock,clock,now-timedelta(seconds=6)).allowed

frozen=_registered_observation(Path("cache/research/raw/20261129-b0-static-bound-cloud-return-01/B/frames/001"))
for outcome in ("MORE_OBSERVATION_REQUIRED","NO_REPLAN_SAFETY_STOP","PLANNER_FAILED","REPLANNED","BAD_VERSION"):
    controller=EventTriggeredModeController();controller.initialize_task(contract)
    req=g.failure_request(controller,contract,SimpleNamespace(success=False,error=None,attempt=1,duration_ms=1),state)
    steps=[contract.steps[0]] if outcome in ("REPLANNED","BAD_VERSION") else []
    def answer(req,ctx):
        return LocalReplanningResponse(request_id=req.request_id,
            outcome="REPLANNED" if outcome=="BAD_VERSION" else outcome,new_steps=steps,reason="software fixture",
            new_plan_version=1 if outcome=="BAD_VERSION" else 2,new_command_seq=2)
    reply=LocalReplanningService(repository=controller.repository,
        adapter=SimpleNamespace(replan=answer,planner_name="cpu")).process(req,contract,apply=False,dispatch=False)
    effects=[]
    capture=SimpleNamespace(capture=lambda: effects.append("capture") or frozen,
        _backend=SimpleNamespace(**vars(backend),hold_current_joints=lambda:effects.append("hold")))
    with tempfile.TemporaryDirectory() as tmp:
        g.local_review(reply,capture,SimpleNamespace(get_state=lambda:state),contract,Path(tmp),clock,req,controller.repository)
        r=json.loads((Path(tmp)/"local-review.json").read_bytes());print(outcome,r["decision"],effects)
        if outcome=="MORE_OBSERVATION_REQUIRED": assert effects==["capture"] and r["decision"]=="OBSERVED_AND_HELD"
        if outcome=="NO_REPLAN_SAFETY_STOP": assert effects==["hold"] and r["decision"]=="MAINTAINED_STOP"
        if outcome in ("PLANNER_FAILED","BAD_VERSION"): assert not effects and r["decision"]=="REFUSED_BY_LOCAL_SERVICE"
        if outcome=="REPLANNED": assert r["decision"].startswith("REFUSED_BY_")
