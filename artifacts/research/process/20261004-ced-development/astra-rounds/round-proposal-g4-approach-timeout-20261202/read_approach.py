"""Recompute APPROACH geometry and actuator tracking from three retained runs."""

import hashlib
import json
import math
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
OWNER = CACHE / "g4-canonical-v5-owner-01"
BATCH = CACHE / "g4-canonical-offline-batch-01"
RUNTIME = OWNER / "runtime"
sys.path.insert(0, str(RUNTIME / "src"))

import mujoco  # noqa: E402
import numpy as np  # noqa: E402

from cloud_edge_robot_arm.simulation.mujoco.motion_controller import (  # noqa: E402
    MuJoCoMotionController,
    _rotation_error,
)
from cloud_edge_robot_arm.simulation.mujoco.skill_robot import _DOWNWARD  # noqa: E402


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def rows(path):
    with path.open() as stream:
        return [json.loads(line) for line in stream]


def norms(array):
    return np.linalg.norm(array, axis=-1)


def check_records(action, event, commands, exported):
    fields = (
        "episode_id",
        "start_step",
        "end_step",
        "command_seq_start",
        "command_seq_end",
        "result",
    )
    assert all(action[key] == event[key] for key in fields)
    assert action["action_id"] == event["result"]["action_id"]
    assert action["action_type"] == event["result"]["action_type"] == "APPROACH"
    assert (
        action["source"] == event["result"]["details"]["teacher_source"] == "GROUND_TRUTH_TEACHER"
    )
    assert len(commands) == len(exported)
    for command, wrapper in zip(commands, exported, strict=True):
        assert command == wrapper["backend_record"]
        assert wrapper["action_id"] == action["action_id"]
        assert all(
            wrapper[key] == command[key] for key in ("episode_id", "physics_step", "sim_time_s")
        )


