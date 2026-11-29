"""Challenge the frozen wrist veto on all six historical RELEASE traces."""
import hashlib
import importlib.util
import json
from pathlib import Path

import mujoco
import numpy as np


def read(path):
    return json.loads(path.read_bytes())


here = Path(__file__).resolve().parent
plan = read(here/"plan.json")
for file,h in plan["inputs"].items():
    assert hashlib.sha256(Path(file).read_bytes()).hexdigest()==h
source = here.parent/"round-g1-release-terminal-rebound-20261125"
spec = importlib.util.spec_from_file_location("registered_rebound",source/"terminal_rebound.py")
archive = importlib.util.module_from_spec(spec)
spec.loader.exec_module(archive)
design = read(source/"plan.json")
frozen = read(source/"terminal-rebound.public.json")
model = mujoco.MjModel.from_xml_path(str(Path(plan["asset"]).resolve()))
data = mujoco.MjData(model)
site = model.site("tcp").id
jp = np.zeros((3,model.nv))
jr = np.zeros_like(jp)
pad = read(Path(plan["fit"]))["fits"]["all"]["relative_max"]
limits = np.array([0.02,0.5])


def observe(row):
    data.qpos[:7] = row["q"][:7]
    rates = row["dq"][:7]
    mujoco.mj_kinematics(model,data)
    mujoco.mj_comPos(model,data)
    mujoco.mj_jacSite(model,data,jp,jr,site)
    omega = float(np.linalg.norm(jr[:,:7] @ rates))
    linear = float(np.linalg.norm(jp[:,:7] @ rates))
    return [linear+0.1*omega+pad[0],omega+pad[1]]


def reduce(case, branch):
    name = case["id"]
    expected = frozen["baselines" if branch=="A" else "counterfactuals"][name]
    receipt_path,receipt,trace,rows = archive.load_trace(case,branch)
    assert archive.sha(receipt_path)==expected["receipt_sha256"] and archive.sha(trace)==expected["trace_sha256"]
    assert receipt["precommand_state"]==expected["precommand_state"]==frozen["baselines"][name]["precommand_state"]
    idx = Path(design["roots"]["fits"])/name/"rgbd-index.json"
    assert archive.sha(idx)==case["file_sha256"][design["fit_file_order"].index("rgbd-index.json")]
    original = {r["robot"]["physics_step"] for r in read(idx)["rows"] if r["skill"]=="RELEASE"}
    start=case["open_tick"]
    rows=rows[start:]
    wrist=np.asarray([observe(r) for r in rows])
    vel=np.asarray([r["object_qvel"] for r in rows])
    obj=np.column_stack([np.linalg.norm(vel[:,:3],axis=1),np.linalg.norm(vel[:,3:],axis=1)])
    assert len(rows)==481 and np.isfinite([wrist,obj]).all()
    stats={}
    first=None
    for label,begin,end in [("opening",0,240),("dwell",240,480)]:
        counts=dict(intervals=0,actual_fast=0,endpoint_wrist_misses=0,all_step_wrist_misses=0,
                    endpoint_wrist_false_alarms=0,original_A_frame_pairs_for_all_step_misses=0)
        for i in range(begin,end,8):
            actual=bool((obj[i:i+9]>limits).any())
            ends=bool((wrist[[i,i+8]]>limits).any())
            all_arm=bool((wrist[i:i+9]>limits).any())
            counts["intervals"]+=1
            counts["actual_fast"]+=actual
            counts["endpoint_wrist_misses"]+=actual and not ends
            counts["endpoint_wrist_false_alarms"]+=ends and not actual
            if actual and not all_arm:
                counts["all_step_wrist_misses"]+=1
                counts["original_A_frame_pairs_for_all_step_misses"]+=branch=="A" and {i+start,i+start+8}<=original
                if first is None:
                    k=i+int(np.flatnonzero((obj[i:i+9]>limits).any(axis=1))[0])
                    r=rows[k]
                    first=dict(interval=[start+i,start+i+8],tick=r["tick"],object_speed=obj[k].tolist(),
                               wrist_proxy=wrist[k].tolist(),open_command=r["open_command"],fingers_m=r["q"][7:9],
                               contacts=[c["names"] for c in r["contacts"] if "object_geom" in c["names"]])
        stats[label]=counts
    return dict(summary=stats,first_all_step_miss=first,source_trace_sha256=expected["trace_sha256"])


print(json.dumps({case["id"]:{branch:reduce(case,branch) for branch in ("A","B")}
                  for case in design["cases"]},indent=2,allow_nan=False))
