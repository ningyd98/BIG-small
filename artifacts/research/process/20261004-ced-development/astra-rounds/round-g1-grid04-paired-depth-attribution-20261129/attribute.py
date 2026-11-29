"""Decompose the original per-box acceptance on two physical shutters."""
import gzip
import json
from pathlib import Path
import sys
import numpy as np
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from scripts.graduation.g1_complete_cv_clearance import LocalClearance,depth_changes,BAND
from scripts.graduation.g1_complete_cv_calibrate import axial
from scripts.graduation.g1_complete_cv_geometry import visible_box
from scripts.graduation.g1_complete_cv_handoff_optics import rigid_pose

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"round-g1-same-episode-held-dwell-20261129"))
from run import read,sha,dense,identity_for

plan=read(HERE/"plan.json")
for f,h in plan["inputs"].items():
    assert sha(Path(f))==h,f
measure,_=dense.native_marker(dense.SOURCE)
pairs={}
geometries={}
controls={}
truths={}
images={}
robots={}
for role in ("old","live"):
    root=Path(plan[role])
    seals=read(root/"seal.json")
    path=root/"g1-lift-grid-04"
    def pinned(f):
        assert sha(f)==seals[str(f.relative_to(root))]
        return f
    row,=[r for r in read(pinned(path/"rgbd-index.json"))["rows"]
          if r["phase"]=="DWELL" and r["robot"]["physics_step"]==2112]
    label,=[s for s in read(pinned(path/"offline-physics.json"))["frame_labels"] if s["frame_id"]==row["robot"]["frame_id"]]
    robot=row["robot"]
    file=pinned(path/row["file"])
    assert sha(file)==row["file_sha256"]
    frame=RGBDObservation.model_validate_json(gzip.decompress(file.read_bytes()))
    reset=read(pinned(path/"native-resets.json"))[-1]
    identity,g=identity_for(reset["parameters"]["requested"]["scenario_id"],reset["episode_id"])
    assert frame.frame_id==robot["frame_id"] and frame.checksum_sha256==robot["checksum_sha256"]==label["checksum_sha256"]
    marker=measure(frame,g)
    pose=rigid_pose(frame,marker,g,identity=identity,physics_step=2112)
    assert pose and not rigid_pose(frame,marker,g,identity=identity,physics_step=2120)
    images[role]=frame
    robots[role]=robot
    truths[role]=label
    geometries[role]=(np.array(marker["object_center_world_m"]),np.reshape(marker["rotation_object_to_world"],(3,3)))
    controls[role]=(np.array(pose["center_m"]),np.array(pose["rotation"]))
assert images["old"].episode_id!=images["live"].episode_id
for field in ("valid_mask_base64","rgb_png_base64","sim_time_s","camera_to_world","intrinsics"):
    assert getattr(images["old"],field)==getattr(images["live"],field)
for field in ("camera_joint_positions_rad","camera_finger_positions_m","native_last_command_seq","physics_step"):
    assert robots["old"][field]==robots["live"][field]
for field in ("center_m","rotation","touching"):
    assert truths["old"][field]==truths["live"][field]
true=(np.array(label["center_m"]),np.array(label["rotation"]))
template,=[Path(f) for f in plan["inputs"] if f.endswith("/cvfix-t02/allocation.json")]
cert=LocalClearance(g,Path(plan["xml"]),read(template)["calibration_directory"],
                    calibration_sha256=identity.calibration_sha256,isolated_scene=True,optical_identity=identity)
def hit(point,c,r,tol):
    scores=[]
    for b in cert.model.object:
        box=b.placed(c,r)
        xyz=(point-box.c)@box.r
        eye=(cert.eye-box.c)@box.r
        face=np.flatnonzero(abs(eye)>box.h)
        if not face.size:
            continue
        distance=abs(xyz*np.sign(eye)-box.h)
        axis=int(face[np.argmin(distance[face])])
        required=max(float(max(abs(xyz)-box.h)),float(distance[axis]))
        margin=tol-required
        assert bool(visible_box(point[None],cert.eye,box,tol)[0])==(margin>=0)
        scores.append((margin,box.name,axis))
    m,name,axis=max(scores)
    return dict(hit=bool(m>=0),margin_mm=1000*m,box=name,axis=axis)
for role,img in images.items():
    z=axial(img)
    near,lost=depth_changes(z,cert.reference,BAND)
    tol=2*BAND+cert.pixel_extent*float(z[near].max())
    vals=[]
    for u,v in plan["uv"]:
        assert near[v,u] and not lost[v,u]
        point=cert.eye+cert.rays[v,u]*z[v,u]
        vals.append(dict(uv=[u,v],axial_m=float(z[v,u]),boxes={k:hit(point,c,r,tol)
                    for k,(c,r) in (geometries|{"certified_"+k:v for k,v in controls.items()}|{"physical":true}).items()}))
    pairs[role]=dict(tolerance_mm=1000*tol,pixels=vals)
cert.close()
def delta(a,b):
    return dict(center_mm=float(np.linalg.norm(a[0]-b[0])*1000),
        angle_deg=float(np.rad2deg(np.arccos(np.clip((np.trace(a[1].T@b[1])-1)/2,-1,1)))))
print(json.dumps(dict(cells=pairs,marker_difference=delta(geometries["old"],geometries["live"]),
    certified_difference=delta(controls["old"],controls["live"]),
    marker_vs_truth={k:delta(v,true) for k,v in geometries.items()},
    certified_vs_truth={k:delta(v,true) for k,v in controls.items()}),sort_keys=True,indent=2))