def derive(raw, allocation, output):
    execution = read(raw / "execution-plan.json")
    result = read(raw / "result.json")
    assert {name: sha(raw / name) for name in result["payload_hashes"]} == result["payload_hashes"]
    row = execution["row"]
    started, ended = [read(raw / f"teacher-dispatch-02-{stage}.json") for stage in ("begin", "end")]
    action = read(raw / "source/teacher-actions.json")[1]
    event = read(raw / "action-events.json")[1]
    assert ended["action_id"] == action["action_id"]
    first, last = started["start_step"], ended["end_step"]
    seq_first, seq_last = started["command_seq_start"], ended["command_seq_end"]
    assert (action["start_step"], action["end_step"]) == (first, last)
    assert (action["command_seq_start"], action["command_seq_end"]) == (seq_first, seq_last)
    assert action["episode_id"] == started["episode_id"] == ended["episode_id"]
    assert all(
        item["protocol_hash"] == execution["protocol_hash"] for item in (started, ended, allocation)
    )
    assert started["assignment_id"] == ended["assignment_id"] == row["assignment_id"]
    commands = read(raw / "backend-commands.json")[seq_first - 1 : seq_last - 1]
    exported = read(raw / "source/commands.json")[seq_first - 1 : seq_last - 1]
    check_records(action, event, commands, exported)
    assert [command["command_seq"] for command in commands] == list(range(seq_first, seq_last))
    assert all(first <= command["physics_step"] <= last for command in commands)
    assert all(command["episode_id"] == action["episode_id"] for command in commands)

    observed = rows(raw / "raw-observations.jsonl")
    physics = observed[first : last + 1]
    actuators = rows(raw / "raw-actuators.jsonl")[first:last]
    journal = rows(raw / "raw-step-journal.jsonl")
    assert [entry["payload"] for entry in journal if entry["kind"] == "PHYSICS"] == observed
    assert [entry["payload"] for entry in journal if entry["kind"] == "ACTUATOR_PRE"][
        first:last
    ] == actuators
    assert [p["physics_step"] for p in physics] == list(range(first, last + 1))
    assert [p["physics_step"] for p in actuators] == list(range(first + 1, last + 1))
    assert all(p["episode_id"] == action["episode_id"] for p in [*physics, *actuators])
    details = action["result"]["details"]
    target = np.array([details["target_pose"][axis] for axis in "xyz"])
    tcp = np.array([p["tcp_position_m"] for p in physics])
    obj = np.array([p["object_position_m"] for p in physics])
    error = norms(target - tcp)
    assert math.isclose(float(error[-1]), details["position_error_m"], abs_tol=1e-12)
    assert last - first == details["physics_steps"]
    source = RUNTIME / execution["config"]["model_path"]
    assert sha(source) == row["scene"]["asset_family_hash"]
    model = mujoco.MjModel.from_xml_path(str(source))
    data = mujoco.MjData(model)
    addresses = [int(model.joint(f"joint{i}").qposadr[0]) for i in range(1, 8)]
    dofs = [int(model.joint(f"joint{i}").dofadr[0]) for i in range(1, 8)]
    site = model.site("tcp").id
    desired = np.asarray(_DOWNWARD)
    jp = np.empty((3, model.nv))
    jr = np.empty((3, model.nv))

    def fk(q):
        data.qpos[addresses] = q
        mujoco.mj_forward(model, data)
        mujoco.mj_jacSite(model, data, jp, jr, site)
        jac = np.vstack((jp[:, dofs], 0.12 * jr[:, dofs]))
        degrees = math.degrees(float(norms(_rotation_error(desired, data.site_xmat[site]))))
        return data.site_xpos[site].copy(), degrees, float(np.linalg.svd(jac, compute_uv=False)[-1])

    q = np.array([p["joint_positions_rad"] for p in physics])
    applied = np.array([p["applied_joint_targets_rad"] for p in actuators])
    before = np.array([p["pre_joint_positions_rad"] for p in actuators])
    assert np.array_equal(q[:-1], before)
    u = np.array([p["control_rad"] for p in actuators])
    limits = np.array([p["actuator_ctrl_ranges"] for p in actuators])
    jnt = np.array([p["joint_ranges_rad"] for p in physics])
    dt = execution["config"]["physics_dt_s"]
    recent = max(1, round(1.0 / dt))
    coordinates, angle, singular = zip(*(fk(joints) for joints in q), strict=True)
    fk_error = float(max(norms(np.array(coordinates) - tcp)))
    angle_error = abs(angle[-1] - details["orientation_error_deg"])
    same_step_fk_verified = fk_error < 1e-10 and angle_error < 1e-8
    data.qpos[addresses] = q[0]
    controller = MuJoCoMotionController(SimpleNamespace(_model=model, _data=data, _mujoco=mujoco))
    goal = controller._inverse_kinematics(target, desired, site)
    assert goal is not None
    ideal, ideal_deg, ideal_singular = fk(goal)
    applied_xyz, applied_deg, _ = fk(applied[-1])
    contacts = Counter(
        json.dumps(pair, sort_keys=True) for p in physics for pair in p["contact_pairs"]
    )
    series = [
        {
            "step": item["physics_step"],
            "error_m": float(error[i]),
            "observation_step": item["physics_step"],
            "kinematic_q_step": item["physics_step"] if same_step_fk_verified else None,
            "fk_angle_deg": angle[i] if same_step_fk_verified else None,
            "weighted_jacobian_sigma_min": singular[i] if same_step_fk_verified else None,
            "tcp_m": tcp[i].tolist(),
            "object_m": obj[i].tolist(),
            "q_rad": q[i].tolist(),
        }
        for i, item in enumerate(physics)
    ]
    with (output / f"{row['assignment_id']}-trajectory.json").open("x") as stream:
        json.dump(series, stream, separators=(",", ":"))
    return {
        "action_status": details["motion_status"],
        "steps": [first, last],
        "command_range": [seq_first, seq_last],
        "simulation_elapsed_s": (last - first) * dt,
        "fault_wall_upper_ns": result["wall_readback"]["fault_to_terminal_upper_ns"],
        "object_start_m": obj[0].tolist(),
        "object_end_m": obj[-1].tolist(),
        "object_drift_m": float(max(norms(obj - obj[0]))),
        "target_m": target.tolist(),
        "target_minus_object_at_start_m": (target - obj[0]).tolist(),
        "target_minus_object_before_teacher_m": (
            target - np.array(observed[360]["object_position_m"])
        ).tolist(),
        "terminal_position_residual_m": (target - tcp[-1]).tolist(),
        "tcp_start_m": tcp[0].tolist(),
        "tcp_end_m": tcp[-1].tolist(),
        "start_error_m": float(error[0]),
        "best_error_m": float(min(error)),
        "terminal_error_m": float(error[-1]),
        "last_sim_second_error_span_m": float(np.ptp(error[-recent:])),
        "terminal_reported_angle_deg": details["orientation_error_deg"],
        "fk_observation_epoch": "SAME_STEP_VERIFIED" if same_step_fk_verified else "UNKNOWN",
        "fk_terminal_angle_difference_deg": angle_error,
        "fk_tcp_max_difference_m": fk_error,
        "jacobian_sigma_min": {
            "minimum": min(singular) if same_step_fk_verified else None,
            "start": singular[0] if same_step_fk_verified else None,
            "terminal": singular[-1] if same_step_fk_verified else None,
            "static_ik_goal": ideal_singular,
        },
        "ik_goal_error_m": float(norms(target - ideal)),
        "ik_goal_angle_deg": ideal_deg,
        "last_applied_goal_error_m": float(norms(target - applied_xyz)),
        "last_applied_goal_angle_deg": applied_deg,
        "last_applied_minus_ik_q_rad": (applied[-1] - goal).tolist(),
        "last_actual_minus_applied_q_rad": (q[-1] - applied[-1]).tolist(),
        "last_actual_minus_ik_q_rad": (q[-1] - goal).tolist(),
        "joint_limit_samples_within_1mrad": ((np.abs(q[..., None] - jnt) < 0.001).any(axis=2))
        .sum(axis=0)
        .tolist(),
        "actuator_limit_samples_within_1mrad": ((np.abs(u[..., None] - limits) < 0.001).any(axis=2))
        .sum(axis=0)
        .tolist(),
        "actuator_gravity_bias_last_nm": actuators[-1]["pre_gravity_bias_nm"],
        "contact_sample_counts": dict(contacts),
        "gripper_open_terminal": physics[-1]["gripper_open"],
        "estop_samples": sum(p["estop_engaged"] for p in physics),
    }


