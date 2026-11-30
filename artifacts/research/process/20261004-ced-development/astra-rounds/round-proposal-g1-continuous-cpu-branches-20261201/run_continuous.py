"""Native MuJoCo zero-correction comparisons from uninterrupted original command prefixes."""

from __future__ import annotations

import argparse
import ast
import json
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import mujoco
import numpy as np

HERE = Path(__file__).resolve().parent
DIAG_DIR = HERE.parent / "round-proposal-g1-checkpoint-exact-replay-20261201"
BRAKE_DIR = HERE.parent / "round-proposal-g1-native-brake-binding-20261201"
sys.path[:0] = [str(BRAKE_DIR), str(DIAG_DIR)]
from brake import (  # noqa: E402
    COMMAND_STEPS,
    FEEDBACK_STEPS,
    RATE_HZ,
    AcceptedCommands,
    FeedbackBrake,
)
from diagnose import (  # noqa: E402
    ARCHIVE,
    CURRENT,
    FIT,
    ROOT,
    actual_contacts,
    check_track,
    digest,
    load_module,
    post_kinematics,
    read,
    write,
)

HORIZON = 1920


@dataclass
class BranchClock:
    trigger_tick: int | None = None
    anchor: int | None = None
    previous_distance: float | None = None
    before_window_m: float | None = None

    def observe(self, tick, distance, safe, horizon=HORIZON):
        if not safe:
            return "PHYSICAL_GUARD_REFUSAL"
        if tick % FEEDBACK_STEPS == 0:
            if self.trigger_tick is None and distance <= 0.016:
                self.trigger_tick = tick
            if self.anchor is None and distance <= 0.015:
                self.anchor = tick
                self.before_window_m = self.previous_distance
            self.previous_distance = distance
        if self.anchor is not None and tick == self.anchor + FEEDBACK_STEPS:
            return "MEASURED_WINDOW"
        if tick == horizon:
            return "TIME_LIMIT" if self.anchor is not None else "NO_WINDOW"
        return None


def qualification_row(q, dq, tcp, cube, velocity):
    return np.r_[q[:7], dq[:7], q[7:9], dq[7:9], tcp - cube, velocity]


def pair_key(case, brake):
    return f"{case}/zero/{'brake' if brake else 'control'}"


def apply_handoff(replay, backend, same_tick, zero_target):
    step = backend.total_physics_steps
    first = same_tick[0] if same_tick else {}
    if (
        len(same_tick) != 2
        or tuple(row["type"] for row in same_tick) != ("hold_current_joints", "joint_target")
        or any(
            row.get("physics_step") != step or row.get("accepted") is not True for row in same_tick
        )
        or not np.array_equal(first.get("applied_target_positions_rad"), backend._data.qpos[:7])
    ):
        raise ValueError("archived handoff HOLD and following original command do not match")
    start = len(backend._command_records)
    t0 = backend.get_sim_time()
    replay.actuate(backend, first)
    current = backend._target_positions.copy()
    actual = backend._command_records[-1]
    if (
        len(backend._command_records) != start + 1
        or actual["accepted"] is not True
        or actual["type"] != first["type"]
        or actual["physics_step"] != step
        or backend.get_sim_time() != t0
        or not np.array_equal(current, zero_target)
        or not np.array_equal(current, actual["applied_target_positions_rad"])
    ):
        raise ValueError("native handoff accepted HOLD does not match the zero target")
    return current, actual


def fresh_backend(replay, asset, archive, case):
    registration = archive.REG["fresh_poses"][case]
    seed, _ = FIT[case]
    if registration["seed"] != seed:
        raise ValueError("historical reset seed mismatch")
    angle = np.deg2rad(registration["yaw_deg"])
    c, s = float(np.cos(angle)), float(np.sin(angle))
    row = {
        "object_position_m": registration["object_center_m"],
        "object_geom_rotation_row_major": [c, -s, 0, s, c, 0, 0, 0, 1],
        "joint_positions_rad": [-0.8, 0, 0, 0, 0, 0, 0],
        "finger_positions_m": [0.04, 0.04],
    }
    return replay.init(asset, row, {"case": {"seed": seed}})


@dataclass(frozen=True)
class ZeroJob:
    goal: np.ndarray
    commands: dict[int, np.ndarray]
    seed: int


def read_registrations(path):
    tree = ast.parse(path.read_bytes())
    (assignment,) = (
        node
        for node in tree.body
        if isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name) and target.id == "REGISTRATIONS" for target in node.targets
        )
    )
    return ast.literal_eval(assignment.value)


