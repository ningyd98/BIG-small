"""Exercise the historical Boolean expressions on synthetic operands only."""
import ast
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
OBSERVER = "scripts/graduation/g1_complete_cv_payload_observation.py"
PRELOAD = ("known_command", "known_return", "follows_hand", "preload")


def definitions(commit):
    raw = subprocess.check_output(["git", "show", commit + ":" + OBSERVER])
    tree = ast.parse(raw)
    fn = next(n for n in tree.body if getattr(n, "name", None) == "payload_observation")
    expr = {}
    for node in fn.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0],ast.Name):
            name = node.targets[0].id
            if name in (*PRELOAD, "observed_grasp_return"):
                expr[name] = compile(ast.Expression(node.value), OBSERVER, "eval")
    return expr, hashlib.sha256(raw).hexdigest()


def held(code, *, history=True, delta=8, distance=0., angle=0., prior="PLACE", stamp=20,
         command_step=10, closed=True):
    ctx = dict(np=np, physics_step=20, prior=prior, stamp=stamp, command_step=command_step,
               closed=closed, f=[.03,.03], gap=[-.001]*2, pad_gaps=[-.001]*2, err=.001,
               tangent=np.asarray([0.,0.], dtype=float), centre_offset=0., relative=np.array([distance,0.,0.]),
               relative_rotation=np.diag([angle,0.,0.]), last=None)
    assert ctx["tangent"].shape == (2,)
    if history:
        ctx["last"] = dict(step=20-delta, relative=np.zeros(3), rotation=np.zeros((3,3)))
    for key in ("known_command", "known_return", "observed_grasp_return","follows_hand","preload"):
        ctx[key] = eval(code[key],ctx)
    return ctx["preload"]


def extra_controls(commit):
    from types import SimpleNamespace

    def require(value, message):
        if not value:
            raise ValueError(message)

    def original(path, names):
        raw = subprocess.check_output(["git", "show", commit + ":" + path])
        tree = ast.parse(raw)
        tree.body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
        namespace = {"np":np, "require":require}
        exec(compile(tree,path,"exec"), namespace)
        return namespace

    support = original(OBSERVER, {"stable_support", "record_support", "advance_history"})
    window = []
    for i in range(31):
        item = dict(step=i*8, frame_id=f"s-{i}", center_m=[0.]*3, rotation=np.eye(3), bottom_m=0.)
        support["record_support"](window, item)
        support["record_support"](window, item)
    assert len(window)==31 and support["stable_support"](window)
    assert not support["stable_support"](window[:-1])
    assert not support["stable_support"]([*window[:-1],dict(window[-1],frame_id="s-0")])
    history={"last_step":240, "recent_held":{}, "support":window.copy()}
    assert not support["advance_history"](history,0) and history["recent_held"] is None and history["support"]==[]

    path = HERE.parent / "round-g1-release-fit03-dwell-20261126/read_dwell.py"
    gate = original(str(path.relative_to(Path.cwd())), {"exposure_event"})["exposure_event"]
    frame = SimpleNamespace(frame_id="f", episode_id="e", sim_time_s=1.)
    robot = dict(physics_step=240,previous_native_successful_skill="PLACE",previous_native_return_step=240,
                 last_accepted_gripper_open=False,last_accepted_gripper_command_step=120)
    event = dict(frame_id="f", explicit_role="PRE", phase="END",error=None,instance_count=0,
                 pass_state_hashes=["render"]*2,episode_id="e",physics_step=240,sim_time_s=1.)
    action,command = {"skill":"PLACE","return_step":240},{"target_open":False,"physics_step":120}
    def join(change, edited_event):
        gate({"events":[event|edited_event]}, {"role":"PRE","robot":robot|change}, frame, action, command, frame)
    join({},{})
    for change, edit in [({},{"episode_id":"foreign"}),({},{"frame_id":"other"}),
                         ({"physics_step":239},{}),({},{"explicit_role":"POST"}),
                         ({"last_accepted_gripper_open":True},{}),
                         ({"previous_native_successful_skill":"GRASP"},{}),
                         ({"previous_native_return_step":241},{})]:
        try:
            join(change,edit)
        except ValueError:
            continue
        raise AssertionError("false synthetic provenance accepted")

    # The history key action is part of the original observer, before any depth or geometry access.
    raw = subprocess.check_output(["git","show",commit+":"+OBSERVER])
    fn=next(n for n in ast.parse(raw).body if getattr(n,"name",None)=="payload_observation")
    keytest=next(node for node in fn.body if isinstance(node,ast.If) and
                 ast.unparse(node.test)=="history.get('key') != key")
    for foreign in [("other","e"),("a","other")]:
        h={"key":foreign,"support":[1],"recent_held":{"step":0}}
        exec(compile(ast.Module(body=[keytest],type_ignores=[]),OBSERVER,"exec"),{"key":("a","e"),"history":h})
        assert h=={"key":("a","e"),"recent_held":None,"support":[]}
    return {"exposure_return_and_command_join":{"positive":1,"rejected_mutations":7},
            "history_key_resets":2,"unique_support_rows":31,"duplicate_step_rows_ignored":31,
            "missing_tick_rejected":True,"duplicate_frame_id_rejected":True,"future_history_cleared":True,
            "event_without_pixels":"no optical estimate available; no standalone authenticity claim"}

def verify():
    checks = {}
    for commit in ("c7c398ce","073ea7d7"):
        code, digest = definitions(commit)
        cases = [
            ("same_step_distinct_certified_predecessor",dict(delta=0),True),
            ("eight_steps",dict(delta=8),True),("nine_steps",dict(delta=9),False),
            ("future_held",dict(delta=-1),False),("no_held_predecessor",dict(history=False),False),
            ("five_mm",dict(distance=.005),True),
            ("over_five_mm",dict(distance=np.nextafter(.005,1.)),False),
            ("rotation_difference_0_07",dict(angle=.07),True),
            ("rotation_over",dict(angle=np.nextafter(.07,1.)),False),
            ("closed_grasp_return_can_start",dict(history=False,prior="GRASP"),True),
            ("open_cannot_establish_preload",dict(closed=False),False),
            ("future_command",dict(command_step=21),False),("future_return",dict(stamp=21),False),
            ("missing_return",dict(stamp=None),False),
        ]
        for name,args,expected in cases:
            assert held(code,**args) is expected,(name,commit)
        assert digest in (HERE / "fixture-amendment.json").read_text()
        checks[commit]={"additional":extra_controls(commit), "observer_sha256":digest,"synthetic_cases":{n:b for n,_,b in cases}}
    predictions = []
    for n in range(2):
        a,b = (json.loads((HERE/f"{name}-{n}.public.json").read_bytes()) for name in ("primary","independent"))
        assert all(a[k]==b[k] for k in ["frame","preload","table","supported","relation","table_permission",
                                       "closed","finger_gaps_m","pad_gaps_m"])
        assert a["preload_geometry"]["absolute_center_offset_m"]["value"]==b["absolute_center_offset_m"]
        assert all(r["passes"] for r in a["preload_geometry"].values())
        assert b["known_return"] and b["known_command"] and not b["follows_hand"] and not b["observed_grasp_return"]
        predictions.append(a)
    assert predictions[0]["episode"]!=predictions[1]["episode"]
    assert predictions[0]["frame"]!=predictions[1]["frame"]
    assert predictions[0]["preload_geometry"]==predictions[1]["preload_geometry"]
    print(json.dumps(checks,indent=2))


if __name__ == "__main__":
    verify()
