"""Cold-read synchronized encoders and registered print motion; no backend steps."""
import hashlib
import json
from collections import Counter
from pathlib import Path

import mujoco
import numpy as np


def read(path, digest=None):
    data = path.read_bytes()
    if digest and hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(str(path))
    return json.loads(data)


def endpoints(shots, start):
    if start not in shots or start+8 not in shots:
        raise ValueError("missing endpoint")
    return shots[start], shots[start+8]


def match(row, frame, robot):
    if not (row["frame_id"] == frame["frame_id"] == robot["frame_id"]
            and row["checksum_sha256"] == frame["checksum_sha256"] == robot["checksum_sha256"]
            and row["physics_step"] == robot["physics_step"]
            and frame["sim_time_s"] == robot["camera_encoder_sim_time_s"] == robot["sim_time_s"]
            and abs(row["physics_step"]/240-frame["sim_time_s"]) < 1e-9):
        raise ValueError("exposure join")


def analyze(case, pairs, model, pad):
    raw = case/"instance"
    receipt = read(raw/"receipt.json")
    seal = read(raw/"acquisition-seal.json",receipt["capture_sha256"])
    alloc = read(case/"allocation.json",receipt["allocation_sha256"])
    assert alloc["asset_sha256"] == asset_sha
    local = read(raw/"local-clearance-seal.json")
    assert local["acquisition_seal_sha256"] == receipt["capture_sha256"]
    events = read(raw/"local-clearance.json",local["local_clearance_sha256"])
    idx = read(raw/"pixel-index.json",seal["index_sha256"])["frames"]
    truth = read(raw/"offline-truth.json",seal["truth_sha256"])
    episode = receipt["physical_reset"]["episode_id"]
    assert truth["episode"] == episode and truth["allocation_sha256"] == receipt["allocation_sha256"]
    assert truth["asset_sha256"] == asset_sha
    robots = {e["frame_id"]:e["robot"] for e in events["rows"] if e["skill"]=="LIFT" and e["phase"]=="FEEDBACK"}
    robots.update({e["frame_id"]:e["robot"] for e in events.get("passive_payload_samples",[]) if e["label"].startswith("LIFT/dwell-")})
    data = mujoco.MjData(model)
    jp=np.zeros((3,model.nv))
    jr=np.zeros_like(jp)
    speeds = {}
    for r in idx:
        phase = r["label"]
        if phase.startswith("LIFT/dwell-"):
            phase = "LIFT/dwell-"
        elif phase != "LIFT/feedback":
            continue
        f = read(raw/r["file"],r["file_sha256"])
        robot = robots[r["frame_id"]]
        match(r,f,robot)
        assert f["episode_id"] == episode and f["scene_id"] == truth["scene"]
        try:
            match(r,f,dict(robot,frame_id="foreign"))
        except ValueError:
            pass
        else:
            raise AssertionError("foreign exposure admitted")
        q = robot["joint_positions_rad"]
        dq = np.asarray(robot["joint_velocities_rad_s"])
        reference = truth["samples"][r["physics_step"]]
        assert reference["joint_positions_rad"] == q and np.array_equal(reference["joint_velocities_rad_s"],dq)
        camera_delta = float(np.max(np.abs(np.array(q)-robot["camera_joint_positions_rad"])))
        assert np.isfinite(camera_delta) and len(q)==len(dq)==7
        assert np.isfinite(q).all() and np.isfinite(dq).all()
        data.qpos[:7] = q
        mujoco.mj_kinematics(model,data)
        mujoco.mj_comPos(model,data)
        mujoco.mj_jacSite(model,data,jp,jr,model.site("tcp").id)
        w=float(np.linalg.norm(jr[:,:7]@dq))
        v=float(np.linalg.norm(jp[:,:7]@dq))
        group=speeds.setdefault(phase,{})
        assert r["physics_step"] not in group
        group[r["physics_step"]]=(v+0.1*w+pad[0],w+pad[1],camera_delta)
    output=[]
    for p in pairs:
        start=p["start"]
        a,b=endpoints(speeds[p["phase"]],start)
        v,w=max(a[0],b[0]),max(a[1],b[1])
        arm=v>0.02 or w>0.5
        assert p["pixels"]>=9 and p["end"]==start+8
        depth=abs(p["axial_m_s"])>0.02
        states=truth["samples"][start:start+9]
        assert [s["physics_step"] for s in states]==list(range(start,start+9))
        assert all(s["episode_id"]==episode for s in states)
        lin=max(float(np.linalg.norm(s["object_linear_velocity_m_s"])) for s in states)
        ang=max(float(np.linalg.norm(s["object_angular_velocity_rad_s"])) for s in states)
        assert lin==p["center_speed_peak_m_s"]
        output.append(dict(start=start,phase=p["phase"],depth=depth,arm=arm,either=arm or depth,
                           actual=lin>0.02 or ang>0.5,arm_linear=v,arm_angular=w,max_camera_delta_rad=max(a[2],b[2]),actual_linear=lin,
                           actual_angular=ang,prior_axial_miss=p["center_z_peak_abs_m_s"]>0.02 and not depth))
    return output


plan=read(Path(__file__).with_name("plan.json"))
for file,h in plan["inputs"].items():
    assert hashlib.sha256(Path(file).read_bytes()).hexdigest()==h
try:
    endpoints({0:(0.,0.)},0)
except ValueError:
    pass
else:
    raise AssertionError("missing endpoint admitted")
asset_sha=plan["inputs"][plan["asset"]]
model=mujoco.MjModel.from_xml_path(str(Path(plan["asset"]).resolve()))
pad=read(Path(plan["fit"]))["fits"]["all"]["relative_max"]
paired=read(next(Path(p) for p in plan["inputs"] if p.endswith("print-depth-motion-20261129/result.public.json")))
out={}
for case in map(Path,plan["cases"]):
    rows=analyze(case,paired[case.name],model,pad)
    for phase in sorted({r["phase"] for r in rows}):
        group=[r for r in rows if r["phase"]==phase]
        counts={k:dict(Counter(("TP" if r["actual"] else "FP") if r[k] else
                               ("FN" if r["actual"] else "TN") for r in group)) for k in ("depth","arm","either")}
        out[f"{case.name}/{phase}"]=dict(counts=counts,rows=group)
print(json.dumps(out,indent=2,allow_nan=False))