def fixed_vector(values, width, label):
    if len(values) != width or any(type(value) not in (int, float) for value in values):
        raise ValueError(f"{label} needs {width} numeric values")
    vector = np.array(values, dtype=float)
    if vector.shape != (width,) or not np.isfinite(vector).all():
        raise ValueError(f"{label} must be a finite {width}-vector")
    return vector


def validate_zero_jobs(rows, registrations, summaries, handoffs):
    registered_modes = {
        ("fit-a", "zero"),
        ("fit-a", "update"),
        ("fit-a", "two"),
        ("fit-b", "zero"),
        ("fit-b", "update"),
    }
    mapping = {(row["case"], row["mode"]): row["result"] for row in rows}
    if len(rows) != len(registered_modes) or mapping.keys() != registered_modes:
        raise ValueError("duplicate or missing registered original condition")
    jobs = {}
    for case, (seed, start) in FIT.items():
        original = mapping[case, "zero"]
        xyz = original["target"]
        if not isinstance(xyz, dict) or set(xyz) != {"x", "y", "z"}:
            raise ValueError(f"{case} target must contain exactly x, y and z")
        goal = fixed_vector([xyz[axis] for axis in "xyz"], 3, "registered goal")
        original_seed, expected = registrations[case]
        summary = summaries[case]
        if (
            seed != original_seed
            or seed != summary["seed"]
            or not np.array_equal(goal, expected)
            or not np.array_equal(goal, summary["aim_m"])
        ):
            raise ValueError(f"{case} zero target differs from its registered scene")
        last_grid = {"fit-a": 2045, "fit-b": 2025}[case]
        recorded = original["commands"]
        ticks = [tick for tick, _target in recorded]
        if any(type(tick) is not int for tick in ticks) or ticks != list(
            range(0, last_grid + 1, COMMAND_STEPS)
        ):
            raise ValueError(f"{case} command identity, denominator or cadence changed")
        commands = {
            tick: fixed_vector(target, 7, "archived applied target") for tick, target in recorded
        }
        (handoff,) = (
            row["actual_active_commands"]["last_accepted_native_arm_command"]
            for row in handoffs[case]
            if row["incoming"] == "APPROACH" and row["start_step"] == start
        )
        if (
            handoff["type"] != "hold_current_joints"
            or handoff["accepted"] is not True
            or handoff["physics_step"] != start
            or not np.array_equal(commands[0], handoff["applied_target_positions_rad"])
        ):
            raise ValueError(f"{case} zero stream does not start at the accepted original HOLD")
        jobs[case] = ZeroJob(goal, commands, seed)
    return jobs


def pinned_inputs(plan, candidate):
    for name, expected in plan["root_inputs_sha256"].items():
        if digest(ROOT / name) != expected:
            raise ValueError(f"input changed: {name}")
    analysis_path = next(
        ROOT / name for name in plan["root_inputs_sha256"] if name.endswith("/analyze.py")
    )
    analysis = load_module("continuous_frozen_window_analysis", analysis_path)
    blobs = analysis.checked_inputs(plan, ROOT, candidate)
    for name, raw in blobs.items():
        if (candidate / name).read_bytes() != raw:
            raise ValueError(f"candidate path differs from Git data: {name}")
    prior = next(
        ROOT / name for name in plan["root_inputs_sha256"] if name.endswith("/primary.json")
    )
    cold = next(ROOT / name for name in plan["root_inputs_sha256"] if name.endswith("/cold.json"))
    if read(prior) != read(cold):
        raise ValueError("independent frozen base reports differ")
    variants = read(prior)["variants"]
    for variant in variants.values():
        for case, row in variant["cases"].items():
            if (
                row["continuous"]["first_divergence"] is not None
                or row["handoff_step"] != FIT[case][1]
            ):
                raise ValueError("two-generation baseline did not clear the trajectory gate")
    paths = plan["local_readonly_inputs_sha256"]
    lock = next(
        candidate / name
        for name in paths
        if CURRENT in name and name.endswith("/runtime-build.json")
    )
    asset = next(
        candidate / name for name in paths if CURRENT in name and name.endswith("end_wings_v1.xml")
    )
    sys.path.insert(0, str(lock.parent / "src"))
    replay = load_module(
        "native_continuous_checkpoint_helpers",
        candidate / analysis.blob_path(blobs, "brake-physics-replay.py"),
    )
    runtime_path = Path(replay.native.__file__).resolve()
    if (
        not runtime_path.is_relative_to(lock.parent)
        or digest(runtime_path) != variants[CURRENT]["backend_sha256"]
    ):
        raise ValueError("native MuJoCo backend was not loaded from the frozen generation")
    engine = {
        path.name: digest(path) for path in Path(mujoco.__file__).parent.glob("libmujoco.so*")
    }
    if (
        mujoco.__version__ != variants[CURRENT]["engine"]
        or engine != variants[CURRENT]["engine_binaries"]
    ):
        raise ValueError("MuJoCo binary differs from the two-generation diagnostic")
    archive = load_module(
        "native_continuous_original_capture",
        candidate / analysis.blob_path(blobs, "handoff-physics-native.py"),
    )
    record = analysis.blob_path(
        blobs, "round-g1-decelerating-reference-time-law-20261130/record-complete.json"
    )
    registration_path = next(
        candidate / name for name in paths if CURRENT in name and name.endswith("/entry_v2.py")
    )
    jobs = validate_zero_jobs(
        json.loads(blobs[record]),
        read_registrations(registration_path),
        {case: read(candidate / ARCHIVE / case / "summary.json") for case in FIT},
        {case: read(candidate / ARCHIVE / case / "handoffs.json") for case in FIT},
    )
    return replay, analysis, asset, archive, jobs