def main(output):
    plan = read(HERE / "plan.json")
    assert all(sha(ROOT / name) == digest for name, digest in plan["input_sha256"].items())
    header = read(OWNER / "v5/generation.json")
    ledger = Path(header["allocation_directory"])
    ledger_before = {path.name: sha(path) for path in ledger.glob("*.json")}
    assert len(ledger_before) == 5
    tracks = {}
    for index in (3, 4, 5):
        assignment = f"recovery-{index:04d}"
        directory = OWNER if index == 3 else BATCH / assignment
        first, second = (
            ("cold-readback-a.json", "cold-readback-b.json")
            if index == 3
            else ("cold-a.json", "cold-b.json")
        )
        assert (directory / first).read_bytes() == (directory / second).read_bytes()
        raw = directory / ("raw-attempt-1" if index == 3 else "raw")
        allocation = read(ledger / f"{assignment}-attempt-1.json")
        assert raw == Path(allocation["output"]) and allocation["attempt"] == 1
        tracks[assignment] = derive(raw, allocation, output)
    assert {path.name: sha(path) for path in ledger.glob("*.json")} == ledger_before
    assert all(sha(ROOT / name) == digest for name, digest in plan["input_sha256"].items())
    print(
        json.dumps(
            {
                "input_files": len(plan["input_sha256"]),
                "allocations": len(ledger_before),
                "trials": tracks,
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
