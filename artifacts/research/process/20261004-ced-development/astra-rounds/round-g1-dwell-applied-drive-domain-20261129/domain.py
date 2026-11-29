"""Evaluate the loaded-motion subgate with independently replayed actuator data."""
import gzip
import json
from pathlib import Path
import sys

import numpy as np
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from scripts.graduation.g1_complete_cv_clearance import LocalClearance,_covers
from scripts.graduation.g1_complete_cv_handoff_optics import rigid_pose
from scripts.graduation.g1_complete_cv_payload import GROUPS,SCALES,direction_compatible,state_features,tcp_directions

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"round-g1-same-episode-held-dwell-20261129"))
from run import dense,identity_for,read,sha

plan=read(HERE/"plan.json")
out=Path(plan["output"])
for root in [out,Path(plan["camera_raw"])]:
    for f,h in read(root/"seal.json").items():
        assert sha(root/f)==h,f
measure,_=dense.native_marker(dense.SOURCE)
catalog=read(HERE.parent/"round-g1-dwell-clearance-readback-20261129/result.public.json")
refused={(r["slot"],r["step"]) for r in catalog["rejected_pixels"]}
results={}
for key,cut in plan["cutoffs"].items():
    folder=Path(plan["camera_raw"])/("g1-lift-grid-"+key)
    drives=read(out/key/"drive.json")
    index=[r for r in read(folder/"rgbd-index.json")["rows"] if r["skill"]=="LIFT"]
    online={r["frame_id"]:r for r in read(folder/"online-relations.json")}
    reset=read(folder/"native-resets.json")[-1]
    identity,g=identity_for(reset["parameters"]["requested"]["scenario_id"],reset["episode_id"])
    tpl,=[Path(f) for f in plan["inputs"] if f.endswith("cvfix-t02/allocation.json")]
    cert=LocalClearance(g,Path(g["asset_path"]),read(tpl)["calibration_directory"],
             calibration_sha256=identity.calibration_sha256,isolated_scene=True,optical_identity=identity)
    gate=cert.payload_gate
    ref=gate.data["LIFT"]
    entry=index[0]["robot"]
    x,y,z=entry["tcp_position_m"]
    target=np.array([x,y,max(z+.10,.16)])
    rows=[]
    for row in index:
        p=row["robot"]
        t=p["physics_step"]
        if t<cut:
            continue
        frame=RGBDObservation.model_validate_json(gzip.decompress((folder/row["file"]).read_bytes()))
        marker=measure(frame,g)
        pose=rigid_pose(frame,marker,g,identity=identity,physics_step=t)
        held=online[frame.frame_id]
        assert pose and held["checksum"]==frame.checksum_sha256 and held["relation"]=="held"
        record=drives[str(t)]
        assert record["source_frame_id"]==frame.frame_id and record["seq"]==p["native_last_command_seq"]
        ctrl=np.array(record["ctrl"])
        q,f,dq,df=[np.array(p[k]) for k in ("joint_positions_rad","finger_positions_m","joint_velocities_rad_s","finger_velocities_m_s")]
        h=dict(effective_joint_target_rad=ctrl[:7],effective_finger_target_m=ctrl[7:],
               entry_joint_positions_rad=entry["joint_positions_rad"])
        def volume(box,pad):
            assert not np.any(pad)
            return any(_covers(box.corners(),*cert.maps[k],0.) for k in ("panel-primary","panel-start"))
        def check(handoff):
            return gate.check("LIFT",q,f,dq,df,handoff,dict(relation="held",pose=pose),volume,
                              allow_grasp_station_contact=False,native_target=target)
        answer=check(h)
        assert check(None)["reason"]=="missing_active_payload_drive"
        c=np.array(pose["center_m"]);r=np.array(pose["rotation"])
        state=state_features(cert.motion,np.r_[q,f][None],np.r_[dq,df][None],ctrl[None],c[None],r[None])[0]
        wrist=cert.motion.poses(q[None],f[None])[3][0]
        axes=abs(wrist.T@r)
        basis=np.array(pose["basis_error_object"])
        err=np.zeros_like(state)
        err[-12:-9]=axes@(np.array(pose["anchor_error_object_m"])+basis@abs(np.array(pose["anchor_object_m"])))
        err[-9:]=(axes@basis).ravel()
        rate,drive=tcp_directions(cert.motion,state[None])
        rates,goals=ref["vectors"]
        eligible=direction_compatible(rate[0],rates,.0025)&direction_compatible(drive[0],goals,.00025)
        dist=(abs(ref["references"]-state)+err)/SCALES
        grouped=np.stack([b.max(axis=1) for b in np.split(dist,np.cumsum(GROUPS)[:-1],axis=1)],axis=1)
        norm=np.linalg.norm(grouped,axis=1)
        ids=np.flatnonzero(eligible)
        j=int(ids[norm[ids].argmin()]) if len(ids) else None
        rows.append(dict(step=t,offset=t-cut,reason=answer["reason"],active_minus_goal_rad=float(np.max(abs(ctrl[:7]-record["goal"]))),
            eligible=len(ids),closest_normalized=float(norm[j]) if j is not None else None,closest_reference=j,
            largest_group=int(grouped[j].argmax()) if j is not None else None,
            minimum_gap_m=answer.get("minimum_gap_m"),limiting_pair=answer.get("limiting_pair"),
            depth_rejected=(key,t) in refused))
    assert len(rows)==31
    cert.close()
    results[key]=rows
print(json.dumps(results,sort_keys=True,allow_nan=False))
