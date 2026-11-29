"""Record native ctrl at the exact post-step pre-command shutter phase."""
from dataclasses import asdict
import json
from pathlib import Path
import subprocess
import sys
import traceback
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"round-g1-four-placement-retained-dwell-20261129"))
import probe

plan=probe.read(HERE/"plan.json")
assert subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()==plan["baseline"]
for f,h in plan["inputs"].items():
    assert probe.sha(Path(f))==h,f
rt=Path(plan["runtime"]).resolve()
assert Path(probe.backend.__file__).resolve().is_relative_to(rt) and probe.mujoco.__version__=="3.3.7"
for f,h in probe.read(rt/"runtime-build.json")["runtime_files_sha256"].items():
    assert probe.sha(rt/f)==h,f
for root,key in [(Path(plan["capture"]),"capture-seal.json"),(Path(plan["camera_raw"]),"seal.json")]:
    seal=probe.read(root/key)
    for f,h in seal.get("sealed_sha256",seal).items():
        assert probe.sha(root/f)==h,f
out=Path(plan["output"])
out.mkdir(exist_ok=False)
probe.save(out/"attempt.json",dict(plan=probe.sha(HERE/"plan.json"),driver=probe.sha(Path(__file__))))
cfg=probe.SimulatorConfig


def original_config(**kw):
    return cfg(**(kw|dict(render_rgb=True,render_depth=True,camera_width=320,camera_height=240)))


def deny(*args,**kwargs):
    raise RuntimeError("unexpected sensor access")


for key,cut in plan["cutoffs"].items():
    folder=Path(plan["camera_raw"])/("g1-lift-grid-"+key)
    index=probe.read(folder/"rgbd-index.json")["rows"]
    targets={r["robot"]["physics_step"]:r["robot"] for r in index if r["skill"]=="LIFT"}
    history=[json.loads(b) for b in (Path(plan["mechanical"])/key/"hold.jsonl").read_bytes().splitlines()]
    drives={}
    def snapshot(native):
        assert native._camera is None
        tick=native.total_physics_steps
        if tick>=cut:
            state=json.loads(json.dumps(asdict(native.current_physics_observation())))
            prior=history[tick-cut]
            assert all(v==prior[k] for k,v in state.items() if k!="episode_id")
        if tick not in targets:
            return
        robot=targets[tick]
        assert native.next_command_sequence-1==robot["native_last_command_seq"]
        assert native._data.time==robot["sim_time_s"]
        assert native._data.qpos[:9].tolist()==robot["joint_positions_rad"]+robot["finger_positions_m"]
        assert native._data.qvel[:9].tolist()==robot["joint_velocities_rad_s"]+robot["finger_velocities_m_s"]
        drives[tick]=dict(step=tick,time=native._data.time,seq=robot["native_last_command_seq"],
                          ctrl=native._data.ctrl[:9].tolist(),goal=native._target_positions.tolist(),
                          source_frame_id=robot["frame_id"])
    try:
        with (patch.object(probe,"SimulatorConfig",original_config),patch.object(probe.backend,"MuJoCoRGBDCamera",deny),
              patch.object(probe.backend.MuJoCoPhysicsBackend,"_update_sensor_frame",snapshot)):
            probe.run(plan,key,cut,out/key)
        assert set(drives)==set(targets)
        probe.save(out/key/"drive.json",drives)
    except Exception:
        probe.save(out/"first-failure.json",dict(slot=key,detail=traceback.format_exc()))
        raise
probe.save(out/"seal.json",{str(f.relative_to(out)):probe.sha(f) for f in sorted(out.rglob("*")) if f.is_file()})
