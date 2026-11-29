"""Reacquire original native RGB-D on the verified retained-target trajectory."""
import base64
import gzip
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import traceback
from unittest.mock import patch

from OpenGL import GL
from PIL import Image
from cloud_edge_robot_arm.vision.observations import observation_from_sensor_frame
from scripts.graduation.g1_visibility_trials import device

HERE = Path(__file__).resolve().parent
plan = json.loads((HERE/"plan.json").read_bytes())
spec = importlib.util.spec_from_file_location("prefix", plan["previous_driver"])
prefix = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prefix)
read, sha, save = prefix.read, prefix.sha, prefix.save
native_class = prefix.backend.MuJoCoPhysicsBackend
config = prefix.SimulatorConfig
original_reset = native_class.reset


def rgb(frame):
    return Image.open(io.BytesIO(base64.b64decode(frame["rgb_png_base64"]))).convert("RGB").tobytes()


def original_config(**kwargs):
    return config(**(kwargs | dict(render_rgb=True, render_depth=True, camera_width=320, camera_height=240)))


def collect(slot, cut, out):
    source = Path(plan["capture"])/("g1-lift-grid-"+slot)
    archive = read(source/"sensor-receipt.json")
    oldrow, = [r for r in read(source/"rgbd-index.json")["rows"] if r["robot"]["physics_step"]==cut]
    oldframe = json.loads(gzip.decompress((source/oldrow["file"]).read_bytes()))
    states = [json.loads(line) for line in (Path(plan["mechanical"])/slot/"hold.jsonl").read_bytes().splitlines()]
    frames = out/("frames-"+slot)
    frames.mkdir()
    episode = {}

    def reset(native, scenario):
        original_reset(native,scenario)
        episode.update(scene=scenario.scenario_id,episode=native._episode_id,at=native.total_physics_steps)
        assert episode["at"]==0 and episode["episode"]!=archive["episode_id"]
        save(frames/"reset.json",episode)

    def sample(native):
        offset = native.total_physics_steps-cut
        if offset<0 or offset%8:
            return
        assert 0<=offset<=240
        now = json.loads(json.dumps(prefix.asdict(native.current_physics_observation())))
        assert now.pop("episode_id")==episode["episode"]
        assert now == {k:v for k,v in states[offset].items() if k!="episode_id"}
        if offset==0:
            native._rng = prefix.np.random.default_rng(archive["slot"]["depth_seed"])
            native._camera = prefix.backend.MuJoCoRGBDCamera(prefix.mujoco,native._model,width=320,height=240)
            gpu = {k:GL.glGetString(v).decode() for k,v in
                   (("version",GL.GL_VERSION),("vendor",GL.GL_VENDOR),("renderer",GL.GL_RENDERER))}
            assert gpu==archive["renderer"],gpu
            save(frames/"renderer.json",gpu)
        assert native._sensor_noise_std_m==.001
        image = observation_from_sensor_frame(native.capture_sensor_frame(),source="mujoco_camera",png_compress_level=1)
        assert image.episode_id==episode["episode"] and image.scene_id==episode["scene"]
        assert image.sim_time_s==now["sim_time_s"]
        path = frames/f"{offset:03}.json.gz"
        with path.open("xb") as stream:
            stream.write(gzip.compress(image.model_dump_json().encode(),compresslevel=1,mtime=0))
        if offset==0:
            new = image.model_dump(mode="json")
            equal = {key:new[key]==oldframe[key] for key in
                     ("width","height","intrinsics","camera_to_world","depth_convention","calibration_version","valid_mask_base64")}
            equal["decoded_rgb"] = rgb(new)==rgb(oldframe)
            save(frames/"anchor.json",dict(equal=equal,old_sha256=oldrow["file_sha256"],
                 fresh_depth_identical=new["depth_float32_base64"]==oldframe["depth_float32_base64"]))
            assert all(equal.values()),equal

    with (patch.object(prefix,"SimulatorConfig",original_config),
          patch.object(native_class,"reset",reset),patch.object(native_class,"_update_sensor_frame",sample)):
        prefix.run(plan,slot,cut,out/slot)
    assert len(list(frames.glob("*.gz")))==31


if __name__=="__main__":
    assert subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()==plan["baseline"]
    for name,digest in plan["inputs"].items():
        assert sha(Path(name))==digest,name
    rt = Path(plan["runtime"]).resolve()
    assert Path(prefix.backend.__file__).resolve().is_relative_to(rt) and prefix.mujoco.__version__=="3.3.7"
    for name,digest in read(rt/"runtime-build.json")["runtime_files_sha256"].items():
        assert sha(rt/name)==digest,name
    cap = Path(plan["capture"])
    for name,digest in read(cap/"capture-seal.json")["sealed_sha256"].items():
        assert sha(cap/name)==digest,name
    out = Path(plan["output"])
    with device(Path("experiments/results/g1-visibility-pose-repair-20261124")):
        out.mkdir(exist_ok=False)
        save(out/"attempt.json",dict(plan_sha256=sha(HERE/"plan.json"),driver_sha256=sha(Path(__file__))))
        try:
            for slot,cut in plan["cutoffs"].items():
                collect(slot,cut,out)
        except Exception:
            save(out/"first-failure.json",dict(slot=slot,detail=traceback.format_exc()))
            raise
        finally:
            save(out/"seal.json",{str(f.relative_to(out)):sha(f) for f in sorted(out.rglob("*")) if f.is_file()})
