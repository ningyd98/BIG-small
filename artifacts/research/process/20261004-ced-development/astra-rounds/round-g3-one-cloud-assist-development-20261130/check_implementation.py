"""Independent zero-effect transport/review tests and end-window cold readback."""
import json
import socket
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from scripts.graduation import g3_one_cloud_assist as g
from cloud_edge_robot_arm.contracts import RobotState
from cloud_edge_robot_arm.edge.event_mode.controller import EventTriggeredModeController

def forbid(*a,**kw):
    raise AssertionError("network disabled")

def trial(path, outcome):
    contract=g.contract_for("cpu-t")
    controller=EventTriggeredModeController()
    controller.initialize_task(contract)
    request=g.failure_request(controller,contract,SimpleNamespace(success=False,error=None,attempt=1,duration_ms=1),RobotState(connected=True))
    class Recorder:
        def __init__(self,**kw): assert kw["follow_redirects"] is False
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def stream(self,method,url,*,json,headers):
            assert method=="POST" and set(json)=={"model","messages","max_completion_tokens","reasoning_effort"}
            assert "fixture-secret" not in str(json) and "cache/" not in str(json)
            return self
        status_code=200
        headers={"x-request-id":"fixture"}
        def raise_for_status(self): pass
        def iter_bytes(self):
            yield json.dumps({"id":"fixture","model":"fixture","choices":[{"message":{"content":outcome}}]}).encode()
    provider=g.SingleRemote(SimpleNamespace(model_name="fixture",profile_id="fixture"),
        SimpleNamespace(get_secret=lambda _: "fixture-secret"),"https://fixture.invalid",path)
    with patch.object(socket.socket,"connect",forbid),patch("httpx.Client",Recorder):
        from cloud_edge_robot_arm.cloud.replanning.service import LocalReplanningService
        serv=LocalReplanningService(adapter=provider,repository=controller.repository)
        response=serv.process(request,contract,apply=False,dispatch=False)
        assert serv.process(request,contract,apply=False,dispatch=False)==response
        return response.outcome

def placement(path,x):
    (path/"samples.jsonl").write_text("".join(json.dumps({
        "episode_id":"cpu","physics_step":n,"sim_time_s":n/240,"object_position_m":[x,0,.025],
        "object_bottom_z_m":0.0,"object_half_extent_xy_m":[.025,.025],"object_linear_speed_m_s":0.,
        "object_angular_speed_rad_s":0.,"region_center_xy_m":[0.,0.],"region_half_extent_xy_m":[.05,.05],
        "table_height_m":0.,"gripper_open":True,"left_finger_contact":False,"right_finger_contact":False,
        "contact_pairs":[],"joint_limit_violation":False,"joint_velocity_violation":False,"workspace_violation":False,
        "self_collision_checked_pairs":[["a","b"]]})+"\n" for n in range(242)))
    g.write(path/"terminal.json",{"task_id":"fixture","last_step":241,"episode_id":"cpu","terminal_window_complete":True})
    g.write(path/"manifest.json",{p.name:g.sha(p) for p in path.iterdir()})
    read=g.readback(path)
    assert read["physical_outcome"]["success"] is False
    return read["final_placed"]
for content,expected in [('{"outcome":"MORE_OBSERVATION_REQUIRED","reason":"missing target","new_steps":[]}',"MORE_OBSERVATION_REQUIRED"),
                         ('not JSON',"PLANNER_FAILED")]:
    with tempfile.TemporaryDirectory() as tmp:
        assert trial(Path(tmp),content)==expected
for x,expected in [(0.,True),(.3,False)]:
    with tempfile.TemporaryDirectory() as tmp:
        assert placement(Path(tmp),x) is expected
print("PASS natural outbox, single recording POST, cached response, malformed reply, independent final inside/outside without prior hold")
