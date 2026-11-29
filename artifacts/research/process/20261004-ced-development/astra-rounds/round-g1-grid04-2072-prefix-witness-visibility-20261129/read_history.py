"""Compare the four registered optical witnesses throughout one archived episode."""
import base64
import gzip
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import cv2
import mujoco
import numpy as np
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from scripts.graduation.g1_complete_cv_calibrate import axial
from scripts.graduation.g1_complete_cv_carried_surface import CarriedSurface
from scripts.graduation.g1_visibility_trials import device


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


here = Path(__file__).resolve().parent
plan = read(here / "plan.json")
for name, digest in plan["inputs"].items():
    assert sha(Path(name)) == digest, name
root = Path(plan["raw"])
seal = read(root / "seal.json")


def bound(name):
    key = "g1-lift-grid-04/" + name
    assert sha(root / key) == seal[key]
    return root / key


rows = read(bound("rgbd-index.json"))["rows"]
labels = read(bound("offline-physics.json"))["frame_labels"]
checks = read(bound("actual-gates.json"))["checks"]
assert len(rows) == len({r["robot"]["frame_id"] for r in rows}) == 73
witnesses = {str(x["uv"][1]): x for x in read(Path(plan["witness"]))["cases"]}
color = ET.parse(plan["asset"]).find(".//geom[@name='object_geom']").get("rgba")
records, baseline = [], []
with device(Path("experiments/results/g1-visibility-pose-repair-20261124")):
    for config in plan["controls"]:
        fixture = None
        if config != "empty":
            half=.00025
            if config=="foreground":
                im=RGBDObservation.model_validate_json(gzip.decompress(bound(rows[-1]["file"]).read_bytes()))
                tf=np.asarray(im.camera_to_world).reshape(4,4)
                fx,fy,cx,cy=im.intrinsics
                point=tf[:3,3]+1.2*tf[:3,:3]@np.array([(171-cx)/fx,(122-cy)/fy,1.])
                half=.0025
            elif config=="old122":
                point=np.array(read(Path(plan["old_witness"]))["pixels"][0]["witness"]["world_m"])
            else:
                witness=witnesses[config.split("-")[0]]
                assert witness["joint_margin_m"]>np.sqrt(3)*half
                point=np.array(witness["xyz_m"])
            fixture = ET.tostring(ET.Element("geom", name="foreground_control", type="box",
                size=" ".join([str(half)]*3), pos=" ".join(map(str,point)), rgba=color,
                contype="0", conaffinity="0"), encoding="unicode")
        scene = CarriedSurface(Path(plan["asset"]), additional_physical_fixture=fixture)
        try:
            assert scene.renderer._mjr_context.offSamples == 4
            clip = (scene.model.stat.extent, scene.model.vis.map.znear, scene.model.vis.map.zfar)
            if config == "empty":
                initial_clip = clip
            assert clip == initial_clip
            for i,(row,lab,g) in enumerate(zip(rows,labels,checks,strict=True)):
                if config=="foreground" and i!=len(rows)-1:
                    continue
                enc = row["robot"]
                rgb,z = scene.project(lab["center_m"],lab["rotation"],enc["camera_joint_positions_rad"],enc["camera_finger_positions_m"])
                if config == "empty":
                    frame = bound(row["file"])
                    assert sha(frame) == row["file_sha256"]
                    im = RGBDObservation.model_validate_json(gzip.decompress(frame.read_bytes()))
                    assert im.frame_id == enc["frame_id"] == lab["frame_id"] == g["frame_id"]
                    assert im.checksum_sha256 == enc["checksum_sha256"] == lab["checksum_sha256"] == g["checksum"]
                    assert im.sim_time_s == enc["camera_encoder_sim_time_s"] and enc["physics_step"] == lab["physics_step"] == g["step"]
                    actual = cv2.imdecode(np.frombuffer(base64.b64decode(im.rgb_png_base64),np.uint8),1)[:,:,::-1]
                    records.append(dict(frame=im.frame_id,step=g["step"],stage=row["skill"],phase=row["phase"],
                                        rgb_mismatch=int(np.any(actual!=rgb,axis=2).sum()),controls={}))
                    baseline.append((rgb,z,axial(im),np.array(im.camera_to_world).reshape(4,4)[:3,3]))
                    continue
                rgb0,z0,observed,eye = baseline[i]
                direction = point-eye
                geom = np.array([-1],np.int32)
                dist = mujoco.mj_ray(scene.model,scene.data,eye.copy(),direction/np.linalg.norm(direction),
                                     mujoco.MjvOption().geomgroup,1,-1,geom)
                assert dist>0
                dz = abs(z.astype(float)-z0)
                distinct = (dz>.008)&np.isfinite(observed)&(observed>0)&(abs(observed-z0)<.004)&(abs(observed-z)>.004)
                records[i]["controls"][config] = dict(hit=scene.model.geom(int(geom[0])).name,
                    rgb=int(np.any(rgb!=rgb0,axis=2).sum()),depth=int((dz>0).sum()),
                    changed_depth=[dict(uv=[int(u),int(v)],delta_mm=float(1000*(z[v,u]-z0[v,u]))) for v,u in zip(*np.nonzero(dz))],
                    above8=int((dz>.008).sum()),separated=int(distinct.sum()))
        finally:
            scene.close()
prior = read(here.parent/"round-g1-grid04-2072-witness-visibility-20261129"/"result.public.json")
assert records[-1]["step"]==2072
assert all(r["rgb_mismatch"]==0 and r["controls"]["old122"]["hit"]=="object_geom" and
           r["controls"]["old122"]["rgb"]==r["controls"]["old122"]["depth"]==0 for r in records)
positive=records[-1]["controls"]["foreground"]
assert (positive["rgb"],positive["depth"],positive["hit"])==(prior[1]["full_rgb_changed"],prior[1]["full_depth_changed"],prior[1]["hit"])
assert positive["above8"]>0
print(json.dumps(records,ensure_ascii=False,indent=2))
