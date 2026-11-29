"""Read sealed G1 poses and compare two offscreen depth reference configurations."""
import hashlib
import json
from pathlib import Path

import mujoco
import numpy as np
from scripts.graduation.g1_complete_cv_carried_surface import CarriedSurface
from scripts.graduation.g1_visibility_trials import device


def read(path):
    return json.loads(path.read_bytes())


def verify(path, digest):
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, path


here = Path(__file__).resolve().parent
plan = read(here / "plan.json")
for name, digest in plan["inputs"].items():
    verify(Path(name), digest)
previous = here.parent / "round-g1-grid04-2056-surface-identity-20261129"
sources = read(previous / "plan.json")
old = read(previous / "result.public.json")
results = []
with device(Path("experiments/results/g1-visibility-pose-repair-20261124")):
    scene = CarriedSurface(Path(sources["asset"]))
    try:
        for configuration in ("original", "zero_samples"):
            if configuration == "zero_samples":
                scene.renderer.close()
                scene.model.vis.quality.offsamples = 0
                scene.renderer = mujoco.Renderer(scene.model, height=240, width=320)
            samples = scene.renderer._mjr_context.offSamples
            assert samples > 0 if configuration == "original" else samples == 0
            for branch in ("dwell", "motion"):
                root = Path(sources[branch])
                verify(root / "seal.json", sources["inputs"][str(root / "seal.json")])
                seal = read(root / "seal.json")
                def sealed(name):
                    key = "g1-lift-grid-04/" + name
                    verify(root / key, seal[key])
                    return read(root / key)
                ref, = [x for x in old[branch] if x["tick"] == 2056]
                label, = [x for x in sealed("offline-physics.json")["frame_labels"]
                          if x["frame_id"] == ref["frame"]]
                enc, = [x["robot"] for x in sealed("rgbd-index.json")["rows"]
                        if x["robot"]["frame_id"] == ref["frame"]]
                assert enc["physics_step"] == label["physics_step"] == 2056
                renderer = scene.renderer
                renderer.disable_segmentation_rendering()
                _, depth = scene.project(label["center_m"], label["rotation"],
                                         enc["camera_joint_positions_rad"], enc["camera_finger_positions_m"])
                if configuration == "original":
                    assert np.array_equal(depth[116:119, 204:207], ref["physical"]["raster_patch_m"])
                renderer.enable_segmentation_rendering()
                ids = renderer.render()
                obj, kind = map(int, ids[117, 205])
                results.append(dict(configuration=configuration, samples=samples, branch=branch,
                                    depth_mm=float(depth[117, 205])*1000,
                                    ray_mm=ref["physical"]["ray_m"]*1000, object_id=obj, object_type=kind,
                                    name=mujoco.mj_id2name(scene.model, kind, obj) if kind >= 0 else None))
    finally:
        scene.close()
print(json.dumps(results, indent=2))
