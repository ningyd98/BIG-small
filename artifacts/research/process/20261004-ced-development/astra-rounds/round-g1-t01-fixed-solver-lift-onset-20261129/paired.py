"""Paired mechanical replay with and without the new LIFT setpoints."""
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
fields = ("joint_positions_rad","joint_velocities_rad_s","finger_positions_m","finger_velocities_m_s",
          "tcp_position_m","object_geom_position_m","object_geom_rotation_row_major","contact_pairs")
before = {s["physics_step"]:s for s in trace["before_integrations"]}
for label in ("A","B"):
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
        for k in range(1721):
            if k == 1632:
                native.entry_phase(b.command_records)
                assert native.packed(b).tolist() == trace["frames"][0]["state"]["integration"]
                assert not b._pending_joint_targets
            row = native.plain(b.current_physics_observation())
            if k <= 1632 or label == "A":
                assert all(row[key] == truth[k][key] for key in fields), (label,k)
            if k >= 1632:
                state = np.zeros((1,39))
                state[0,:7] = row["joint_positions_rad"]
                state[0,7:14] = row["joint_velocities_rad_s"]
                state[0,14:16] = row["finger_positions_m"]
                rate,_ = tcp_directions(model,state)
                rows.append(dict(step=k,tcp=row["tcp_position_m"],object_center=row["object_geom_position_m"],
                    rate_mm_s=(1000*rate[0]).tolist(),contacts=row["contact_pairs"],count=len(b.command_records)))
            if k == 1720:
                break
            if k < 1632 or label == "A":
                for command in commands[k]:
                    native.replay_command(b,command)
            def check_drive(event):
                if label == "A" and k in before:
                    assert native.packed(b).tolist() == before[k]["integration"]
                    assert list(event.control_rad)+list(event.finger_control_targets_m) == before[k]["ctrl"]
            with b.observe_actuator_steps(check_drive):
                assert b.step(1).physics_steps == 1
    write(directory/"trajectory.json",rows)
write(out/"seal.json",{label:sha(out/label/"trajectory.json") for label in ("A","B")})
