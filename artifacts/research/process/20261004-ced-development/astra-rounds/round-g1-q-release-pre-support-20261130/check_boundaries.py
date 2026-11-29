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
               tangent=[0.,0.], centre_offset=0., relative=np.array([distance,0.,0.]),
               relative_rotation=np.diag([angle,0.,0.]), last=None)
    if history:
        ctx["last"] = dict(step=20-delta, relative=np.zeros(3), rotation=np.zeros((3,3)))
    for key in ("known_command", "known_return", "observed_grasp_return","follows_hand","preload"):
        ctx[key] = eval(code[key],ctx)
    return ctx["preload"]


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
        checks[commit]={"observer_sha256":digest,"synthetic_cases":{n:b for n,_,b in cases}}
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
