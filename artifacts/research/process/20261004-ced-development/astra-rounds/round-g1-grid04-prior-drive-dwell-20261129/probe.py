"""Replay each native command up to its registered shutter and retain the last drive."""
from collections import defaultdict
from dataclasses import asdict
import hashlib
import json
import math
from pathlib import Path
import subprocess

import mujoco
import numpy as np
from cloud_edge_robot_arm.contracts import Pose
from cloud_edge_robot_arm.simulation.config import SimulatorConfig
from cloud_edge_robot_arm.simulation.models import GripperCommand, JointCommand, PhysicalScenarioConfig
from cloud_edge_robot_arm.simulation.mujoco import backend

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, obj):
    with path.open("x") as stream:
        json.dump(obj, stream, sort_keys=True, allow_nan=False)
        stream.write("\n")


def check_anchor(native, robot, label):
    obs = asdict(native.current_physics_observation())
    assert obs["physics_step"] == robot["physics_step"] == label["physics_step"]
    assert obs["sim_time_s"] == robot["sim_time_s"]
    assert native.next_command_sequence - 1 == robot["native_last_command_seq"]
    for key in ("joint_positions_rad", "joint_velocities_rad_s", "finger_positions_m",
                "finger_velocities_m_s", "tcp_position_m"):
        np.testing.assert_allclose(obs[key], robot[key], atol=1e-10, rtol=0, err_msg=key)
    np.testing.assert_allclose(obs["object_geom_position_m"], label["center_m"], atol=1e-10, rtol=0)
    np.testing.assert_allclose(np.reshape(obs["object_geom_rotation_row_major"], (3, 3)),
                               label["rotation"], atol=1e-10, rtol=0)
    assert [sorted(pair) for pair in obs["contact_pairs"]] == label["touching"]


def replay_command(native, cmd):
    assert cmd["accepted"] and not cmd["after_emergency_stop"]
    if cmd["type"] == "joint_target":
        native.apply_joint_targets(JointCommand(positions=cmd["target_positions_rad"]))
    elif cmd["type"] == "gripper":
        native.apply_gripper_command(GripperCommand(open=cmd["target_open"]))
    else:
        assert cmd["type"] == "hold_current_joints"
        native.hold_current_joints()
    actual = native.command_records[-1]
    assert {k: v for k, v in actual.items() if k != "episode_id"} == {
        k: v for k, v in cmd.items() if k != "episode_id"}