def native_step_observation(backend, scratch, offset_state, goal, tick):
    model, data = backend._model, backend._data
    post_kinematics(backend, scratch)
    mujoco.mj_fwdVelocity(model, scratch)
    site = model.site("tcp").id
    tcp = scratch.site_xpos[site].copy()
    cube = scratch.geom("object_geom").xpos.copy()
    velocity = np.empty(6)
    mujoco.mj_objectVelocity(model, scratch, mujoco.mjtObj.mjOBJ_SITE, site, velocity, 0)
    offset_state.qpos[:] = data.qpos + 0
    offset_state.qpos[:7] += data.qvel[:7] / RATE_HZ
    mujoco.mj_kinematics(model, offset_state)
    compatible = (offset_state.site_xpos[site] - tcp) * RATE_HZ
    contacts = actual_contacts(data)
    prohibited = [
        list(pair)
        for pair in sorted(set(contacts + actual_contacts(scratch)))
        if set(pair) != {model.geom("object_geom").id, model.geom("table").id}
    ]
    row = qualification_row(data.qpos, data.qvel, tcp, cube, velocity[3:])
    distance = float(np.linalg.norm(tcp - goal))
    return {
        "tick": tick,
        "physics_step": backend.total_physics_steps,
        "time_s": data.time,
        "q": data.qpos.tolist(),
        "dq": data.qvel.tolist(),
        "target": backend._target_positions.tolist(),
        "ctrl": data.ctrl.tolist(),
        "tcp": tcp.tolist(),
        "cube": cube.tolist(),
        "velocity_world_m_s": velocity[3:].tolist(),
        "velocity_fk_m_s": compatible.tolist(),
        "qualification_row": row.tolist(),
        "distance_m": distance,
        "contacts": contacts,
        "forbidden_contacts": prohibited,
        "open": backend._gripper_open,
        "tracking_error_rad": float(np.max(np.abs(data.qpos[:7] - backend._target_positions))),
    }


def accept_dispatch(replay, backend, requested, tick, start):
    count = len(backend._command_records)
    backend.apply_joint_targets(replay.JointCommand(positions=requested.tolist(), max_velocity=0.5))
    actual = backend._command_records[-1]
    applied = backend._target_positions.copy()
    match = bool(
        len(backend._command_records) == count + 1
        and actual["accepted"] is True
        and actual["type"] == "joint_target"
        and actual["physics_step"] == start + tick
        and actual["sim_time_s"] == backend.get_sim_time()
        and actual["episode_id"] == backend._episode_id
        and np.array_equal(requested, applied)
        and np.array_equal(applied, actual["applied_target_positions_rad"])
    )
    return match, applied, actual


