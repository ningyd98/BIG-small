"""Replay original commands, then observe the native braked motion with cameras denied."""
from collections import defaultdict
from contextlib import ExitStack
from dataclasses import asdict
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np
from scripts.graduation.g1_complete_cv_clearance import camera_encoder_pose

here=Path(__file__).resolve().parent
p=json.loads((here/"plan.json").read_bytes())
for f,h in p["inputs"].items():
    assert sha256(Path(f).read_bytes()).hexdigest()==h,f
spec=importlib.util.spec_from_file_location("original",p["driver"])
d=importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)
rt=Path(p["runtime"]).resolve()
assert Path(d.backend.__file__).resolve().is_relative_to(rt)
for f,h in d.read(rt/"runtime-build.json")["runtime_files_sha256"].items():
    assert d.sha(rt/f)==h
raw=Path(p["raw"])
seal=d.read(raw/"seal.json")
def bound(name):
    f=raw/"g1-lift-grid-04"/name
    assert d.sha(f)==seal[str(f.relative_to(raw))]
    return d.read(f)
reset=bound("native-resets.json")[-1]
params=reset["parameters"]["requested"]
commands=bound("native-commands.json")
index=bound("rgbd-index.json")
assert index["episode_id"]==reset["episode_id"] and len(commands)==343
anchors=defaultdict(list)
for r,l in zip(index["rows"],bound("offline-physics.json")["frame_labels"],strict=True):
    e=r["robot"]
    assert e["frame_id"]==l["frame_id"] and e["checksum_sha256"]==l["checksum_sha256"]
    anchors[e["physics_step"]].append((e,l))
out=Path(p["output"])
out.mkdir(exist_ok=False)
d.save(out/"attempt.json",dict(plan_sha256=d.sha(here/"plan.json"),driver_sha256=d.sha(Path(__file__))))
def deny(*args,**kwargs):
    raise AssertionError("camera access during brake replay")
native=d.backend.MuJoCoPhysicsBackend()
from actuation import paired, snapshot
centers,rotations,loads=[],[],[]
try:
    with ExitStack() as stack:
        for owner,name,func in ((d.backend,"MuJoCoRGBDCamera",deny),(d.mujoco,"Renderer",deny),
                                (type(native),"_update_sensor_frame",lambda self:None)):
            stack.enter_context(patch.object(owner,name,func))
        native.initialize(d.SimulatorConfig(model_path=p["asset"],physics_dt_s=1/240,seed=params["seed"],
                          domain_randomization=False,render_rgb=True,render_depth=True,camera_width=320,camera_height=240))
        native.reset(d.PhysicalScenarioConfig(**(params | {k:d.Pose(**params[k]) for k in ("object_pose","target_region_pose")})))
        original=reset["result"]["physics_state"]
        state=json.loads(json.dumps(asdict(native.current_physics_observation())))
        assert all(state[k]==v for k,v in original.items() if k!="episode_id")
        def send():
            c=commands[native.next_command_sequence-1]
            assert c["physics_step"]==native.total_physics_steps and c["episode_id"]==index["episode_id"]
            if c["command_seq"]==342:
                assert native.next_command_sequence+1==p["limits"]["commands"]==len(commands)
                assert [(x["type"],x["physics_step"]) for x in commands[341:]]==[
                    ("hold_current_joints",2088),("emergency_stop",2088)]

                native.emergency_stop()
                for a,expected in zip(native.command_records[341:],commands[341:],strict=True):
                    assert {k:v for k,v in a.items() if k!="episode_id"}=={k:v for k,v in expected.items() if k!="episode_id"}
            else:
                assert native.next_command_sequence<342
                d.replay_command(native,c)
        checked=0
        for t in range(2089):
            for e,l in anchors[t]:
                while native.next_command_sequence<=e["native_last_command_seq"]:
                    send()
                d.check_anchor(native,e,l)
                assert all(e[k]==v for k,v in camera_encoder_pose(native._model,native._data).items())
                checked+=1
            while native.next_command_sequence<=343 and commands[native.next_command_sequence-1]["physics_step"]==t:
                send()
            if t<2088: native.step()
        assert checked==75 and [c["type"] for c in commands[-3:]]==["hold_current_joints"]*2+["emergency_stop"]
        cases=paired(native,np.array(commands[339]["applied_target_positions_rad"]),np.array(commands[340]["applied_target_positions_rad"]))
        d.save(out/"paired.json", cases)
        for off in range(241):
            if off: native.step()
            s=native.current_physics_observation()
            assert s.estop_engaged and s.physics_step==2088+off and native.next_command_sequence==344
            loads.append(snapshot(native))
            centers.append(native._data.geom_xpos.copy())
            rotations.append(native._data.geom_xmat.copy().reshape(-1,3,3))
        assert native._model.ngeom==93
        d.save(out/"loads.json",loads)
        np.savez(out/"poses.npz",centers=centers,rotations=rotations)
        d.save(out/"receipt.json",dict(checked=checked,steps=s.physics_step,commands=343,poses=d.sha(out/"poses.npz")))
except Exception as exc:
    d.save(out/"failure.json",dict(type=type(exc).__name__,message=str(exc),step=native.total_physics_steps))
    raise
finally:
    try:
        d.save(out/"commands.json",native.command_records)
    finally:
        native.shutdown()
