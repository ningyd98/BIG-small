import hashlib
import json
from pathlib import Path
from uuid import uuid4

import mujoco as mj
import numpy as np
from OpenGL import GL
from scripts.graduation.g1_complete_trials import OLD
from scripts.graduation.g1_dual_trials import exclusive_egl
from cloud_edge_robot_arm.simulation.mujoco.camera import MuJoCoRGBDCamera
from cloud_edge_robot_arm.vision.observations import RGBDObservation, observation_from_sensor_frame


def read(p,digest=None):
    blob=p.read_bytes()
    if digest and hashlib.sha256(blob).hexdigest()!=digest:
        raise ValueError(str(p))
    return json.loads(blob)


here=Path(__file__).resolve().parent
plan=read(here/"plan.json")
for p,h in plan["inputs"].items():
    assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
c=Path(plan["case"])
a=read(c/"allocation.json")
cal=read(Path(plan["calibration"]),a["calibration_sha256"])
prior=read(here.parent/"round-g1-torsion-shutter-pair-20261129/capture.public.json")
ref={r["step"]:(r,RGBDObservation.model_validate(read(Path(r["file"]),r["sha256"]))) for r in prior
     if r["branch"]=="control" and r["step"] in (3120,3128)}
manifest=read(Path(plan["states"]))
model=mj.MjModel.from_xml_path(str(Path(plan["asset"]).resolve()))
model.opt.timestep=1/240
assert model.vis.quality.offsamples==4
out=Path("experiments/results/g1-print-change-fraction-holdout-20261129")
result=[]
with exclusive_egl(Path.cwd()/OLD):
    out.mkdir(exist_ok=False)
    camera=MuJoCoRGBDCamera(mj,model,width=320,height=240,depth_source=cal["depth_source"])
    try:
        assert GL.glGetString(GL.GL_RENDERER).decode()==cal["renderer"]["renderer"]
        for b,h in manifest["files"].items():
            if b in ("control","x_-1_0.84"):
                continue
            archive=read(Path(manifest["directory"])/(b+".json"),h)
            eid=uuid4().hex
            for k in [3120,3128]:
                s,=[r for r in archive["shutters"] if r["step"]==k]
                reference,old=ref[k]
                data=mj.MjData(model)
                mj.mj_setState(model,data,np.array(s["integration"]),mj.mjtState.mjSTATE_INTEGRATION)
                mj.mj_forward(model,data)
                data.geom_xpos[:]=s["geom_xpos"]
                data.geom_xmat[:]=np.asarray(s["geom_xmat"]).reshape(data.geom_xmat.shape)
                assert abs(data.time-k/240)<1e-9
                frame=camera.capture(data,rng=np.random.default_rng(reference["seed"]),noise_std_m=cal["depth_sigma_m"],
                                     scene_id=old.scene_id,episode_id=eid)
                obs=observation_from_sensor_frame(frame,source=old.source,png_compress_level=1)
                assert obs.sim_time_s==old.sim_time_s and obs.calibration_version==old.calibration_version
                assert obs.intrinsics==old.intrinsics and obs.camera_to_world==old.camera_to_world
                path=out/f"{b}-{k}.json"
                blob=obs.model_dump_json().encode()
                path.write_bytes(blob)
                result.append(dict(branch=b,step=k,file=str(path),sha256=hashlib.sha256(blob).hexdigest(),
                                   frame=obs.frame_id,episode=eid,seed=reference["seed"]))
                if k==3120:
                    assert all(getattr(obs,key)==getattr(old,key) for key in
                               ("rgb_png_base64","depth_float32_base64","valid_mask_base64"))
    finally:
        camera.close()
        (out/"index.json").write_text(json.dumps(result,indent=2))
assert len(result)==22
print(json.dumps(result,indent=2))
