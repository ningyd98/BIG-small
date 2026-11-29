"""Conditional bounds on speed in the sealed optical history; no online verdict."""
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
PLAN=json.loads((HERE/"plan.json").read_bytes())


def pinned(suffix):
    path,=[Path(p) for p in PLAN["inputs_sha256"] if p.endswith(suffix)]
    return path


def verify_input():
    for p,h in PLAN["inputs_sha256"].items():
        assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h,p
    assert hashlib.sha256((HERE/"plan.md").read_bytes()).hexdigest()==PLAN["plan_md_sha256"]
    post=json.loads(subprocess.check_output([sys.executable,"-B",str(pinned("/read_post.py"))]))
    assert post==json.loads(pinned("/post.public.json").read_bytes())
    return post


def validate(rows,post):
    if [r["physics_step"] for r in rows]!=list(range(3064,3185,8)):
        raise ValueError("window or cadence")
    if len({r["frame_id"] for r in rows})!=16 or rows[-1]["frame_id"]!=post["post_frame"]:
        raise ValueError("frame identity")
    for r in rows:
        pose=r["evidence"]["pose"]
        t=r["sim_time_s"]
        if abs(t-r["physics_step"]/240)>1e-9 or t!=r["robot"]["camera_encoder_sim_time_s"]:
            raise ValueError("exposure clock")
        R=np.array(pose["rotation"])
        if (not np.array_equal(R,pose["rotation_object_to_world"]) or
            not np.allclose(R.T@R,np.eye(3),rtol=0,atol=1e-9) or abs(np.linalg.det(R)-1)>1e-9):
            raise ValueError("orientation convention")
        if not np.array_equal(pose["center_m"],pose["center_world_m"]) or pose["ids"]!=[8]:
            raise ValueError("centre or marker identity")


def assess(times,values,radii,limit):
    count=len(times)
    chords={}
    by_segment=[[] for _ in range(count-1)]
    for i in range(count-1):
        for j in range(i+1,count):
            dt=times[j]-times[i]
            B=(np.linalg.norm(values[j]-values[i])+radii[i]+radii[j])/dt
            tag=f"{i}-{j}"
            chords[tag]=float(B)
            for k in range(i,j):
                C=max(((t-times[i])**2+(times[j]-t)**2)/(2*dt) for t in times[k:k+2])
                by_segment[k].append({"pair":[i,j],"B":float(B),"C":C,"K":float((limit-B)/C)})
    def select(options):
        return max(options,key=lambda o:(o["K"],-o["pair"][0],-o["pair"][1]))
    winners=[select(opts) for opts in by_segment]
    K=min(row["K"] for row in winners)
    def worst(K):
        return max(min(row["B"]+K*row["C"] for row in opts) for opts in by_segment)
    # Independent feasibility root search, including the case where K=0 cannot pass.
    lo,hi=-1.,1.
    while worst(lo)>limit:
        lo*=2
    while worst(hi)<=limit:
        hi*=2
    for _ in range(80):
        mid=(lo+hi)/2
        if worst(mid)<=limit:
            lo=mid
        else:
            hi=mid
    assert math.isclose(lo,K,abs_tol=1e-11,rel_tol=1e-10)
    assert math.isclose(worst(K),limit,abs_tol=1e-12)
    prefixes=[]
    for j in range(1,count):
        best=[select([o for o in by_segment[k] if o["pair"][1]<=j]) for k in range(j)]
        prefixes.append({"as_of_index":j,"last_closed_K":best[-1]["K"],
                         "all_elapsed_K":min(o["K"] for o in best),"future_segment":None})
    return {"K_capacity":K,"verified_by_bisection":lo,"limiting_segment":next(i for i,x in enumerate(winners) if x["K"]==K),
            "winners":winners,"prefixes":prefixes,"chord_count":len(chords),"all_segment_candidates":by_segment}


def main():
    post=verify_input()
    samples=json.loads(pinned("/local-clearance.json").read_bytes())["passive_payload_samples"]
    rows=[r for r in samples if r["label"].startswith("LIFT/dwell-")]
    validate(rows,post)
    poses=[r["evidence"]["pose"] for r in rows]
    times=[r["sim_time_s"] for r in rows]
    p=[np.asarray(v["center_m"]) for v in poses]
    R=[np.asarray(v["rotation"])/math.sqrt(2) for v in poses]
    e=[v["center_error_m"] for v in poses]
    eps=[v["rotation_error_rad"] for v in poses]
    er=[2*math.sin(x/2) for x in eps]
    linear=assess(times,p,e,.02)
    angular=assess(times,R,er,.5)
    nominal={}
    for hz in (30,240):
        nominal[hz]={"linear_error_term_m_s":2*max(e)*hz,"angular_error_term_rad_s":2*max(er)*hz,
                     "max_single_position_error_m_at_zero_motion":.02/(2*hz),
                     "max_single_angle_error_rad_at_zero_motion":2*math.asin(.5/(4*hz))}
    truth=json.loads(pinned("/x_1_offset_7.json").read_bytes())
    assert truth["offset"]==7 and truth["sign"]==1
    pair=[r for r in truth["rows"] if 3127<=r["step"]<=3128]
    assert [r["step"] for r in pair]==[3127,3128]
    lower=[240*abs(math.hypot(*pair[1]["object_velocity"][s])-math.hypot(*pair[0]["object_velocity"][s]))
           for s in (slice(0,3),slice(3,6))]
    for x,y in zip(lower,PLAN["offset7_conditional_necessary_lower_bounds"].values(),strict=True):
        assert math.isclose(x,y,abs_tol=1e-10)
    assert lower[0]>linear["K_capacity"] and lower[1]>angular["K_capacity"]
    return {"plan_sha256":hashlib.sha256((HERE/"plan.json").read_bytes()).hexdigest(),
            "source_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "steps":[r["physics_step"] for r in rows],"source_frame_ids":[r["frame_id"] for r in rows],
            "registered_clocks_s":times,"conditional_on_original_pose_error_and_exact_clock":True,
            "limit_linear_m_s":.02,"limit_angular_rad_s":.5,"linear":linear,"normalized_rotation":angular,
            "fixed_error_sampling":nominal,"offset7_necessary_K_linear_and_rotation":lower,
            "original_verdict":"UNKNOWN","uniform_K_independently_established":False}


if __name__=="__main__":
    print(json.dumps(main(),separators=(",",":"),allow_nan=False))
