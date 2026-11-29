"""Use the original pose selection with a counted, camera-free sensor boundary."""
from contextlib import ExitStack
import importlib.util
import subprocess
from pathlib import Path
from unittest.mock import patch
import json
import traceback

HERE = Path(__file__).resolve().parent
study = json.loads((HERE/"plan.json").read_bytes())
import hashlib
from scripts.graduation.g1_complete_cv_clearance import camera_encoder_pose
for f,h in study["inputs"].items():
    assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h,f
plan = json.loads(Path(study["mechanical_plan"]).read_bytes())
plan["output"] = study["output"]
spec = importlib.util.spec_from_file_location("prefix", plan["previous_driver"])
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)
assert subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()==study["baseline"]
for name, digest in plan["inputs"].items():
    assert probe.sha(Path(name)) == digest, name
rt = Path(plan["runtime"]).resolve()
assert Path(probe.backend.__file__).resolve().is_relative_to(rt)
assert probe.mujoco.__version__ == "3.3.7"
for name, digest in probe.read(rt/"runtime-build.json")["runtime_files_sha256"].items():
    assert probe.sha(rt/name)==digest,name
cap = Path(plan["capture"])
for name, digest in probe.read(cap/"capture-seal.json")["sealed_sha256"].items():
    assert probe.sha(cap/name)==digest,name
out = Path(plan["output"])
out.mkdir(exist_ok=False)
probe.save(out/"attempt.json",dict(plan_sha256=probe.sha(HERE/"plan.json"),driver_sha256=probe.sha(Path(__file__))))
config = probe.SimulatorConfig


def original_config(**kwargs):
    return config(**(kwargs | dict(render_rgb=True,render_depth=True,camera_width=320,camera_height=240)))


for slot, cut in plan["cutoffs"].items():
    counts = dict(updates=0,capture_attempts=0)

    def deny(*args, **kwargs):
        counts["capture_attempts"] += 1
        raise RuntimeError("camera access during isolated physics probe")

    encoders = []

    def skip(native):
        assert native._camera is None
        tick = counts["updates"]
        if tick >= cut and (tick-cut)%8==0:
            encoders.append(dict(step=tick, **camera_encoder_pose(native._model,native._data)))
        counts["updates"] += 1

    try:
        with ExitStack() as stack:
            for owner, name, callback in (
                (probe,"SimulatorConfig",original_config),
                (probe.backend,"MuJoCoRGBDCamera",deny),
                (probe.mujoco,"Renderer",deny),
                (probe.mujoco,"mjr_render",deny),
                (probe.backend.MuJoCoPhysicsBackend,"_update_sensor_frame",skip),
                (probe.backend.MuJoCoPhysicsBackend,"capture_sensor_frame",deny),
                (probe.backend.MuJoCoPhysicsBackend,"capture_sensor_frame_with_instances",deny),
                (probe.backend.MuJoCoPhysicsBackend,"_capture_cached_observed",deny),
            ):
                stack.enter_context(patch.object(owner,name,callback))
            probe.run(plan,slot,cut,out/slot)
        probe.save(out/"encoders.json", encoders)
        r = probe.read(out/slot/"receipt.json")
        assert counts == dict(updates=cut+r["hold_steps"]+1,capture_attempts=0)
        probe.save(out/slot/"sensor-counts.json",counts)
    except Exception:
        probe.save(out/"first-failure.json",dict(slot=slot,counts=counts,detail=traceback.format_exc()))
        raise
