"""Map the unchanged matcher over the complete reference and verify the observed prefix."""
import json
import sys
from itertools import groupby
from pathlib import Path
import numpy as np

here=Path(__file__).resolve().parent
plan=json.loads((here/"plan.json").read_bytes())
runtime=Path(plan["runtime"]).resolve()
sys.path[:0]=[str(runtime),str(runtime/"src")]
from scripts.graduation import g1_complete_cv_payload as gate
from scripts.graduation.g1_complete_cv_geometry import Model
from scripts.graduation.g1_complete_cv_motion import MotionGeometry
from scripts.graduation.perception_io import read,pinned,sha

for f,h in plan["inputs"].items():
    assert sha(Path(f))==h
track=Path(plan["track"])
tape=pinned(track/"3072/trajectory.json",read(track/"seal.json")["3072"])["rows"]
case=Path(plan["case"])
raw=case/"instance"
receipt=read(raw/"receipt.json")
alloc=pinned(case/"allocation.json",receipt["allocation_sha256"])
acq=pinned(raw/"acquisition-seal.json",receipt["capture_sha256"])
local=read(raw/"local-clearance-seal.json")
assert local["acquisition_seal_sha256"]==receipt["capture_sha256"]
rows=pinned(raw/"local-clearance.json",local["local_clearance_sha256"])["rows"]
feedback={r["physics_step"]:r for r in rows if (r["phase"],r["skill"])==("FEEDBACK","LIFT")}
index={f["frame_id"]:f for f in pinned(raw/"pixel-index.json",acq["index_sha256"])["frames"]}
mg=MotionGeometry(Model(Path(alloc["geometry"]["asset_path"])))
stage=runtime/"scripts/graduation"
refs=np.array(read(stage/"g1_complete_cv_payload_profile.json")["phases"]["LIFT"]["references"])
point=read(stage/"g1_t01_stop_window.json")["point"]["state"]
banks={k:(v,*gate.tcp_directions(mg,v)) for k,v in ((False,refs),(True,np.vstack((refs,point))))}

def probe(s,err,extended=False):
    ref,rates,drives=banks[extended]
    rate,drive=gate.tcp_directions(mg,s[None])
    a=gate.direction_compatible(rate[0],rates,.0025)
    b=gate.direction_compatible(drive[0],drives,.00025)
    chosen=gate.match(s,err,ref,a&b)
    status="matched" if chosen is not None else ("rate" if not a.any() else "drive" if not b.any() else "joint_direction" if not (a&b).any() else "state_with_direction")
    return dict(reason=status,selected=chosen,rate_count=int(a.sum()),drive_count=int(b.sum()),joint_direction_count=int((a&b).sum()))

def feature(q,dq,ctrl,c,rot):
    return gate.state_features(mg,q[None],dq[None],ctrl[None],c[None],rot[None])[0]

result=[]
for k in range(1632,3073,8):
    row=tape[k-1632]
    assert row["step"]==k
    q,dq,ctrl,c,rot=[np.array(row[name]) for name in ("q","dq","applied_ctrl","center","rotation")]
    s=feature(q,dq,ctrl,c,rot.reshape(3,3))
    mechanical=probe(s,np.zeros(39))
    record=dict(step=k, mechanical=mechanical)
    if k in feedback:
        live=feedback[k]
        rob=live["robot"]
        frame=index[live["frame_id"]]
        packet=pinned(raw/frame["file"],frame["file_sha256"])
        assert packet["checksum_sha256"]==live["checksum_sha256"]==rob["checksum_sha256"] and frame["physics_step"]==k
        pose=live["evidence"]["payload_observation"]["pose"]
        assert pose["frame_id"]==live["frame_id"] and pose["checksum_sha256"]==packet["checksum_sha256"]
        for keys,v in [(("joint_positions_rad","finger_positions_m"),q),(("joint_velocities_rad_s","finger_velocities_m_s"),dq)]:
            assert np.array_equal(np.r_[rob[keys[0]],rob[keys[1]]],v[:9])
        h=rob["handoff"]
        assert np.array_equal(ctrl,np.r_[h["effective_joint_target_rad"],h["effective_finger_target_m"]])
        cen,rotation,e,basis,anchor=[np.array(pose[f]) for f in ("center_m","rotation","anchor_error_object_m","basis_error_object","anchor_object_m")]
        opt=feature(q,dq,ctrl,cen,rotation)
        wrist=mg.solids(q[None,:7],q[None,7:9],cen[None],rotation[None])[-1][0]
        axes=abs(wrist.T@rotation)
        err=np.zeros(39)
        err[-12:-9]=axes@(e+basis@abs(anchor))
        err[-9:]=(axes@basis).ravel()
        optical=probe(opt,err,k==1720)
        if mechanical["reason"]!="matched":
            record["diagnostic_existing_315_only"]=gate.match(opt,err,banks[True][0][-1:],
                gate.direction_compatible(gate.tcp_directions(mg,opt[None])[0][0],banks[True][1][-1:],.0025)
                & gate.direction_compatible(gate.tcp_directions(mg,opt[None])[1][0],banks[True][2][-1:],.00025)) is not None
        motion=live["evidence"]["short_motion"]
        if "reference" in motion or live["status"]=="UNKNOWN":
            assert optical["selected"]==motion.get("reference")
        record.update(optical=optical,online=live["status"],online_motion=motion.get("plan"),frame=live["frame_id"])
    result.append(record)
gaps=[r["step"] for r in result if r["mechanical"]["selected"] is None]
ranges=[[g[0][1],g[-1][1]] for _,items in groupby(enumerate(gaps),lambda x:x[1]-8*x[0]) if (g:=list(items))]
assert len(result)==181 and result[(1736-1632)//8]["optical"]["reason"]=="rate"
print(json.dumps(dict(samples=len(result),live_samples=len(feedback),gaps=gaps,ranges=ranges,details=result),indent=2))
