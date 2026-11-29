"""Offline held-object motion checks on one closed prefix per paired fit."""
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path

import mujoco
import numpy as np


def read(p):
    return json.loads(p.read_bytes())


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


here=Path(__file__).resolve().parent
plan=read(here/"plan.json")
for p,h in plan["inputs"].items():
    assert digest(Path(p))==h
root=here.parent/"round-g1-release-terminal-rebound-20261125"
archive=load("original_release",root/"terminal_rebound.py")
design=read(root/"plan.json")
sealed=read(root/"terminal-rebound.public.json")
model=mujoco.MjModel.from_xml_path(str(Path(plan["asset"]).resolve()))
data=mujoco.MjData(model)
jp=np.zeros((3,model.nv))
jr=np.zeros_like(jp)
pad=read(Path(plan["fit"]))["fits"]["all"]["relative_max"]
limits=np.array([.02,.5])
bilateral={frozenset((s+"_finger_geom","object_geom")) for s in ("left","right")}


def counts(mask,pred,actual,under):
    return dict(steps=int(mask.sum()),actual_fast=int((mask&actual).sum()),
                missed=int((mask&actual&~pred).sum()),false_alarm=int((mask&~actual&pred).sum()),
                bound_under=int((mask&under).sum()))


def windows(mask):
    return np.lib.stride_tricks.sliding_window_view(mask,121)


def analyze(case):
    name=case["id"]
    rp,rec,tr,rows=archive.load_trace(case,"A")
    seals=sealed["baselines"][name]
    assert digest(rp)==seals["receipt_sha256"] and digest(tr)==seals["trace_sha256"]
    assert rec["precommand_state"]==sealed["counterfactuals"][name]["precommand_state"]
    directory=Path(design["roots"]["fits"])/name
    hashes=dict(zip(design["fit_file_order"],case["file_sha256"],strict=True))
    for f,h in hashes.items():
        assert digest(directory/f)==h
    cmd=[r for r in read(directory/"native-commands.json") if r["type"]=="gripper"]
    assert [r["target_open"] for r in cmd]==[False,True] and cmd[1]["physics_step"]==case["open_tick"]
    first,last=cmd[0]["physics_step"]+1,cmd[1]["physics_step"]
    subset=rows[first:last+1]
    assert all(not r["open_command"] for r in subset)
    receipt=read(directory/"sensor-receipt.json")
    idx=read(directory/"rgbd-index.json")
    assert receipt["index_sha256"]==hashes["rgbd-index.json"] and idx["episode_id"]==receipt["episode_id"]
    ticks=np.arange(first,last+1)
    sample_ticks=set()
    for item in idx["rows"]:
        robot=item["robot"]
        t=robot["physics_step"]
        if t<first or t>last:
            continue
        path=directory/item["file"]
        assert digest(path)==item["file_sha256"]
        frame=json.loads(gzip.decompress(path.read_bytes()))
        assert frame["episode_id"]==idx["episode_id"] and frame["frame_id"]==robot["frame_id"]
        assert frame["checksum_sha256"]==robot["checksum_sha256"] and abs(frame["sim_time_s"]-t/240)<1e-9
        np.testing.assert_allclose(rows[t]["q"][:7],robot["joint_positions_rad"],rtol=0,atol=1e-9)
        np.testing.assert_allclose(rows[t]["dq"][:7],robot["joint_velocities_rad_s"],rtol=0,atol=1e-9)
        sample_ticks.add(t)
    covered={k for t in sample_ticks if t+8 in sample_ticks for k in range(t,t+9)}
    terms=[]
    for r in subset:
        data.qpos[:7]=r["q"][:7]
        mujoco.mj_kinematics(model,data)
        mujoco.mj_comPos(model,data)
        mujoco.mj_jacSite(model,data,jp,jr,model.site("tcp").id)
        rates=r["dq"][:7]
        w=np.linalg.norm(jr[:,:7]@rates)
        bound=np.array([np.linalg.norm(jp[:,:7]@rates)+.1*w,w])+pad
        vel=r["object_qvel"]
        phys=np.array([np.linalg.norm(vel[:3]),np.linalg.norm(vel[3:])])
        pos,rot=r["geom"]["object_geom"]
        bottom=pos[2]-np.abs(rot[2])@rec["half_extents_m"]["object_geom"]
        table=r["geom"]["table"][0][2]+rec["half_extents_m"]["table"][2]
        pairs={frozenset(c["names"]) for c in r["contacts"]}
        high=(bottom-table>=.05 and pairs==bilateral and np.linalg.norm(np.subtract(pos,r["tcp_xyz_m"]))<=.1)
        terms.append([*bound,*phys,high])
    a=np.array(terms)
    assert np.isfinite(a).all()
    pred=(a[:,:2]>limits).any(axis=1)
    actual=(a[:,2:4]>limits).any(axis=1)
    under=(a[:,2:4]>a[:,:2]).any(axis=1)
    high=a[:,4].astype(bool)
    eligible=windows(high&~pred).all(axis=1)
    phases={}
    for action in receipt["actions"]:
        mask=(ticks>action["start_step"]) & (ticks<=action["end_step"])
        if mask.any():
            phases[action["skill"]]=dict(all=counts(mask,pred,actual,under),high=counts(mask&high,pred,actual,under))
    misses=[int(i) for i in ticks[actual&~pred]]
    def witness(mask):
        if not mask.any():
            return None
        i=int(np.flatnonzero(mask)[0])
        return dict(tick=int(ticks[i]),wrist=a[i,:2].tolist(),object=a[i,2:4].tolist(),
                    high=bool(high[i]),contacts=[c["names"] for c in subset[i]["contacts"]])
    return dict(first=first,last=last,phases=phases,high=counts(high,pred,actual,under),
                all_closed=counts(np.ones(len(a),bool),pred,actual,under),missed_ticks=misses,
                missed_covered_by_eight_step_exposures=[i for i in misses if i in covered],
                first_miss=witness(actual&~pred),first_high_miss=witness(high&actual&~pred),
                first_under=witness(under),first_high_under=witness(high&under),
                high_wrist_quiet_windows=int(eligible.sum()),
                high_wrist_quiet_windows_with_overspeed=int((eligible&windows(actual).any(axis=1)).sum()))


print(json.dumps({c["id"]:analyze(c) for c in design["cases"]},indent=2,allow_nan=False))
