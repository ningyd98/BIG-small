"""Measure paired reference depths at registered ID8 interior pixels during dwell."""
import hashlib
import json
from pathlib import Path

import cv2
import mujoco
import numpy as np
from scripts.graduation.g1_complete_cv_carried_surface import CarriedSurface
from scripts.graduation.g1_visibility_trials import device


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


here = Path(__file__).resolve().parent
p = read(here / "plan.json")
for name, digest in p["inputs"].items():
    assert sha(Path(name)) == digest, name
old = read(Path(p["mechanical_plan"]))
raw = Path(p["output"])
def states(folder):
    return [json.loads(row) for row in (folder / "04/hold.jsonl").read_bytes().splitlines()]

actual = states(raw)
assert len(actual) == 241
for a, b in zip(actual, states(Path(old["mechanical"])), strict=True):
    assert {k:v for k,v in a.items() if k!="episode_id"} == {k:v for k,v in b.items() if k!="episode_id"}
encoders = read(raw/"encoders.json")
assert [e["step"] for e in encoders] == list(range(2032,2273,8))
live = Path(p["live"])
index = "g1-lift-grid-04/rgbd-index.json"
assert sha(live/index) == read(live/"seal.json")[index]
archive = {r["robot"]["physics_step"]:r["robot"] for r in read(live/index)["rows"]
           if r["phase"] in ("FEEDBACK","DWELL")}
for enc in encoders[:4]:
    assert all(archive[enc["step"]][k] == v for k,v in enc.items() if k!="step")
rows = []
with device(Path("experiments/results/g1-visibility-pose-repair-20261124")):
    orig = CarriedSurface(Path(old["xml"]))
    zero = CarriedSurface(Path(old["xml"]))
    try:
        zero.renderer.close()
        zero.model.vis.quality.offsamples = 0
        zero.renderer = mujoco.Renderer(zero.model,height=240,width=320)
        assert (orig.renderer._mjr_context.offSamples,zero.renderer._mjr_context.offSamples)==(4,0)
        ids = [i for i in range(zero.model.ngeom) if (zero.model.geom(i).name or "").startswith("g1_dual_id8_r")]
        assert ids
        for enc in encoders:
            t = enc["step"]
            s = actual[t-2032]
            args = (s["object_geom_position_m"],s["object_geom_rotation_row_major"],
                    enc["camera_joint_positions_rad"],enc["camera_finger_positions_m"])
            _, multi = orig.project(*args)
            zero.renderer.disable_segmentation_rendering()
            _, single = zero.project(*args)
            zero.renderer.enable_segmentation_rendering()
            seg = zero.renderer.render()
            mask = (seg[:,:,1]==int(mujoco.mjtObj.mjOBJ_GEOM)) & np.isin(seg[:,:,0],ids)
            interior = cv2.erode(mask.astype(np.uint8),np.ones((3,3),np.uint8),
                                 borderType=cv2.BORDER_CONSTANT,borderValue=0).astype(bool)
            delta = single.astype(float)-multi
            if t==2056:
                assert float(multi[117,205])*1000==1194.517970085144
                assert float(single[117,205])*1000==1268.4327363967896
            y,x = np.nonzero(interior & (delta>.008))
            rows.append(dict(step=t,interior_pixels=int(interior.sum()),near_uv=list(zip(x.tolist(),y.tolist())),
                             max_nearer_mm=1000*max(0,float(delta[interior].max()))))
    finally:
        zero.close()
        orig.close()
print(json.dumps(dict(files={str(f.relative_to(raw)):sha(f) for f in sorted(raw.rglob("*")) if f.is_file()},
                      shutters=rows),indent=2))