def exercise(replay, backend, job, archive_commands, braking):
    start = backend.total_physics_steps
    t0 = backend.get_sim_time()
    nominal = job.commands
    if set(range(0, HORIZON, COMMAND_STEPS)) - nominal.keys():
        raise ValueError("incomplete held-grid zero command series")
    initial, hold = apply_handoff(replay, backend, archive_commands, nominal[0])
    history = AcceptedCommands(initial)
    brake = FeedbackBrake()
    clock = BranchClock()
    model = backend._model
    scratch, offset_state = mujoco.MjData(model), mujoco.MjData(model)
    bounds = np.array([model.jnt_range[model.joint(name).id] for name in backend._joint_names])
    goal = job.goal
    rows, dispatches = [], []
    prev_speed = np.zeros(7)
    interval = COMMAND_STEPS / RATE_HZ
    started = time.monotonic()
    with backend.observe_physics_steps(lambda _row: None):
        for tick in range(HORIZON + 1):
            obs = native_step_observation(backend, scratch, offset_state, goal, tick)
            rows.append(obs)
            q = np.asarray(obs["q"])
            if (
                obs["physics_step"] != start + tick
                or abs(obs["time_s"] - t0 - tick / RATE_HZ) > 1e-9
            ):
                raise ValueError("native branch clock is no longer on the original grid")
            safe = (
                np.isfinite(obs["qualification_row"]).all()
                and not obs["forbidden_contacts"]
                and obs["open"]
                and np.min(q[7:9]) >= 0.035
                and not backend.estop_engaged
                and bool(((q[:7] >= bounds[:, 0]) & (q[:7] <= bounds[:, 1])).all())
            )
            status = clock.observe(tick, obs["distance_m"], safe)
            if status:
                break
            if braking and tick % FEEDBACK_STEPS == 0:
                brake.observe(tick, obs["distance_m"])
            if tick % COMMAND_STEPS == 0:
                command = brake.target(tick, history, nominal[tick])
                speed = (command - history.current) / interval
                if (
                    np.any(command < bounds[:, 0] + 0.001)
                    or np.any(command > bounds[:, 1] - 0.001)
                    or np.max(np.abs(speed)) > 0.5 + 1e-12
                    or np.max(np.abs(speed - prev_speed)) / interval > (0.5 / 0.3) + 1e-12
                ):
                    status = "COMMAND_GUARD_REFUSAL"
                    dispatches.append(
                        {"tick": tick, "requested": command.tolist(), "accepted": False}
                    )
                    break
                accepted, applied, record = accept_dispatch(replay, backend, command, tick, start)
                dispatches.append(
                    {
                        "tick": tick,
                        "requested": command.tolist(),
                        "applied": applied.tolist(),
                        "accepted": accepted,
                        "record": record,
                    }
                )
                if not accepted:
                    status = "APPLIED_COMMAND_REFUSAL"
                    break
                history.accept(tick, applied)
                prev_speed = speed
            backend.step(1)
    return {
        "status": status,
        "start_step": start,
        "steps": rows,
        "dispatches": dispatches,
        "handoff": hold,
        "wall_s": time.monotonic() - started,
        "goal": goal.tolist(),
        "braking_enabled": braking,
        "trigger": clock.trigger_tick,
        "brake_grid": brake.brake_tick,
        "window": clock.anchor,
        "preceding_feedback_distance_m": clock.before_window_m,
    }


def read_lane(analysis, raw):
    rows = raw["steps"]
    start = raw["start_step"]
    tick = rows[-1]["tick"]
    first = raw["window"]
    complete = raw["status"] == "MEASURED_WINDOW"
    if complete and (first is None or tick != first + FEEDBACK_STEPS):
        raise ValueError("public readback does not contain exactly the first whole window")
    window = rows[first : tick + 1] if complete else []
    by_speed = {}
    for label, key in (("world", "velocity_world_m_s"), ("fk", "velocity_fk_m_s")):
        by_speed[label] = (
            analysis.window_gates(np.array([row[key] for row in window])) if complete else None
        )
    measured = [row["qualification_row"] for row in window]
    return {
        "status": raw["status"],
        "braking_enabled": raw["braking_enabled"],
        "observed_simulation_steps": tick,
        "observed_samples": len(rows),
        "physical_s": tick / RATE_HZ,
        "command_attempts": len(raw["dispatches"]),
        "accepted_commands": sum(record["accepted"] for record in raw["dispatches"]),
        "feedback_16mm": raw["trigger"],
        "brake_grid": raw["brake_grid"],
        "feedback_15mm": first,
        "absolute_15mm_step": (start + first) if first is not None else None,
        "preceding_feedback_distance_m": raw["preceding_feedback_distance_m"],
        "minimum_distance_m": min(obs["distance_m"] for obs in rows),
        "minimum_finger_m": min(min(obs["q"][7:9]) for obs in rows),
        "prohibited_contact_steps": sum(bool(obs["forbidden_contacts"]) for obs in rows),
        "peak_tracking_error_rad": max(obs["tracking_error_rad"] for obs in rows),
        "whole_window": complete,
        "gates": by_speed,
        "window_pass": bool(complete and all(by_speed["world"].values())),
        "window_rows_world": measured,
        "window_fk_velocities": [row["velocity_fk_m_s"] for row in window],
        "window_distances_m": [row["distance_m"] for row in window],
        "rejection_observation": rows[-1] if "REFUSAL" in raw["status"] else None,
    }


