"""Read only original camera exposures, online logs and their commitments."""
import base64,hashlib,json,math,sys
from pathlib import Path
import numpy as np
r=Path(__file__).resolve().parent
q=Path("experiments/results/g1-complete-cv-repair-20261125")
batch=q/"batches/train-full-04"
def guard(event,args):
    if event=="open" and "offline-truth" in str(args[0]):raise RuntimeError("label read before prediction seal")
sys.addaudithook(guard)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,h=None):
    b=p.read_bytes()
    if h is not None:assert sha(b)==h,p
    return json.loads(b)
plan=read(r/"plan.json")
for f,h in plan["inputs"].items():assert sha(Path(f).read_bytes())==h
b=read(batch/"allocation.json");assert b["scope"]=="training" and [c["id"] for c in b["cases"]]==["cvfix-t01","cvfix-t02"]
tree=q/"builds"/b["runtime_build_sha256"]/"runtime-source"
sys.path[:0]=[str(tree),str(tree/"src")]
from cloud_edge_robot_arm.vision.observations import RGBDObservation
allrows=[]
for c in b["cases"]:
    case=c["id"];d=batch/case/"instance"
    a=read(batch/case/"allocation.json",c["allocation_sha256"]);geo=a["geometry"]
    receipt=read(d/"receipt.json");seal=read(d/"acquisition-seal.json",receipt["capture_sha256"])
    ix=read(d/"pixel-index.json",seal["index_sha256"]);run=read(d/"run.json",seal["run_sha256"])
    assert receipt["allocation_sha256"]==ix["allocation_sha256"]==c["allocation_sha256"]
    assert receipt["batch_sha256"]==sha((batch/"allocation.json").read_bytes())
    vs=read(d/"online-vision-seal.json");ls=read(d/"local-clearance-seal.json")
    assert vs["acquisition_sha256"]==ls["acquisition_seal_sha256"]==receipt["capture_sha256"]
    vision=read(d/"online-vision.json",vs["online_vision_sha256"])
    assert vision["attempt_sha256"]==vs["attempt_sha256"]==ls["attempt_sha256"]==receipt["claim_sha256"]
    live=vision["frames"]; gates=read(d/"local-clearance.json",ls["local_clearance_sha256"])["rows"]
    assert len(set(f["frame_id"] for f in ix["frames"]))==len(ix["frames"])==receipt["captured_frames"]
    assert set(live)<=set(f["frame_id"] for f in ix["frames"])
    for f in ix["frames"]:
        key=f["frame_id"];step=f["physics_step"];raw=(d/f["file"]).read_bytes();assert sha(raw)==f["file_sha256"]
        obs=RGBDObservation.model_validate_json(raw);cam=geo["camera"]
        assert (obs.frame_id,obs.checksum_sha256,obs.scene_id,obs.episode_id)==(key,f["checksum_sha256"],ix["scene"],ix["episode"])
        assert round(obs.sim_time_s*240)==step and obs.calibration_version==cam["calibration_version"]
        assert (obs.width,obs.height)==(cam["width"],cam["height"]) and list(obs.intrinsics)==cam["intrinsics"] and list(obs.camera_to_world)==cam["camera_to_world"]
        role=[x for x in run["frame_roles"] if x["frame_id"]==key]
        assert all(x["physics_step"]==step and x["checksum_sha256"]==obs.checksum_sha256 and x["episode_id"]==obs.episode_id for x in role)
        gate=[x for x in gates if x["frame_id"]==key]
        assert all(x["physics_step"]==step and x["checksum_sha256"]==obs.checksum_sha256 for x in gate)
        row=dict(case=case,stage=f["label"].split("/")[0],label=f["label"],frame_id=key,frame_sha256=f["file_sha256"],checksum=obs.checksum_sha256,episode=obs.episode_id,step=step,time=obs.sim_time_s,roles=[x["label"] for x in role],gate=[(x["skill"],x["phase"],x["status"],x["reason"]) for x in gate],point=None,reason="NO_ONLINE_CALL",callers={})
        if key in live:
            m=live[key]["measurement"];callers=live[key]["callers"]
            assert callers and set(callers)<={"servo_measure","derive","matches_current_owner"} and all(v>0 for v in callers.values())
            assert (m["frame_id"],m["observation_id"],m["scene_id"],m["episode_id"],m["checksum"],m["sim_time_s"])==(key,obs.observation_id,obs.scene_id,obs.episode_id,obs.checksum_sha256,obs.sim_time_s)
            assert m["asset_sha256"]==c["asset_sha256"] and m["registration_id"]==geo["registration_id"]
            row.update(callers=callers,reason=m["reason"],observed=m["observed_ids"],selected=m["selected_id"])
            if m["usable"]:
                side=m["by_id"][str(m["selected_id"])];assert side["usable"] and m["selected_id"] in m["usable_ids"]
                depths=np.frombuffer(base64.b64decode(obs.depth_float32_base64),dtype="<f4").reshape(obs.height,obs.width)
                mask=np.frombuffer(obs.valid_mask_bytes(),dtype=np.uint8).reshape(depths.shape)
                for cell in side["depth_samples"]:
                    u,v=cell["pixel"];z=float(depths[v,u]);assert bool(mask[v,u])==cell["valid"]==(z>0)
                    if cell["valid"]: assert z==cell["optical_z_m"]
                plane=side["plane"];assert plane["quadrant_count"]==4 and plane["inlier_cells"]>=max(12,math.ceil(.75*plane["valid_cells"]))
                top=np.asarray(m["object_center_world_m"])+np.asarray(m["rotation_object_to_world"]).reshape(3,3)[:,2]*geo["object_half_extent_m"][2]
                assert np.allclose(top,m["object_top_world_m"],rtol=0,atol=1e-12) and m["object_top_world_m"]==side["object_top_world_m"]
                row.update(point=m["object_top_world_m"],valid_cells=plane["valid_cells"],inlier_cells=plane["inlier_cells"])
            else:assert m["selected_id"] is None and m["object_top_world_m"] is None
        allrows.append(row)
print(json.dumps(allrows,ensure_ascii=False,sort_keys=True,separators=(",",":")))
