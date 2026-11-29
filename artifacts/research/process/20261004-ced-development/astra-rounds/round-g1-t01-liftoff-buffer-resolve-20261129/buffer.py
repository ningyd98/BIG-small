"""Compare the original optical owner tests and first visible geometry on two shutter states."""
import importlib.util
import itertools
import json
import sys
from pathlib import Path

import mujoco
import numpy as np

here=Path(__file__).resolve().parent
plan=json.loads((here/"plan.json").read_bytes())
rt=Path(plan["runtime"]).resolve()
sys.path[:0]=[str(rt),str(rt/"src")]
from scripts.graduation.dynamic_vision_score import frame_from_row
from scripts.graduation.g1_complete_cv_calibrate import BAND,axial
from scripts.graduation.g1_complete_cv_clearance import RobotDepthReference,depth_changes,robot_raster_matches
from scripts.graduation.g1_visibility_trials import device
from scripts.graduation.perception_io import pinned,read,sha,write

for name,digest in plan["inputs"].items():
    assert sha(Path(name))==digest
case=Path(plan["case"]); raw=case/"instance"; out=Path(plan["out"])
receipt=read(raw/"receipt.json")
a=pinned(case/"allocation.json",receipt["allocation_sha256"])
seal=pinned(raw/"acquisition-seal.json",receipt["capture_sha256"])
ls=read(raw/"local-clearance-seal.json")
assert ls["acquisition_seal_sha256"]==receipt["capture_sha256"]
rows=pinned(raw/"local-clearance.json",ls["local_clearance_sha256"])["rows"]
truth=pinned(raw/"offline-truth.json",seal["truth_sha256"])["samples"]
idx=pinned(raw/"pixel-index.json",seal["index_sha256"])
asset=rt/a["case"]["asset_path"]
assert sha(asset)==a["asset_sha256"]
cal=Path(a["calibration_directory"])
m=pinned(cal/"manifest.json",a["calibration_sha256"])["maps"]["table"]
assert sha(cal/m["depth_file"])==m["depth_sha256"]
empty=np.load(cal/m["depth_file"],allow_pickle=False)
geometry=a["geometry"]
camera=geometry["camera"]
sources={}
for k in (1776,1784):
    item,=[f for f in idx["frames"] if f["physics_step"]==k and f["label"]=="LIFT/feedback"]
    row,=[r for r in rows if r["frame_id"]==item["frame_id"] and r["phase"]=="FEEDBACK"]
    frame=frame_from_row(raw,item,idx["episode"],idx["scene"],geometry)
    robot=row["robot"]
    assert robot["checksum_sha256"]==row["checksum_sha256"]==frame.checksum_sha256
    assert robot["camera_encoder_sim_time_s"]==frame.sim_time_s==truth[k]["sim_time_s"]
    assert truth[k]["episode_id"]==frame.episode_id
    sources[k]=(row,frame,item)
from unittest.mock import patch
from mujoco import renderer as impl
from OpenGL import GL

prior_path=here.parent/"round-g1-t01-liftoff-depth-stages-20261129/result.public.json"
prior=read(prior_path)["frames"]
spec=importlib.util.spec_from_file_location("registered_rays",plan["ray_helper"])
rays=importlib.util.module_from_spec(spec)
spec.loader.exec_module(rays)
if sys.argv[1]=="project":
    with device(Path("experiments/results/g1-visibility-pose-repair-20261124")):
        out.mkdir()
        entries={}
        for mode in ("native","single"):
            model=mujoco.MjModel.from_xml_path(str(asset))
            if mode=="single":
                model.vis.quality.offsamples=0
            with mujoco.Renderer(model,width=320,height=240) as renderer:
                for k,(row,frame,item) in sources.items():
                    data,opt=rays.restore(model,dict(robot=row["robot"],physical=truth[k],time_s=frame.sim_time_s),camera)
                    renderer.disable_depth_rendering()
                    renderer.update_scene(data,camera="rgbd")
                    rgb=renderer.render()
                    samples=int(GL.glGetIntegerv(GL.GL_SAMPLES))
                    raw_depth=[]
                    real_read=impl._render.mjr_readPixels
                    def capture(rgb_out,depth_out,rect,context):
                        real_read(rgb_out,depth_out,rect,context)
                        if depth_out is not None:
                            raw_depth.append(depth_out.copy())
                    with patch.object(impl._render,"mjr_readPixels",capture):
                        renderer.enable_depth_rendering()
                        metric=renderer.render()
                    assert len(raw_depth)==1
                    name=f"{mode}-{k}.npz"
                    np.savez(out/name,raw=raw_depth[0],metric=metric,rgb=rgb,near=model.vis.map.znear*model.stat.extent,
                             far=model.vis.map.zfar*model.stat.extent,samples=samples,off_samples=renderer._mjr_context.offSamples)
                    entries[name]=sha(out/name)
        write(out/"seal.json",entries)
    sys.exit()
assert sys.argv[1]=="read"
entries=read(out/"seal.json")
report=[]
for k,(row,frame,item) in sources.items():
    optical,=[x for x in prior if x["step"]==k]
    archive,=[v for v in optical["stages"] if v["matches_saved_depth"]]
    file=Path("experiments/results/g1-t01-liftoff-depth-stages-20261129")/archive["file"]
    assert sha(file)==archive["sha256"]
    with np.load(file) as z:
        historical=z["raw"]
        historical_rgb=z["rgb"]
    for mode in ("native","single"):
        name=f"{mode}-{k}.npz"
        assert sha(out/name)==entries[name]
        with np.load(out/name) as z:
            raw=np.flipud(z["raw"])
            near,far=map(np.float32,(z["near"],z["far"]))
            half=np.float32(0.5)
            c=half*((far+near)/(far-near))-half
            d=half*((np.float32(2)*far*near)/(far-near))
            recomputed=(d/(raw.astype(np.float64)+c)).astype(np.float32)
            assert np.array_equal(z["metric"],recomputed)
            report.append(dict(step=k,mode=mode,off_samples=int(z["off_samples"]),gl_samples_after_rgb=int(z["samples"]),
                same_metric_count=int(np.count_nonzero(z["metric"]==historical)),
                same_rgb_pixels=int(np.count_nonzero(np.all(z["rgb"]==historical_rgb,axis=2))),num_pixels=raw.size,
                normalized_depth=float(raw[120,187]),recomputed_depth_m=float(recomputed[120,187]),
                archived_depth_m=float(historical[120,187]),near_m=float(near),far_m=float(far),file_sha256=entries[name]))
print(json.dumps(dict(seal_sha256=sha(out/"seal.json"),projections=report),indent=2))
