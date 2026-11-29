"""Replay the candidate entry and measure its full lift and nine native braking phases."""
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
entry_state=trace["frames"][0]["state"]
entry_step=entry_state["physics_step"]
assert entry_step==1504 and trace["frames"][0]["status"]=="CLEAR" and len(trace["before_integrations"])==136
audit=pinned(raw/"online-audit.json",seal["audit_sha256"])
source,=[item for item in audit if item.get("frame_id")==trace["frames"][0]["frame_id"] and item.get("phase")=="PRE" and item.get("target_pose")]
target=source["target_pose"]
assert len([cmd for step in commands if step<entry_step for cmd in commands[step]])==entry_state["command_count"]==233
from types import SimpleNamespace
from scripts.graduation.g1_lift55_qualification import LiftTrace
import mujoco

for stop in range(1640,1649):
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
            if k <= 1640:
                assert all(row[key] == truth[k][key] for key in fields), (stop,k)
            if k == 1640:
                assert LiftTrace.state(SimpleNamespace(backend=b,signature=native.SIG)) == trace["frames"][-1]["state"]
            if k >= 1640:
                rows.append(dict(step=k,tcp=row["tcp_position_m"],center=row["object_geom_position_m"],
                    tcp_rotation=b._data.site("tcp").xmat.reshape(3,3).tolist(), bottom_m=row["object_bottom_z_m"],table_m=row["table_top_m"],joint_ranges=row["joint_ranges_rad"], rotation=row["object_geom_rotation_row_major"], contacts=row["contact_pairs"],
                    q=b._data.qpos.tolist(), dq=b._data.qvel.tolist(), applied_ctrl=b._data.ctrl.tolist(),
                    object_speed=row["object_linear_velocity_m_s"], closed=not b._gripper_open))
            if k == stop+240:
                break
            if k == entry_step:
                actual=LiftTrace.state(SimpleNamespace(backend=b,signature=native.SIG))
                assert actual==entry_state
                tcp=b.get_tcp_pose()
                quat=np.empty(4)
                mujoco.mju_mat2Quat(quat,b._data.site("tcp").xmat)
                packet=dict(step=k,target=target,command_seq=b.next_command_sequence-1,
                    source_sha256=sha(raw.parent/"lift-qualification-trace.json"),
                    robot=dict(joint_positions_rad=b._data.qpos[:7].tolist(),joint_velocities_rad_s=b._data.qvel[:7].tolist(),
                        tcp_position_m=[tcp.x,tcp.y,tcp.z],tcp_quaternion_wxyz=quat.tolist(),
                        finger_positions_m=b._data.qpos[7:9].tolist(),finger_velocities_m_s=b._data.qvel[7:9].tolist(),
                        **native.camera_encoder_pose(b._model,b._data)),
                    drive=dict(entry_target_rad=actual["ctrl"][:7],entry_finger_target_m=actual["ctrl"][7:9],
                        entry_effective_arm_goal_rad=actual["arm_target"],entry_native_arm_velocity_rad_s=list(b.get_joint_command_state().velocity_rad_s)))
                ref = native.QualificationLiftReference(b,[tcp.x,tcp.y,tcp.z],
                    [target[axis] for axis in "xyz"],quat,
                    control_steps=5,timeout_s=8,max_velocity=0.5,max_acceleration=5/3,initialize_load_from_feedback=False)
                proof = hashlib.sha256()
                for array in (ref.positions,ref.velocities,ref.accelerations):
                    proof.update(np.asarray(array,dtype="<f8").tobytes())
                write(directory/"entry.json",dict(packet=packet,array_sha256=proof.hexdigest()))
                angles = b._data.qpos[:7].copy()
                velocity = np.zeros(7)
            if k < entry_step:
                for command in commands[k]:
                    native.replay_command(b,command)
            elif k < stop and (k-entry_step)%5 == 0:
                dt = 5/240
                goal = ref.joint_target(k-entry_step,5)
                desired = np.clip((goal-angles)/dt,-0.5,0.5)
                velocity += np.clip(desired-velocity,-(5/3)*dt,(5/3)*dt)
                angles += velocity*dt
                assert np.all(angles>=b._model.jnt_range[:7,0]+0.001) and np.all(angles<=b._model.jnt_range[:7,1]-0.001)
                b.apply_joint_targets(native.JointCommand(positions=angles.tolist(),max_velocity=0.5))
            if k == stop:
                b.hold_current_joints()
                hold = b.command_records[-1]
                assert hold["accepted"] and hold["physics_step"] == stop and hold["target_positions_rad"] == row["joint_positions_rad"]
                assert not b._pending_joint_targets and not b._gripper_open
            assert b.step(1).physics_steps == 1
            if entry_step <= k < stop:
                ref.observe_step()
        assert b.command_records[-1] == hold
    write(directory/"trajectory.json",dict(hold=hold,rows=rows))
write(out/"seal.json",{p.relative_to(out).as_posix():sha(p) for p in sorted(out.glob("*/*.json"))})
