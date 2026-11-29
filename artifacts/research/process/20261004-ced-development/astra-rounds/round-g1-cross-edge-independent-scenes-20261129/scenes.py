"""Acquire paired static optical controls and cold-score the frozen estimator."""
import ast
import hashlib
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
import mujoco

here=Path(__file__).resolve().parent
p=json.loads((here/"plan.json").read_bytes())
rt=Path(p["runtime"]).resolve()
sys.path[:0]=[str(rt),str(rt/"src")]
from scripts.graduation.perception_io import read,sha,pinned,write
from scripts.graduation.g1_visibility_trials import device
from scripts.graduation.g1_dual_observer import measure_frame
from scripts.graduation.g1_formal_runtime import bind_scene
from scripts.graduation.g1_complete_cv_optical_identity import bind_allocation
from scripts.graduation.g1_clearance_score import verify_generation
from scripts.graduation.g1_complete_cv_calibrate import axial
from scripts.graduation.g1_complete_cv_handoff_optics import _fit_plane,_pixels,_rays,_opposite_edges,CALIBRATION,rigid_pose
from cloud_edge_robot_arm.simulation.config import DepthSource
from cloud_edge_robot_arm.simulation.mujoco.camera import MuJoCoRGBDCamera
from cloud_edge_robot_arm.vision.observations import observation_from_sensor_frame,RGBDObservation
import linecache

for name,h in p["inputs"].items(): assert sha(Path(name))==h
raw=Path(p["case"])/"instance"
receipt=read(raw/"receipt.json")
allocation=pinned(raw.parent/"allocation.json",receipt["allocation_sha256"])
verify_generation(rt,allocation["runtime_build_sha256"])
seal=pinned(raw/"acquisition-seal.json",receipt["capture_sha256"])
truth=pinned(raw/"offline-truth.json",seal["truth_sha256"])["samples"][2672]
assert truth["physics_step"]==2672
geo=allocation["geometry"]
asset=rt/geo["asset_path"]
assert sha(asset)==allocation["asset_sha256"]
out=Path(p["out"])
source=Path(p["previous"]).read_text()
node,=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=="candidate"]
exec(compile(ast.Module([node],type_ignores=[]),p["previous"],"exec"))
def scene_id(i,mode): return f"cross-edge-static-development-{i}-{mode}"
def setup(i):
    dx,dy,dz,yaw=p["offsets_mm_deg"][i]
    angle=np.radians(yaw)
    zrot=np.array([[np.cos(angle),-np.sin(angle),0],[np.sin(angle),np.cos(angle),0],[0,0,1]])
    return np.array(truth["object_geom_position_m"])+np.array([dx,dy,dz])*.001,zrot@np.array(truth["object_geom_rotation_row_major"]).reshape(3,3)
def model_for(center,rot,mode):
    xml=ET.parse(asset).getroot()
    if mode=="covered":
        top=center+rot@np.array([-.13,0,.03505])
        # Centre the screen on the viewing ray 22 mm in front of the print.
        screen=top+(np.array([.35,0,1.4])-top)*(.022/(1.4-top[2]))
        ET.SubElement(xml.find("worldbody"),"geom",name="diagnostic_screen",type="box",size=".065 .067 .002",
                      pos=" ".join(map(str,screen)),rgba=".4 .4 .4 1",contype="0",conaffinity="0")
    body=ET.tostring(xml,encoding="unicode") if mode=="covered" else asset.read_text()
    return mujoco.MjModel.from_xml_string(body),hashlib.sha256(body.encode()).hexdigest()
def acquire():
    with device(Path("experiments/results/g1-visibility-pose-repair-20261124")):
        out.mkdir()
        records=[]
        for i in range(len(p["offsets_mm_deg"])):
            c,r=setup(i)
            for mode in ("clean","covered"):
                model,h=model_for(c,r,mode)
                data=mujoco.MjData(model)
                data.qpos[:9]=truth["joint_positions_rad"]+truth["finger_positions_m"]
                free=model.joint("object_free").qposadr[0]
                data.qpos[free:free+3]=c
                mujoco.mju_mat2Quat(data.qpos[free+3:free+7],r.ravel())
                mujoco.mj_forward(model,data)
                np.testing.assert_allclose(data.geom("object_geom").xpos,c,atol=1e-12,rtol=0)
                np.testing.assert_allclose(data.geom("object_geom").xmat.reshape(3,3),r,atol=1e-12,rtol=0)
                camera=MuJoCoRGBDCamera(mujoco,model,width=320,height=240,depth_source=DepthSource.COLOR_BUFFER)
                sid=scene_id(i,mode)
                try: sensor=camera.capture(data,rng=np.random.default_rng(p["seed0"]+i),noise_std_m=.001,scene_id=sid,episode_id=sid+"-static")
                finally: camera.close()
                frame=observation_from_sensor_frame(sensor,source="mujoco_camera",png_compress_level=1)
                file=out/(sid+".json");file.write_text(frame.model_dump_json())
                records.append(dict(i=i,mode=mode,xml_sha256=h,name=file.name,sha256=sha(file)))
        write(out/"seal.json",records)
def score():
    global identity
    records=read(out/"seal.json")
    assert [(x["i"],x["mode"]) for x in records]==[(i,m) for i in range(6) for m in ("clean","covered")]
    results=[]
    for x in records:
        i,mode=x["i"],x["mode"]; sid=scene_id(i,mode)
        c,r=setup(i)
        file=out/x["name"];assert sha(file)==x["sha256"]
        frame=RGBDObservation.model_validate_json(file.read_bytes())
        assert frame.scene_id==sid and frame.episode_id==sid+"-static" and frame.sim_time_s==0
        descriptor=dict(allocation,case=dict(allocation["case"],scene_id=sid),static_diagnostic_xml=x["xml_sha256"])
        encoded=json.dumps(descriptor,sort_keys=True).encode()
        identity=bind_allocation(encoded,allocation_sha256=hashlib.sha256(encoded).hexdigest(),
            generation_sha256=rt.parent.name,calibration_sha256=allocation["calibration_sha256"],
            asset_sha256=sha(asset),reset_scene_id=sid,reset_episode_id=sid+"-static")
        with bind_scene(sid): marker=measure_frame(frame,geo)
        pose=candidate(frame,marker,0)
        d=dict(**x,observed=marker["observed_ids"],usable=marker["usable_ids"],accepted=pose is not None)
        if pose is not None:
            a,R,C,l=pose
            profile=CALIBRATION["id8_opposite_edges"]
            d.update(center_mm=1000*np.linalg.norm(C-c),angle_deg=np.degrees(np.arccos(np.clip((np.trace(R.T@r)-1)/2,-1,1))),
                     anchor_ratio=float(np.max(abs(R.T@(c+r@l-a))/profile["anchor"])),
                     basis_ratio=float(np.max(abs(R.T@r-np.eye(3))/profile["basis"])))
        if mode=="clean": prev=axial(frame)
        else: d["depth_changed_over_8mm"]=int((abs(axial(frame)-prev)>.008).sum())
        results.append(d)
    print(json.dumps(dict(seal=sha(out/"seal.json"),frames=results),indent=2))
if sys.argv[1]=="acquire": acquire()
elif sys.argv[1]=="score": score()