def paired(analysis, lanes):
    scores = {}
    for braking in (False, True):
        a, b = (lanes[pair_key(case, braking)] for case in FIT)
        label = "brake" if braking else "control"
        scores[label] = {}
        for velocity in ("world", "fk"):
            if not (a["whole_window"] and b["whole_window"]):
                scores[label][velocity] = {"pair_pass": False, "available_pairs": 0}
                continue
            rows = [np.array(lane["window_rows_world"]) for lane in (a, b)]
            if velocity == "fk":
                for lane, matrix in zip((a, b), rows, strict=True):
                    matrix[:, -3:] = lane["window_fk_velocities"]
            ratios = np.abs(rows[0] - rows[1]) / analysis.TOLERANCE
            angle = analysis.angle_between_rows(rows[0][:, -3:], rows[1][:, -3:])
            scores[label][velocity] = {
                "available_pairs": 1,
                "pair_pass": bool(
                    (ratios <= 1).all()
                    and (angle <= 18).all()
                    and all(all(lane["gates"][velocity].values()) for lane in (a, b))
                ),
                "maximum_normalized_delta": ratios.max(axis=1).tolist(),
                "angles_deg": angle.tolist(),
            }
    return scores


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--raw-output", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.candidate = args.candidate.resolve()
    plan = read(args.plan)
    replay, analysis, asset, archive, jobs = pinned_inputs(plan, args.candidate)
    args.raw_output.mkdir(mode=0o700)
    write(
        args.raw_output / "preflight.json",
        {
            case: {"seed": job.seed, "goal": job.goal.tolist(), "commands": len(job.commands)}
            for case, job in jobs.items()
        },
    )
    baseline, lanes = {}, {}
    for case, (_, start) in FIT.items():
        source = args.candidate / ARCHIVE / case
        backend = fresh_backend(replay, asset, archive, case)
        try:
            baseline[case] = check_track(replay, backend, source, start, start + 9, 0)
            if baseline[case]["first_divergence"] is not None:
                raise ValueError(f"registered baseline no longer exact: {case}")
        finally:
            backend.shutdown()
    for case, (_, start) in FIT.items():
        source = args.candidate / ARCHIVE / case
        same_tick = [cmd for cmd in read(source / "commands.json") if cmd["physics_step"] == start]
        for braking in (False, True):
            backend = fresh_backend(replay, asset, archive, case)
            try:
                original_apply = backend._apply_control
                prefix = check_track(replay, backend, source, start, start + 1, 0)
                backend._apply_control = original_apply
                if prefix["first_divergence"] is not None:
                    raise ValueError(f"original branch prefix fails before intervention: {case}")
                lane = pair_key(case, braking)
                raw = exercise(replay, backend, jobs[case], same_tick, braking)
                raw["prefix"] = prefix
                receipt = args.raw_output / (lane.replace("/", "-") + ".json")
                write(receipt, raw)
                lanes[lane] = read_lane(analysis, raw) | {"raw_sha256": digest(receipt)}
                print(lane, raw["status"], raw["steps"][-1]["tick"], flush=True)
            finally:
                backend.shutdown()
    write(
        args.output,
        {
            "baseline": {case: row["maximum_residual_si"] for case, row in baseline.items()},
            "branches": lanes,
            "pairs": paired(analysis, lanes),
            "plan_sha256": digest(args.plan),
            "mujoco_version": mujoco.__version__,
            "cpu_branch_starts": len(lanes),
            "cpu_branch_requests": plan["authorized_cpu_branches"],
            "live_optics_measured": False,
            "worker_training_runs": 0,
            "formal_trials": 0,
            "hardware_trials": 0,
            "paid_calls": 0,
        },
    )


if __name__ == "__main__":
    main()
