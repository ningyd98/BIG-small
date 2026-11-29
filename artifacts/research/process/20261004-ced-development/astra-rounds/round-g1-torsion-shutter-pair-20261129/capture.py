"""Static paired recapture of sealed native render poses."""
import base64
from scripts.graduation.g1_dual_trials import exclusive_egl
from scripts.graduation.g1_complete_trials import OLD
import hashlib
import io
import json
from pathlib import Path
from uuid import uuid4

import mujoco as mj
import numpy as np
from OpenGL import GL
from PIL import Image
from cloud_edge_robot_arm.simulation.mujoco.camera import MuJoCoRGBDCamera
from cloud_edge_robot_arm.vision.observations import RGBDObservation, observation_from_sensor_frame


def read(p,h=None):
    data=p.read_bytes()
    if h and hashlib.sha256(data).hexdigest()!=h:
        raise ValueError(str(p))
    return json.loads(data)


here=Path(__file__).resolve().parent
p=read(here/"plan.json")
for path,h in p["inputs"].items():
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==h
c=Path(p["case"])
receipt=read(c/"instance/receipt.json")
seal=read(c/"instance/acquisition-seal.json",receipt["capture_sha256"])
idx=read(c/"instance/pixel-index.json",seal["index_sha256"])["frames"]
a=read(c/"allocation.json",receipt["allocation_sha256"])
cal=read(Path(p["calibration"]),a["calibration_sha256"])
assert cal["asset_sha256"]==a["asset_sha256"]==p["inputs"][p["asset"]]
cam=a["geometry"]["camera"]
state=read(Path(p["states"]))
steps=[3120,3128,3136,3184]
branches=["control","x_-1_0.84"]
slots={}
for b in branches:
    s=read(Path(state["directory"])/(b+".json"),state["files"][b])
    slots[b]={x["step"]:x for x in s["shutters"] if x["step"] in steps}
    assert set(slots[b])==set(steps)
model=mj.MjModel.from_xml_path(str(Path(p["asset"]).resolve()))
model.opt.timestep=1/240
assert model.vis.quality.offsamples==4
out=Path("experiments/results/g1-torsion-shutter-pair-20261129")

identities={b:uuid4().hex for b in branches}
results=[]
with exclusive_egl(Path.cwd()/OLD):
    out.mkdir(exist_ok=False)
    camera=MuJoCoRGBDCamera(mj,model,width=cam["width"],height=cam["height"],depth_source=cal["depth_source"])
    try:
        assert GL.glGetString(GL.GL_RENDERER).decode()==cal["renderer"]["renderer"]
        for k in steps:
            item,=[r for r in idx if r["physics_step"]==k and r["label"].startswith("LIFT/dwell-")]
            old=RGBDObservation.model_validate(read(c/"instance"/item["file"],item["file_sha256"]))
            assert old.episode_id==receipt["physical_reset"]["episode_id"] and old.checksum_sha256==item["checksum_sha256"]
            seed=read(c/"instance/reset-observed.json",receipt["reset_sha256"])[0]["parameters"]["requested"]["seed"]+k
            for b in branches:
                s=slots[b][k]
                data=mj.MjData(model)
                mj.mj_setState(model,data,np.array(s["integration"]),mj.mjtState.mjSTATE_INTEGRATION)
                mj.mj_forward(model,data)
                data.geom_xpos[:]=s["geom_xpos"]
                data.geom_xmat[:]=np.asarray(s["geom_xmat"]).reshape(data.geom_xmat.shape)
                assert abs(data.time-k/240)<1e-9
                frame=camera.capture(data,rng=np.random.default_rng(seed),noise_std_m=cal["depth_sigma_m"],
                                     scene_id=old.scene_id,episode_id=identities[b])
                obs=observation_from_sensor_frame(frame,source=old.source,png_compress_level=1)
                assert obs.sim_time_s==old.sim_time_s and obs.calibration_version==cam["calibration_version"]
                assert obs.camera_to_world==old.camera_to_world and obs.intrinsics==old.intrinsics
                path=out/f"{b}-{k}.json"
                blob=obs.model_dump_json().encode()
                path.write_bytes(blob)
                row=dict(branch=b,step=k,file=str(path),sha256=hashlib.sha256(blob).hexdigest(),
                         frame=obs.frame_id,episode=obs.episode_id,seed=seed,original_frame=old.frame_id)
                results.append(row)
                if b=="control":
                    rgb=Image.open(io.BytesIO(base64.b64decode(old.rgb_png_base64))).tobytes()
                    mask=np.frombuffer(old.valid_mask_bytes(),np.uint8).astype(bool)
                    dz=np.frombuffer(base64.b64decode(old.depth_float32_base64),"<f4")[mask].astype(float)-np.asarray(frame.depth)[mask]
                    row.update(rgb_matches=frame.rgb==rgb,mask_matches=obs.valid_mask_bytes()==old.valid_mask_bytes(),
                               depth_rmse_mm=float(np.sqrt(np.mean(dz**2))*1000))
                    assert row["rgb_matches"] and row["mask_matches"] and row["depth_rmse_mm"]<=2,row
                elif k==steps[0]:
                    ref=read(Path(results[-2]["file"]),results[-2]["sha256"])
                    assert all(ref[key]==obs.model_dump()[key] for key in ("rgb_png_base64","depth_float32_base64","valid_mask_base64"))
    finally:
        camera.close()
        (out/"index.json").write_text(json.dumps(results,indent=2))
print(json.dumps(results,indent=2))