def run(plan, slot, cut, folder):
    source = Path(plan["capture"]) / ("g1-lift-grid-" + slot)
    resets = read(source/"native-resets.json")
    params = resets[-1]["parameters"]["requested"]
    assert [r["phase"] for r in resets] == ["BEGIN", "END"] and resets[-1]["error"] is None
    index = read(source/"rgbd-index.json")
    assert index["episode_id"] == resets[-1]["episode_id"]
    original = read(source/"native-commands.json")
    anchors = defaultdict(list)
    for row, label in zip(index["rows"], read(source/"offline-physics.json")["frame_labels"], strict=True):
        robot = row["robot"]
        assert (label["frame_id"], label["checksum_sha256"]) == (robot["frame_id"], robot["checksum_sha256"])
        anchors[robot["physics_step"]].append((robot, label))
    lift = next(row["robot"] for row in index["rows"] if row["skill"] == "LIFT")
    limit = anchors[cut][-1][0]["native_last_command_seq"]
    commands = defaultdict(list)
    for seq, cmd in enumerate(original[:limit], 1):
        assert cmd["command_seq"] == seq and cmd["episode_id"] == index["episode_id"]
        commands[cmd["physics_step"]].append(cmd)
    folder.mkdir()
    native = backend.MuJoCoPhysicsBackend()
    try:
        native.initialize(SimulatorConfig(model_path=plan["xml"], physics_dt_s=1/240,
                          seed=params["seed"], domain_randomization=False, render_rgb=False, render_depth=False))
        native.reset(PhysicalScenarioConfig(**(params | {k: Pose(**params[k]) for k in ("object_pose", "target_region_pose")})))
        obs = asdict(native.current_physics_observation())
        expected = resets[-1]["result"]["physics_state"]
        assert json.loads(json.dumps({k:obs[k] for k in expected if k!="episode_id"})) == {
            k:v for k,v in expected.items() if k!="episode_id"}
        checks = 0
        for tick in range(cut+1):
            queue = iter(commands[tick])
            for robot, label in anchors[tick]:
                while native.next_command_sequence-1 < robot["native_last_command_seq"]:
                    replay_command(native, next(queue))
                check_anchor(native, robot, label)
                checks += 1
            for cmd in queue:
                replay_command(native, cmd)
            if tick < cut:
                native.step()
        target = list(native._target_positions)
        assert native.next_command_sequence == limit+1 and not native._pending_joint_targets
        assert original[limit-1]["type"] == "joint_target"
        assert original[limit-1]["applied_target_positions_rad"] == target
        live=Path(plan["old_live"])
        seal=read(live/"seal.json")
        def bound(name):
            f=live/"g1-lift-grid-04"/name
            assert sha(f)==seal[str(f.relative_to(live))]
            return read(f)
        gate_records=bound("actual-gates.json")["checks"]
        feedback=[r for r in gate_records if r["phase"]=="FEEDBACK" and r["step"]<=cut]
        assert [r["step"] for r in feedback[-2:]]==[cut-8,cut]
        assert all(r["rise_lower_m"]>.05 and r["verdict"]["status"]=="CLEAR" and
                   r["verdict"]["payload_observation"]["relation"]=="held" for r in feedback[-2:])
        r=feedback[-1]
        assert r["two_consecutive"] and r["command_seq"]==limit==340
        pose=r["verdict"]["payload_observation"]["pose"]
        enc,=[row["robot"] for row in bound("rgbd-index.json")["rows"] if row["robot"]["frame_id"]==r["frame_id"]]
        assert enc["checksum_sha256"]==pose["checksum_sha256"]==r["checksum"]
        history=native.command_records[-2:]
        assert [c["command_seq"] for c in history]==[339,340]
        assert all(c["type"]=="joint_target" and c["accepted"] for c in history)
        previous=history[0]
        assert previous["applied_target_positions_rad"]!=target
        reg=dict(target=previous["applied_target_positions_rad"],source_seq=previous["command_seq"],
                 source_step=previous["physics_step"],frame_id=enc["frame_id"],checksum=r["checksum"])
        native.apply_joint_targets(JointCommand(positions=reg["target"]))
        applied=native.command_records[-1]
        assert applied["accepted"] and applied["physics_step"]==cut and applied["command_seq"]==341
        assert applied["applied_target_positions_rad"]==reg["target"] and not native._pending_joint_targets
        save(folder/"candidate.json",dict(optical=reg,command=applied,prior_target=target))
        target=reg["target"]
        limit=341
        expected_pairs = {tuple(sorted((side+"_finger_geom","object_geom"))) for side in ("left","right")}
        reason = "window_complete"
        with (folder/"hold.jsonl").open("x") as stream:
            for offset in range(241):
                state = asdict(native.current_physics_observation())
                assert state["physics_step"] == cut+offset and native.next_command_sequence == limit+1
                assert list(native._target_positions) == target and not native._pending_joint_targets
                stream.write(json.dumps(state,allow_nan=False,separators=(",",":"))+"\n")
                pairs = {tuple(sorted(pair)) for pair in state["contact_pairs"]}
                if pairs != expected_pairs or state["estop_engaged"] or state["gripper_open"]:
                    reason = "contact_gripper_or_estop"
                    break
                if math.dist(lift["tcp_position_m"][:2],state["tcp_position_m"][:2]) > .001:
                    reason = "corridor"
                    break
                if offset < 240:
                    if offset==0:
                        from unittest.mock import patch
                        apply=native._apply_control
                        def observe_control():
                            apply()
                            save(folder/"first-control.json",dict(tick=native.total_physics_steps,
                                 ctrl=native._data.ctrl[:9].tolist(),q=native._data.qpos[:9].tolist(),
                                 seq=native.next_command_sequence-1))
                        with patch.object(native,"_apply_control",observe_control):
                            native.step()
                    else:
                        native.step()
        save(folder/"receipt.json", dict(cut=cut, last_seq=limit, anchors=checks, reason=reason,
             hold_steps=offset, tcp_entry=lift["tcp_position_m"], reset_z=obs["object_position_m"][2],
             hold_sha256=sha(folder/"hold.jsonl"), retained_target=target))
    finally:
        native.shutdown()
