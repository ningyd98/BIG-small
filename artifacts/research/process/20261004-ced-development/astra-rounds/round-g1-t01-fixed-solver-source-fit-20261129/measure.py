"""Replay the exact LIFT prefix up to each of nine brake command phases."""
import hashlib
import importlib.util
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

here = Path(__file__).resolve().parent
plan = json.loads((here / "plan.json").read_bytes())
repo = Path.cwd()
runtime = (repo / plan["runtime"]).resolve()
sys.path[:0] = [str(runtime), str(runtime / "src")]
from scripts.graduation.g1_clearance_score import verify_generation
from scripts.graduation.g1_complete_cv_geometry import Model
from scripts.graduation.g1_complete_cv_motion import MotionGeometry
from scripts.graduation.g1_complete_cv_payload import tcp_directions
from scripts.graduation.perception_io import pinned, read, sha, write

for name,digest in plan["inputs"].items():
    assert sha(Path(name)) == digest
verify_generation(runtime, plan["inputs"][plan["runtime"] + "/runtime-build.json"])
file = here.parent / "round-g1-t01-lift-entry-force-cache-20261126/replay_entry_cache.py"
spec = importlib.util.spec_from_file_location("native_prefix", file)
native = importlib.util.module_from_spec(spec)
spec.loader.exec_module(native)
assert native.ROOT == runtime
raw = Path(plan["case"]) / "instance"
receipt = read(raw/"receipt.json")
allocation = pinned(raw.parent/"allocation.json",receipt["allocation_sha256"])
seal = pinned(raw/"acquisition-seal.json",receipt["capture_sha256"])
truth = pinned(raw/"offline-truth.json",seal["truth_sha256"])["samples"]
trace = read(raw.parent/"lift-qualification-trace.json")
commands = defaultdict(list)
for c in pinned(raw/"backend-commands.json",receipt["full_commands_sha256"]):
    commands[c["physics_step"]].append(c)
events = pinned(raw/"reset-observed.json",receipt["reset_sha256"])
scenario = events[0]["parameters"]["requested"].copy()
for k in ("object_pose","target_region_pose"):
    scenario[k] = native.Pose(**scenario[k])
asset = runtime / allocation["case"]["asset_path"]
model = MotionGeometry(Model(asset))
out = Path(plan["output"])
out.mkdir()
write(out/"fit-binding.json",dict(candidate_sha256=sha(here/"candidate.json")))
fields = ("joint_positions_rad","joint_velocities_rad_s","finger_positions_m","finger_velocities_m_s",
          "tcp_position_m","object_geom_position_m","object_geom_rotation_row_major","contact_pairs")
before = {s["physics_step"]:s for s in trace["before_integrations"]}
for stop in range(1688,1697):
    label = str(stop)
    directory = out / label
    directory.mkdir()
    b = native.RegisteredAssemblyBackend(directory, allocation["case"])
    b.initialize(native.SimulatorConfig(model_path=str(asset),seed=allocation["case"]["visual_seed"],
        physics_dt_s=1/240,render_rgb=True,render_depth=True,domain_randomization=False))
    rows = []
    with native.no_render_context()(b,b.shutdown):
        b.reset(native.PhysicalScenarioConfig(**scenario))
        assert read(directory/"assembly-reset.json") == read(raw/"assembly-reset.json")
        assert b._model.opt.noslip_iterations == 5
        for k in range(stop+241):
            row = native.plain(b.current_physics_observation())
            if k <= stop:
                assert all(row[key] == truth[k][key] for key in fields), (stop,k)
            if k >= 1688:
                rows.append(dict(step=k,tcp=row["tcp_position_m"],center=row["object_geom_position_m"],
                    rotation=row["object_geom_rotation_row_major"], contacts=row["contact_pairs"],
                    q=b._data.qpos.tolist(), dq=b._data.qvel.tolist(), applied_ctrl=b._data.ctrl.tolist(),
                    object_speed=row["object_linear_velocity_m_s"], closed=not b._gripper_open))
            if k == stop+240:
                break
            if k < stop:
                for command in commands[k]:
                    native.replay_command(b,command)
            if k == stop:
                b.hold_current_joints()
                hold = b.command_records[-1]
                assert hold["accepted"] and hold["physics_step"] == stop and hold["target_positions_rad"] == row["joint_positions_rad"]
                assert not b._pending_joint_targets and not b._gripper_open
            def check_drive(event):
                if k < stop and k in before:
                    assert native.packed(b).tolist() == before[k]["integration"]
                    assert list(event.control_rad)+list(event.finger_control_targets_m) == before[k]["ctrl"]
            with b.observe_actuator_steps(check_drive):
                assert b.step(1).physics_steps == 1
        assert b.command_records[-1] == hold
    write(directory/"trajectory.json",dict(hold=hold,rows=rows))
write(out/"seal.json",{str(k):sha(out/str(k)/"trajectory.json") for k in range(1688,1697)})
