"""Single registered no-render mechanical branch of the historical t02 prefix."""
from collections import defaultdict
from dataclasses import asdict
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import subprocess

from cloud_edge_robot_arm.simulation.models import GripperCommand
from cloud_edge_robot_arm.simulation.mujoco import backend

here = Path(__file__).parent
plan = json.loads((here/"plan.json").read_bytes())
assert subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()==plan["baseline"]
for name,expected in plan["inputs"].items():
    assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==expected,name
rt=Path(plan["runtime"]).resolve()
assert Path(backend.__file__).resolve().is_relative_to(rt)
helper,=[Path(n) for n in plan["inputs"] if n.endswith("/brake-physics-replay.py")]
spec=importlib.util.spec_from_file_location("native_io",helper)
io=importlib.util.module_from_spec(spec)
spec.loader.exec_module(io)
root=Path("experiments/results/g1-complete-cv-repair-20261125/batches/train-full-04/cvfix-t02")
instance=root/"instance"
a=io.read(root/"allocation.json")
xml=rt/a["case"]["asset_path"]
assert io.sha(xml)==a["asset_sha256"]
raw=io.read(instance/"offline-truth.json")["samples"]
clock=io.read(instance/"local-clearance.json")["rows"]
cut=2056
feedback=[r for r in clock if r["skill"]=="LIFT" and r["phase"]=="FEEDBACK"]
assert next(r["physics_step"] for r in feedback if raw[r["physics_step"]]["object_position_m"][2]-raw[0]["object_position_m"][2]>.065)==cut
gate,=[r for r in feedback if r["physics_step"]==cut]
assert gate["status"]=="CLEAR"
commands=defaultdict(list)
for cmd in io.read(instance/"backend-commands.json"):
    commands[cmd["physics_step"]].append(cmd)
out=Path(plan["output"])
out.mkdir(exist_ok=False)
io.write(out/"attempt.json",dict(plan_sha256=io.sha(here/"plan.json"),driver_sha256=io.sha(Path(__file__)),
                               cutoff=cut,feedback_sha256=gate["checksum_sha256"]))
b=io.init(xml,raw[0],a)
try:
    residual={}
    with (out/"prefix.jsonl").open("x") as stream:
        for step in range(cut+1):
            io.compare(b,raw[step],residual)
            assert max(residual.values())<=1e-9,(step,residual)
            actual=b.current_physics_observation()
            assert [list(p) for p in actual.contact_pairs]==raw[step]["contact_pairs"],step
            stream.write(json.dumps(dict(step=step,clock=actual.sim_time_s,command_count=len(b._command_records)))+"\n")
            if step==cut:
                break
            for cmd in commands[step]:
                if cmd["type"]=="gripper" and cmd["accepted"]:
                    b.apply_gripper_command(GripperCommand(open=cmd["target_open"]))
                else:
                    io.actuate(b,cmd)
            b.step()
    before=len(b._command_records)
    assert before==sum(cmd["accepted"] for k,cmds in commands.items() if k<cut for cmd in cmds)
    assert not b._config.render_rgb and not b._config.render_depth and not b.estop_engaged
    prior = Path("cache/research/raw/20261129-g1-t02-early-native-hold-01")
    assert io.sha(out/"prefix.jsonl")==io.sha(prior/"prefix.jsonl")
    command = b._command_records[-1]
    target = list(b._target_positions)
    assert command["type"]=="joint_target" and command["accepted"] and not b._pending_joint_targets
    assert command["applied_target_positions_rad"] == target
    assert tuple(target) == b.get_joint_command_state().positions_rad
    initial_delta = [t-float(q) for t,q in zip(target,b._data.qpos[:7],strict=True)]
    reason="WINDOW_COMPLETE"
    with (out/"hold.jsonl").open("x") as stream:
        for offset in range(241):
            assert len(b._command_records)==before and list(b._target_positions)==target
            obs=asdict(b.current_physics_observation())
            assert obs["physics_step"]==cut+offset
            stream.write(json.dumps(obs,separators=(",",":"),allow_nan=False)+"\n")
            pairs={tuple(sorted(p)) for p in obs["contact_pairs"]}
            expected={tuple(sorted((f,"object_geom"))) for f in ("left_finger_geom","right_finger_geom")}
            if pairs!=expected or obs["estop_engaged"]:
                reason="CONTACT_OR_STOP";break
            if math.dist(obs["tcp_position_m"][:2],raw[1504]["tcp_position_m"][:2])>.001:
                reason="LIFT_CORRIDOR";break
            if offset<240:b.step()
    io.write(out/"receipt.json",dict(reason=reason,prefix_commands=before,residual=residual,retained=command,initial_target_minus_measured_rad=initial_delta,
        hold_steps=offset,files={n:io.sha(out/n) for n in ("attempt.json","prefix.jsonl","hold.jsonl")}))
finally:
    b.shutdown()
