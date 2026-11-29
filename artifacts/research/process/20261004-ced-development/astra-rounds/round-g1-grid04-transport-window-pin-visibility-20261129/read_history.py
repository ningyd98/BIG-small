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
assert len(rows) == len({r["robot"]["frame_id"] for r in rows}) == 113
import importlib.util
spec = importlib.util.spec_from_file_location("geometry",plan["geometry"])
geo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(geo)
model = mujoco.MjModel.from_xml_path(plan["asset"])
table = model.geom("table").id
obj = model.geom("object_geom").id
with np.load(plan["poses"]) as data:
    centers, rotations = data["centers"], data["rotations"]
assert centers.shape == (2609,93,3)
assert np.all(rotations[:,table] == np.eye(3)) and np.all(centers[:,table] == centers[0,table])
top = centers[0,table,2] + model.geom_size[table,2]
geometry, fixtures = {}, {}
with np.load(plan["candidate"]) as data:
    future_c,future_r=data["centers"][:,obj],data["rotations"][:,obj]
assert len(future_c)==249 and np.array_equal(future_c[0],centers[2368,obj])
witnesses=[r for r in read(Path(plan["witness"]))["results"] if r["delay"]==8 and r["band"]=="including_center_ray"]
assert [r["uv"] for r in witnesses]==[[169,120],[169,121],[169,122]]
for witness in witnesses:
    name = str(witness["uv"][1])
    point = np.array(witness["witness"]["world_m"])
    height = point[2]+.00025-top
    assert height>0 and np.all(abs(point[:2]-centers[0,table,:2])+.00025 < model.geom_size[table,:2])
    count = int(np.ceil(height/.0005))
    mid = np.tile(point,(count,1))
    mid[:,2] = top+(np.arange(count)+.5)*height/count
    radius = np.linalg.norm([.00025,.00025,height/(2*count)])
    middle = mid.mean(axis=0)
    bound_radius = height/2 + radius
    gap, inside = .01, []
    for offset,(c,r) in enumerate(zip(future_c,future_r,strict=True)):
        if np.all(abs((point-c)@r)<model.geom_size[obj]):
            inside.append(offset)
    assert witness["witness"]["offset"] in inside
    for c,r in zip(centers[:2369],rotations[:2369],strict=True):
        margins=geo.interior(middle[None],c,r,model.geom_size,model.geom_type)[0]
        near=(margins>=-bound_radius-.01)
        near[table]=False
        if near.any():
            lower=-geo.interior(mid,c[near],r[near],model.geom_size[near],model.geom_type[near]).max(axis=0)-radius
            # Project the entire vertical pin onto each original box's face normals.
            boxes=model.geom_type[near]==geo.BOX
            axes=r[near][boxes]
            local=np.einsum("gi,gij->gj",middle-c[near][boxes],axes)
            projected=np.einsum("i,gij->gj",[.00025,.00025,height/2],abs(axes))
            lower[boxes]=np.maximum(lower[boxes],(abs(local)-projected-model.geom_size[near][boxes]).max(axis=1))
            gap=min(gap,float(lower.min()))
    geometry[name]=dict(prefix_lower_mm=gap*1000,first_stop_center_inside=min(inside,default=None),height_mm=1000*height)
    if gap>0 and inside:
        fixtures[name]=(middle,[.00025,.00025,height/2],point)
color = ET.parse(plan["asset"]).find(".//geom[@name='object_geom']").get("rgba")
records, baseline = [], []
with device(Path("experiments/results/g1-visibility-pose-repair-20261124")):
    for config in ["empty",*fixtures,"foreground"]:
        fixture=None
        if config!="empty":
            if config=="foreground":
                im=RGBDObservation.model_validate_json(gzip.decompress(bound(rows[-1]["file"]).read_bytes()))
                tf=np.asarray(im.camera_to_world).reshape(4,4)
                fx,fy,cx,cy=im.intrinsics
                point=tf[:3,3]+1.2*tf[:3,:3]@np.array([(169-cx)/fx,(120-cy)/fy,1.])
                center,size=point,[.0025]*3
            else:
                center,size,point=fixtures[config]
            fixture=ET.tostring(ET.Element("geom",name="foreground_control",type="box",size=" ".join(map(str,size)), pos=" ".join(map(str,center)),rgba=color,contype="0",conaffinity="0"),encoding="unicode")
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
assert records[-1]["step"]==2368 and all(x["rgb_mismatch"]==0 for x in records)
assert records[-1]["controls"]["foreground"]["separated"]>0
print(json.dumps(dict(geometry=geometry,frames=records),indent=2))
