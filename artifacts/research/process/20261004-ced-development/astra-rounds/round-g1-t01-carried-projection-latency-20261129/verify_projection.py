"""Compare the original and deferred carried check on the same archived t01 feedback."""
import base64
import importlib.util
import json
import sys
from pathlib import Path
from time import perf_counter_ns
from unittest.mock import patch

import numpy as np
from scripts.graduation.g1_complete_cv_carried_surface import CarriedSurface
from scripts.graduation.g1_visibility_trials import device

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "round-g1-t01-lift55-optical-first-stop-20261126"))
import first_stop_readback as archive

allocation, _, _, sources = archive.bound_sources()
row, frame, _ = sources[1848]
pose = row["evidence"]["payload_observation"]["pose"]
robot = row["robot"]
args = (frame, pose, robot["camera_joint_positions_rad"], robot["camera_finger_positions_m"])
asset = Path(allocation["geometry"]["asset_path"])
assert archive.sha(asset) == allocation["asset_sha256"]
generation = allocation["runtime_build_sha256"]
base = archive.RAW.parents[3] / "builds" / generation / "runtime-source"
old = base / "scripts/graduation/g1_complete_cv_carried_surface.py"
parent = archive.read(here / "plan.json")["inputs"]
assert archive.sha(old) == parent[str(old.relative_to(base))]
spec = importlib.util.spec_from_file_location("original_carried", old)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
uv = row["evidence"]["depth"]["unmatched_pixels_uv"]
assert uv == [[173, 130]]
results = {}
with device(Path("experiments/results/g1-visibility-pose-repair-20261124")):
    for key, cls, options in [("original", module.CarriedSurface, {}), ("candidate", CarriedSurface, {"defer_projection": True})]:
        start = perf_counter_ns()
        checker = cls(asset, **options)
        try:
            with patch.object(checker, "project", wraps=checker.project) as project:
                flags, evidence = checker.explain(*args, uv)
                elapsed = (perf_counter_ns() - start) / 1e6
                assert evidence == row["evidence"]["depth"]["carried_surface_evidence"] and not flags.any()
                assert project.call_count == (1 if key == "original" else 0)
                results[key] = dict(first_call_including_constructor_ms=elapsed, projections=project.call_count, evidence=evidence)
                if key == "candidate":
                    assert checker.renderer is None
            # Sample the centers of the registered solid faces plus adjacent interior pixels.
            tf = np.array(frame.camera_to_world).reshape(4, 4)
            c = np.array([b.c for b in checker.boxes]) @ np.array(pose["rotation"]).T + pose["center_m"]
            xyz = (c - tf[:3, 3]) @ tf[:3, :3]
            fx, fy, cx, cy = frame.intrinsics
            centers = np.rint(xyz[:, :2] / xyz[:, 2:] * [fx, fy] + [cx, cy]).astype(int)
            pixels = np.unique(np.concatenate([centers + [x, y] for x in (-2, 0, 2) for y in (-2, 0, 2)]), axis=0)
            accepted = []
            for chunk in np.array_split(pixels, (len(pixels) + 31) // 32):
                f, _ = checker.explain(*args, chunk)
                accepted.extend(chunk[f].tolist())
            assert accepted
            results[key]["archived_positive_pixels"] = accepted
            altered = np.frombuffer(base64.b64decode(frame.depth_float32_base64), "<f4").copy().reshape(frame.height, frame.width)
            u, v = accepted[0]
            altered[v, u] -= 0.02
            changed = frame.model_copy(update={"depth_float32_base64": base64.b64encode(altered.tobytes()).decode()})
            f, _ = checker.explain(changed, *args[1:], [[u, v]])
            assert not f.any()
            results[key]["depth_control_rejected_uv"] = [u, v]
        finally:
            checker.close()
assert results["candidate"]["archived_positive_pixels"] == results["original"]["archived_positive_pixels"]
print(json.dumps(results, indent=2))
