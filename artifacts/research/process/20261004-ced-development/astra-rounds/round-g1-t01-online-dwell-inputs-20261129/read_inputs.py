"""Test the high-carry speed candidate using only arm and optical channels."""
from pathlib import Path
import hashlib
import json
import mujoco
import numpy as np

def read(path, expected=None):
    data=path.read_bytes()
    if expected and hashlib.sha256(data).hexdigest()!=expected:
        raise ValueError(str(path))
    return json.loads(data)

plan=read(Path(__file__).with_name("plan.json"))
for file,h in plan["inputs"].items():
    assert hashlib.sha256(Path(file).read_bytes()).hexdigest()==h
b=Path(plan["case"])
raw=b/"instance"
receipt=read(raw/"receipt.json")
a=read(b/"allocation.json",receipt["allocation_sha256"])
seal=read(raw/"acquisition-seal.json",receipt["capture_sha256"])
idx={r["frame_id"]:r for r in read(raw/"pixel-index.json",seal["index_sha256"])["frames"]}
vis=read(raw/"online-vision-seal.json")
loc=read(raw/"local-clearance-seal.json")
assert loc["acquisition_seal_sha256"]==vis["acquisition_sha256"]==receipt["capture_sha256"]
markers=read(raw/"online-vision.json",vis["online_vision_sha256"])["frames"]
samples=read(raw/"local-clearance.json",loc["local_clearance_sha256"])["passive_payload_samples"]
action=next(r for r in read(raw/"run.json",seal["run_sha256"])["actions"] if r["skill"]=="LIFT")
start,end=action["dwell_start_step"],action["end_step"]
shots=[s for s in samples if s["label"].startswith("LIFT/dwell-")]
assert end-start==120 and [s["physics_step"] for s in shots]==list(range(start,end+1,8))
assert shots[-1]["frame_id"]==action["post"]["frame_id"] and len(set(s["frame_id"] for s in shots))==16
arm=[(s["physics_step"],s["sim_time_s"],s["integration"][1:8],s["integration"][17:24])
     for s in read(b/"lift-qualification-trace.json")["before_integrations"] if start<=s["physics_step"]<end]
last=shots[-1]["robot"]
arm.append((end,last["sim_time_s"],last["joint_positions_rad"],last["joint_velocities_rad_s"]))
model=mujoco.MjModel.from_xml_path(str(Path(plan["asset"]).resolve()))
data=mujoco.MjData(model)
site=model.site("tcp").id
jp=np.zeros((3,model.nv)); jr=np.zeros_like(jp)
norm=np.linalg.norm
pad=np.array(read(Path(plan["fit"]))["fits"]["all"]["relative_max"])
def speeds(states):
    if [r[0] for r in states]!=list(range(start,end+1)):
        raise ValueError("missing or reordered encoder state")
    out=[]
    for step,t,q,v in states:
        if abs(t-step/240)>1e-9 or len(q)!=7 or len(v)!=7 or not np.isfinite([*q,*v,t]).all():
            raise ValueError("encoder clock or values")
        data.qpos[:7]=q
        mujoco.mj_kinematics(model,data)
        mujoco.mj_comPos(model,data)
        mujoco.mj_jacSite(model,data,jp,jr,site)
        w=norm(jr[:,:7]@v)
        out.append(np.array([norm(jp[:,:7]@v)+.1*w,w])+pad)
    return np.asarray(out)
def optical(s,marker):
    frame=s["frame_id"]
    item=idx[frame]
    pose=s["evidence"]["pose"]
    r=s["robot"]
    evidence=s["evidence"]["evidence"]
    if not (frame==marker["frame_id"]==pose["frame_id"]==r["frame_id"] and
            item["checksum_sha256"]==s["checksum_sha256"]==pose["checksum_sha256"]==marker["checksum"]==r["checksum_sha256"] and
            r["sim_time_s"]==r["camera_encoder_sim_time_s"]==s["sim_time_s"]==marker["sim_time_s"] and
            s["physics_step"]==r["physics_step"]==item["physics_step"] and
            marker["scene_id"]==a["case"]["scene_id"] and marker["episode_id"]==receipt["physical_reset"]["episode_id"] and
            marker["asset_sha256"]==a["asset_sha256"] and marker["registration_id"]==a["geometry"]["registration_id"] and
            marker["usable"] and marker["selected_id"] in pose["ids"]):
        raise ValueError("optical identity")
    packet=read(raw/item["file"],item["file_sha256"])
    assert packet["frame_id"]==frame and packet["checksum_sha256"]==s["checksum_sha256"]
    data.qpos[:7]=r["camera_joint_positions_rad"]
    mujoco.mj_kinematics(model,data)
    tcp=data.site_xpos[site].copy()
    tcp_error=norm(tcp-r["tcp_position_m"])
    lever=norm(np.asarray(pose["center_m"])-tcp)+pose["center_error_m"]+tcp_error
    bottom=evidence["cube_bottom_interval_m"][0]
    if not (bottom>=.05 and lever<=.1 and evidence["support_surface_visible"] and
            evidence["compatible_with_bilateral_holding"] and s["evidence"]["relation"]=="held" and
            r["last_accepted_gripper_open"] is False):
        raise ValueError("geometry outside observed high-carry domain")
    return bottom,lever,tcp_error
upper=speeds(arm)
geometry=[]
for s in shots:
    step,t,q,dq=arm[s["physics_step"]-start]
    r=s["robot"]
    assert (step,t,q,dq)==(r["physics_step"],r["sim_time_s"],r["joint_positions_rad"],r["joint_velocities_rad_s"])
    geometry.append(optical(s,markers[s["frame_id"]]["measurement"]))
entry=next(s for s in samples if s["label"]=="GRASP/POST")
controls={}
for name,fn in [
    ("missing_encoder",lambda:speeds(arm[:50]+arm[51:])),
    ("wrong_exposure",lambda:optical(shots[1],markers[shots[0]["frame_id"]]["measurement"])),
    ("low_grasp",lambda:optical(entry,markers[entry["frame_id"]]["measurement"]))]:
    try:
        fn()
    except ValueError as exc:
        controls[name]=str(exc)
    else:
        raise ValueError(name+" control admitted")
g=np.array(geometry)
print(json.dumps(dict(start=start,end=end,encoder_states=len(arm),exposures=len(geometry),
    endpoints_without_exposure=len(arm)-len(shots),conditional_peak_speed_upper=upper.max(axis=0).tolist(),
    conditional_speed_pass=int((upper<=[.02,.5]).all(axis=1).sum()),min_optical_bottom_lower_m=float(min(g[:,0])),
    max_optical_lever_upper_m=float(max(g[:,1])),max_camera_encoder_tcp_discrepancy_m=float(max(g[:,2])),
    controls=controls,exclusive_contacts_proven=False,online_stability="UNKNOWN"),indent=2))
