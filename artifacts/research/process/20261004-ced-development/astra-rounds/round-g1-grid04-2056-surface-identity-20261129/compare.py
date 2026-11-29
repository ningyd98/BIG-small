"""Compare per-shutter measured depth with the original robot and scene raster."""
import base64
import gzip
import json
from pathlib import Path
import sys

import cv2
import numpy as np
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from scripts.graduation.g1_complete_cv_calibrate import axial, BAND
from scripts.graduation.g1_complete_cv_carried_surface import CarriedSurface
from scripts.graduation.g1_complete_cv_clearance import LocalClearance, RobotDepthReference, robot_raster_matches
from scripts.graduation.g1_visibility_trials import device

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent/"round-g1-dwell-unmatched-surface-20261129"))
from attribute import cast, dense, identity_for, read, sha

p = read(here/"plan.json")
for n,h in p["inputs"].items():
    assert sha(Path(n)) == h, n
asset = Path(p["asset"])
u,v = p["uv"]
patch = np.s_[v-1:v+2,u-1:u+2]
results = {}
with device(Path("experiments/results/g1-visibility-pose-repair-20261124")):
    arm = RobotDepthReference(asset,320,240)
    scene = CarriedSurface(asset)
    try:
        for role in ("motion","dwell"):
            root = Path(p[role])
            folder = root/"g1-lift-grid-04"
            seal = read(root/"seal.json")
            def bound(name):
                f = folder/name
                assert sha(f) == seal[str(f.relative_to(root))]
                return f
            checks = read(bound("actual-gates.json"))["checks"]
            labels = read(bound("offline-physics.json"))["frame_labels"]
            rows = read(bound("rgbd-index.json"))["rows"]
            reset = read(bound("native-resets.json"))[-1]
            identity,g = identity_for(reset["parameters"]["requested"]["scenario_id"],reset["episode_id"])
            cert = LocalClearance(g,asset,dense.ROOT/dense.PRIVATE/"calibration-gpu-01",
                                  calibration_sha256=identity.calibration_sha256,isolated_scene=True,optical_identity=identity)
            results[role] = []
            try:
                for tick in p["steps"]:
                    (row,lab,log), = [(r,l,c) for r,l,c in zip(rows,labels,checks,strict=True) if c["step"]==tick]
                    m = row["robot"]
                    f = bound(row["file"])
                    assert sha(f) == row["file_sha256"]
                    im = RGBDObservation.model_validate_json(gzip.decompress(f.read_bytes()))
                    assert m["physics_step"] == lab["physics_step"] == tick
                    assert im.frame_id == m["frame_id"] == lab["frame_id"] == log["frame_id"]
                    assert im.checksum_sha256 == m["checksum_sha256"] == lab["checksum_sha256"] == log["checksum"]
                    assert im.episode_id == reset["episode_id"] and im.sim_time_s == m["camera_encoder_sim_time_s"]
                    z = axial(im)
                    observed_rgb = cv2.imdecode(np.frombuffer(base64.b64decode(im.rgb_png_base64),np.uint8),1)[:,:,::-1]
                    enc = (m["camera_joint_positions_rad"],m["camera_finger_positions_m"])
                    arm_z = arm.project(*enc)
                    pose = log["verdict"]["payload_observation"]["pose"]
                    assert (pose["frame_id"],pose["checksum_sha256"]) == (im.frame_id, im.checksum_sha256)
                    record = dict(tick=tick,phase=row["phase"],frame=im.frame_id,gate=log["verdict"]["status"],
                                  measured_m=float(z[v,u]),arm_m=float(arm_z[v,u]),empty_m=float(cert.reference[v,u]),
                                  robot_match=bool(robot_raster_matches(z[v,u],arm_z[v,u],cert.reference[v,u],BAND)),
                                  observed_patch_m=z[patch].tolist())
                    for name,c,r in [("optical",pose["center_m"],pose["rotation"]),("physical",lab["center_m"],lab["rotation"])]:
                        rgb,depth = scene.project(c,r,*enc)
                        rays = [cast(scene,im,x,y) for y in range(v-1,v+2) for x in range(u-1,u+2)]
                        record[name] = dict(raster_m=float(depth[v,u]),ray_m=rays[4][1],ray_geoms=[x[0] for x in rays],
                                            raster_patch_m=depth[patch].tolist(),
                                            patch_rgb_differ=int(np.any(rgb[patch]!=observed_rgb[patch],axis=2).sum()))
                    results[role].append(record)
            finally:
                cert.close()
    finally:
        scene.close()
        arm.close()
assert results["dwell"][-1]["gate"]=="BLOCKED" and results["motion"][-1]["gate"]=="CLEAR"
print(json.dumps(results,sort_keys=True,indent=2))
