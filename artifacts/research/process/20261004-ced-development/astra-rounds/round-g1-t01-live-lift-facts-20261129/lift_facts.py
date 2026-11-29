"""Current registered RGB-D facts for a development LIFT POST only."""
import math

def optical_pixel(frame, sample, marker, allocation):
    pose = sample["evidence"]["pose"]
    robot = sample["robot"]
    if not (
        frame.scene_id == marker["scene_id"] == allocation["case"]["scene_id"]
        and frame.episode_id == marker["episode_id"]
        and frame.frame_id == marker["frame_id"] == sample["frame_id"] == pose["frame_id"] == robot["frame_id"]
        and frame.checksum_sha256 == marker["checksum"] == sample["checksum_sha256"] == pose["checksum_sha256"] == robot["checksum_sha256"]
        and frame.sim_time_s == sample["sim_time_s"] == marker["sim_time_s"] == robot["camera_encoder_sim_time_s"]
        and marker["registration_id"] == allocation["geometry"]["registration_id"]
        and marker["asset_sha256"] == allocation["asset_sha256"]
        and marker["usable"] is True and marker["selected_id"] in marker["usable_ids"]
        and marker["selected_id"] in pose["ids"]
    ):
        raise ValueError("registered exposure mismatch")
    observed = marker["by_id"][str(marker["selected_id"])]
    if not observed["usable"] or observed["marker_id"] != marker["selected_id"]:
        raise ValueError("unusable selected marker")
    cell = next(c for c in observed["depth_samples"] if c["valid"])
    x,y = cell["pixel"]
    if not (type(x) is type(y) is int and 0<=x<frame.width and 0<=y<frame.height
            and math.isfinite(cell["optical_z_m"])
            and 0<cell["optical_z_m"]==frame.depth_values()[y*frame.width+x]):
        raise ValueError("invalid registered depth")
    return [x,y]

def derive(episode, frame):
    entry, = [s for s in episode.payload_samples if s["label"]=="GRASP/POST"]
    post, = [s for s in episode.payload_samples if s["label"]=="LIFT/POST"]
    initial, = [f for step,label,f in episode.frames if f.frame_id==entry["frame_id"] and step==entry["physics_step"]]
    if initial.calibration_version!=frame.calibration_version or initial.episode_id!=frame.episode_id or initial.sim_time_s>=frame.sim_time_s:
        raise ValueError("lift origin binding")
    for f,s in ((initial,entry),(frame,post)):
        pixel=optical_pixel(f,s,episode.measurements[f.frame_id]["measurement"],episode.alloc)
    feedback=[(r,r["evidence"]["payload_observation"]) for r in episode.events
              if (r.get("skill"),r.get("phase"))==("LIFT","FEEDBACK")]
    dwell=[(r,r["evidence"]) for r in episode.payload_samples if r["label"].startswith("LIFT/dwell-")]
    begin=entry["physics_step"]
    finish=episode.action["dwell_start_step"]
    if ([r["physics_step"] for r,e in feedback]!=list(range(begin,finish+1,8))
            or [r["physics_step"] for r,e in dwell]!=list(range(finish,finish+121,8))
            or dwell[-1][0]["frame_id"]!=frame.frame_id or dwell[-1][1]!=post["evidence"]):
        raise ValueError("incomplete lift observation sequence")
    for sample,evidence in [(entry,entry["evidence"]),*feedback,*dwell]:
        if (evidence["relation"]!="held" or evidence["evidence"]["compatible_with_bilateral_holding"] is not True
                or evidence["pose"]["frame_id"]!=sample["frame_id"]
                or evidence["pose"]["checksum_sha256"]!=sample["checksum_sha256"]):
            raise ValueError("missing held observation")
    first,last=(s["evidence"]["pose"] for s in (entry,post))
    errors=[p["center_error_m"] for p in (first,last)]
    dz=last["center_m"][2]-first["center_m"][2]
    if not math.isfinite(dz) or not all(math.isfinite(e) and e>=0 for e in errors):
        raise ValueError("invalid optical lift bound")
    lower,upper=dz-sum(errors),dz+sum(errors)
    value=True if lower>=0.05 else False if upper<0.05 else None
    envelope=dict(source="rgbd_estimate",observation_id=frame.frame_id,target_id=episode.geometry["object_id"],
                  identity_confirmed=True,pixel=pixel)
    return {"object_held":dict(envelope,value=True),"object_lifted":dict(envelope,value=value)},dict(
        frame_id=frame.frame_id,checksum=frame.checksum_sha256,origin_id=initial.frame_id,pixel=pixel,
        lift_lower_m=lower,lift_upper_m=upper,feedback=len(feedback),dwell=len(dwell))
