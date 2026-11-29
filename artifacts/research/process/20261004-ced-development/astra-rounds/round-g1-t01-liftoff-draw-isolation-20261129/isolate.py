"""Isolate the ID8 crossbar in the original multisampled display list."""
import importlib.util
import json
from pathlib import Path
import sys

import mujoco
import numpy as np
from OpenGL import GL

here = Path(__file__).resolve().parent
plan = json.loads((here / "plan.json").read_bytes())
runtime = Path(plan["runtime"]).resolve()
sys.path[:0] = [str(runtime), str(runtime / "src")]
from scripts.graduation.g1_visibility_trials import device
from scripts.graduation.perception_io import pinned, read, sha, write

for path, digest in plan["inputs"].items():
    assert sha(Path(path)) == digest, path
case = Path(plan["case"])
raw = case / "instance"
amendment = read(here / "gpu-amendment.json")
assert sha(here / "plan.json") == amendment["parent_sha256"]
assert sha(Path(amendment["failure_file"])) == amendment["failure_sha256"]
out = Path(amendment["out"])
receipt = read(raw / "receipt.json")
allocation = pinned(case / "allocation.json", receipt["allocation_sha256"])
seal = pinned(raw / "acquisition-seal.json", receipt["capture_sha256"])
local = read(raw / "local-clearance-seal.json")
assert local["acquisition_seal_sha256"] == receipt["capture_sha256"]
rows = pinned(raw / "local-clearance.json", local["local_clearance_sha256"])["rows"]
truth = pinned(raw / "offline-truth.json", seal["truth_sha256"])["samples"]
index = pinned(raw / "pixel-index.json", seal["index_sha256"])
asset = runtime / allocation["case"]["asset_path"]
assert sha(asset) == allocation["asset_sha256"]
spec = importlib.util.spec_from_file_location("rays", plan["ray_helper"])
rays = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rays)
modes = ("full", "without_bar", "bar_only")
steps = (1776, 1784)


def project():
    with device(Path("experiments/results/g1-visibility-pose-repair-20261124")):
        out.mkdir()
        registry = {}
        model = mujoco.MjModel.from_xml_path(str(asset))
        target = model.geom("g1_dual_id8_crossbar").id
        with mujoco.Renderer(model, width=320, height=240) as renderer:
            driver = {name: GL.glGetString(key).decode() for name, key in
                      (("vendor", GL.GL_VENDOR), ("renderer", GL.GL_RENDERER), ("version", GL.GL_VERSION))}
            write(out / "driver.json", driver)
            registry["driver.json"] = sha(out / "driver.json")
            assert "NVIDIA" in driver["vendor"]
            assert renderer._mjr_context.offSamples == 4
            for step in steps:
                frame, = [f for f in index["frames"] if f["physics_step"] == step and f["label"] == "LIFT/feedback"]
                row, = [r for r in rows if r["frame_id"] == frame["frame_id"] and r["phase"] == "FEEDBACK"]
                robot = row["robot"]
                assert robot["camera_encoder_sim_time_s"] == truth[step]["sim_time_s"]
                state = dict(robot=robot, physical=truth[step], time_s=truth[step]["sim_time_s"])
                data, _ = rays.restore(model, state, allocation["geometry"]["camera"])
                for mode in modes:
                    renderer.disable_depth_rendering()
                    renderer.update_scene(data, camera="rgbd")
                    geoms = renderer.scene.geoms
                    bars = [g for g in geoms if g.objtype == mujoco.mjtObj.mjOBJ_GEOM and g.objid == target]
                    assert len(bars) == 1
                    moved = 0
                    for geom in geoms:
                        bar = geom.objtype == mujoco.mjtObj.mjOBJ_GEOM and geom.objid == target
                        if (mode == "without_bar" and bar) or (mode == "bar_only" and not bar):
                            geom.pos[2] -= 1000
                            moved += 1
                    rgb = renderer.render()
                    renderer.enable_depth_rendering()
                    depth = renderer.render()
                    path = out / f"{step}-{mode}.npz"
                    np.savez(path, rgb=rgb, depth=depth, total=len(geoms), moved=moved)
                    registry[path.name] = sha(path)
                    if mode == "full":
                        with np.load(Path(plan["prior_out"]) / f"native-{step}.npz") as archive:
                            assert np.array_equal(rgb, archive["rgb"]) and np.array_equal(depth, archive["metric"])
        write(out / "seal.json", registry)


def readback():
    registry = read(out / "seal.json")
    results = []
    for step in steps:
        with np.load(Path(plan["prior_out"]) / f"native-{step}.npz") as archive:
            for mode in modes:
                path = out / f"{step}-{mode}.npz"
                assert sha(path) == registry[path.name]
                with np.load(path) as frame:
                    depth = frame["depth"]
                    results.append(dict(step=step, mode=mode, allocated_scene_slots=int(frame["total"]),
                        shifted_slots=int(frame["moved"]), center_m=float(depth[120,187]),
                        neighborhood_m=depth[119:122,186:189].tolist(),
                        same_depth_pixels=int(np.count_nonzero(depth == archive["metric"])),
                        same_rgb_pixels=int(np.count_nonzero(np.all(frame["rgb"] == archive["rgb"], axis=2)))))
    print(json.dumps(dict(files=registry, seal_sha256=sha(out/"seal.json"), observations=results), indent=2))


if __name__ == "__main__":
    {"project": project, "read": readback}[sys.argv[1]]()
