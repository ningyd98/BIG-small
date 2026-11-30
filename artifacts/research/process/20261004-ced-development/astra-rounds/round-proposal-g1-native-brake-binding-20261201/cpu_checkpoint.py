"""Compare archived training APPROACH commands using native MuJoCo checkpoint branches."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import importlib.util
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import mujoco
import numpy as np
from brake import COMMAND_STEPS, FEEDBACK_STEPS, RATE_HZ, AcceptedCommands, FeedbackBrake

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
PROCESS = HERE.relative_to(ROOT).parent
ANALYSIS = PROCESS / "round-proposal-g1-discrete-motion-qualification-20261130/analyze.py"
ARCHIVE = Path("experiments/results/g1-skill-handoff-20261125/physical-capture-01")
ARCHIVE_CONTACT_PLAN = PROCESS / "round-g1-fixed-event-force-balance-20261130/plan.json"
CONTACT_PLAN_SHA = "ccf2801af5f1d660250c44302199f58fb7b54210c3f105900af0fdbe538af99c"
FIT = {"fit-a": (90101, 856), "fit-b": (90102, 864)}


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ValueError(f"cannot import fixed module {name}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


def check_inputs(args):
    plan = read(args.plan)
    for name, expected in plan["root_inputs_sha256"].items():
        if digest(ROOT / name) != expected:
            raise ValueError(f"changed root input {name}")
    analysis = load_module("checkpoint_window_reader", ROOT / ANALYSIS)
    blobs = analysis.checked_inputs(plan, ROOT, args.candidate)
    for name, expected in blobs.items():
        if (args.candidate / name).read_bytes() != expected:
            raise ValueError(f"working copy differs from fixed object {name}")
    stage = analysis.blob_path(plan["local_readonly_inputs_sha256"], "runtime-build.json")
    runtime = (args.candidate / stage).parent
    if mujoco.__version__ != "3.3.7":
        raise ValueError("the checkpoint experiment requires the archived MuJoCo 3.3.7")
    revision = plan["git_inputs"][next(iter(plan["git_inputs"]))]["commit"]
    contact_plan = subprocess.check_output(
        ["git", "show", f"{revision}:{ARCHIVE_CONTACT_PLAN.as_posix()}"], cwd=ROOT
    )
    if hashlib.sha256(contact_plan).hexdigest() != CONTACT_PLAN_SHA:
        raise ValueError("historical contact manifest changed")
    contact_hashes = json.loads(contact_plan)["inputs"]
    for case in FIT:
        rel = ARCHIVE / case / "contact-manifolds.json.gz"
        if digest(args.candidate / rel) != contact_hashes[rel.as_posix()]:
            raise ValueError(f"historical contact input mismatch for {case}")
    sys.path.insert(0, str(runtime / "src"))
    replay = load_module(
        "original_native_checkpoint_replay",
        args.candidate / analysis.blob_path(blobs, "brake-physics-replay.py"),
    )
    if not Path(replay.native.__file__).resolve().is_relative_to(runtime):
        raise ValueError("unexpected native simulation backend")
    asset = analysis.blob_path(plan["local_readonly_inputs_sha256"], "end_wings_v1.xml")
    record = analysis.blob_path(blobs, "record-complete.json")
    jobs = {
        row["case"]: row["result"] for row in json.loads(blobs[record]) if row["mode"] == "zero"
    }
    if jobs.keys() != FIT.keys():
        raise ValueError("missing a registered historical zero case")
    return analysis, replay, args.candidate / asset, jobs


def actual_contacts(data):
    return sorted((int(c.geom1), int(c.geom2)) for c in data.contact)


def checkpoint(replay, asset, source, case):
    seed, start = FIT[case]
    summary = read(source / "summary.json")
    (phase,) = (row for row in read(source / "actions.json") if row["stage"] == "APPROACH")
    (handoff,) = (
        row["actual_active_commands"]
        for row in read(source / "handoffs.json")
        if row["incoming"] == "APPROACH" and row["start_step"] == start
    )
    if (summary["seed"], phase["start_step"], summary["role"]) != (seed, start, "train"):
        raise ValueError(f"incorrect case identity for {case}")
    with np.load(source / "normal.npz") as data:
        original = {key: data[key][start : start + 9] for key in data.files}
    with np.load(source / "restart.npz") as data:
        states = {key: data[key][start : start + 9] for key in data.files}
    row = {
        "object_position_m": original["centers"][0, 10],
        "object_geom_rotation_row_major": original["rotation"][0, 10].reshape(-1),
        "joint_positions_rad": original["q"][0, :7],
        "finger_positions_m": original["q"][0, 7:9],
    }
    backend = replay.init(asset, row, {"case": {"seed": seed}})
    if (
        states["packed"].shape != (9, 149)
        or mujoco.mj_stateSize(backend._model, replay.STATE) != 149
        or backend._actuator_delay_steps != 0
        or backend._pending_joint_targets
        or not np.array_equal(states["step"], start + np.arange(9))
        or not np.array_equal(states["step"], original["step"])
        or not np.allclose(states["packed"][:, 0], states["step"] / RATE_HZ, rtol=0, atol=1e-9)
    ):
        raise ValueError(f"incompatible integration clock, state or queue for {case}")
    packed = (states["packed"][0], states["command_q"][0], bool(states["command_open"][0]), start)
    commands = defaultdict(list)
    for command in read(source / "commands.json"):
        if start <= command["physics_step"] < start + 8:
            commands[command["physics_step"]].append(command)
    original_contacts = {
        tick: sorted((c[0], c[1]) for c in values)
        for tick, values in json.loads(
            gzip.decompress((source / "contact-manifolds.json.gz").read_bytes())
        )
        if start <= tick <= start + 8
    }
    return backend, packed, original, states, handoff, commands, original_contacts


def post_kinematics(backend, scratch):
    scratch.qpos[:] = backend._data.qpos
    scratch.qvel[:] = backend._data.qvel
    mujoco.mj_fwdPosition(backend._model, scratch)


def verify_original(replay, backend, packed, original, states, commands, contacts):
    _state, _targets, _opened, start = packed
    replay.restore(backend, packed)
    scratch = mujoco.MjData(backend._model)
    residual = {}
    for tick in range(9):
        post_kinematics(backend, scratch)
        data = backend._data
        current = {
            "q": data.qpos,
            "qvel": data.qvel,
            "ctrl": data.ctrl,
            "target": backend._target_positions,
            "time": data.time,
            "tcp": scratch.site("tcp").xpos,
            "object": scratch.geom("object_geom").xpos,
            "object_rotation": scratch.geom("object_geom").xmat,
        }
        expected = {
            "q": original["q"][tick],
            "qvel": original["qvel"][tick],
            "ctrl": original["ctrl"][tick],
            "target": original["command_q"][tick],
            "time": states["packed"][tick, 0],
            "tcp": original["tcp"][tick],
            "object": original["centers"][tick, 10],
            "object_rotation": original["rotation"][tick, 10].reshape(-1),
        }
        for key, value in current.items():
            error = float(np.max(np.abs(value - expected[key])))
            residual[key] = max(residual.get(key, 0.0), error)
        if (
            backend.total_physics_steps != start + tick
            or bool(backend._gripper_open) != original["command_open"][tick]
            or actual_contacts(data) != contacts[start + tick]
        ):
            raise ValueError(f"archive discrete state mismatch at relative tick {tick}: {residual}")
        if max(residual.values()) > 1e-9:
            raise ValueError(f"archive numeric state mismatch at relative tick {tick}: {residual}")
        if tick < 8:
            for command in commands[start + tick]:
                replay.actuate(backend, command)
            backend.step(1)
    return {"start_step": start, "replayed_physics_steps": 8, "maximum_residual_si": residual}


def branch(replay, analysis, backend, packed, handoff, job, braking):
    replay.restore(backend, packed)
    backend.hold_current_joints()
    original_hold = np.asarray(
        handoff["last_accepted_native_arm_command"]["applied_target_positions_rad"]
    )
    if not np.array_equal(original_hold, backend._target_positions):
        raise ValueError("restored HOLD differs from the original action handoff")
    nominal = {tick: np.asarray(target) for tick, target in job["commands"]}
    horizon = int(analysis.TIME_LIMIT)
    if not all(tick in nominal for tick in range(0, horizon, COMMAND_STEPS)) or not np.array_equal(
        original_hold, nominal[0]
    ):
        raise ValueError("incomplete archived zero stream")
    goal = np.asarray(job["target"])
    clock = FeedbackBrake()
    history = AcceptedCommands(original_hold)
    model = backend._model
    scratch = mujoco.MjData(model)
    contact_allowed = {
        model.geom("object_geom").id,
        model.geom("table").id,
    }
    bounds = model.jnt_range[:7]
    observations, dispatches, window_rows = [], [], []
    speed_previous = np.zeros(7)
    interval = COMMAND_STEPS / RATE_HZ
    first_window = None
    reason = "NO_WINDOW"
    for tick in range(horizon + 1):
        data = backend._data
        post_kinematics(backend, scratch)
        mujoco.mj_fwdVelocity(model, scratch)
        tcp = scratch.site("tcp").xpos.copy()
        cube = scratch.geom("object_geom").xpos.copy()
        velocity = np.empty(6)
        mujoco.mj_objectVelocity(
            model, scratch, mujoco.mjtObj.mjOBJ_SITE, model.site("tcp").id, velocity, 0
        )
        distance = float(np.linalg.norm(tcp - goal))
        contacts = actual_contacts(data)
        forbidden = [
            pair
            for pair in set(contacts + actual_contacts(scratch))
            if set(pair) != contact_allowed
        ]
        finger = data.qpos[7:9].copy()
        samples = np.r_[data.qpos[:9], data.qvel[:9], tcp - cube, velocity[3:]]
        observations.append(
            {
                "tick": tick,
                "time_s": data.time,
                "q": data.qpos.tolist(),
                "dq": data.qvel.tolist(),
                "target": backend._target_positions.tolist(),
                "ctrl": data.ctrl.tolist(),
                "finger_positions_m": finger.tolist(),
                "gripper_open": backend._gripper_open,
                "tcp": tcp.tolist(),
                "cube": cube.tolist(),
                "tcp_velocity": velocity[3:].tolist(),
                "distance": distance,
                "contacts": contacts,
                "forbidden_contacts": sorted(forbidden),
                "maximum_tracking_error_rad": float(
                    np.max(np.abs(data.qpos[:7] - backend._target_positions))
                ),
            }
        )
        if (
            not np.isfinite(samples).all()
            or forbidden
            or np.min(finger) < 0.035
            or not backend._gripper_open
        ):
            reason = "PHYSICAL_GUARD_REFUSAL"
            break
        if tick % FEEDBACK_STEPS == 0:
            if braking:
                clock.observe(tick, distance)
            if distance <= analysis.WINDOW_M and first_window is None:
                first_window = tick
        if first_window is not None:
            window_rows.append(samples)
            if tick == first_window + FEEDBACK_STEPS:
                reason = "MEASURED_WINDOW"
                break
        if tick == horizon:
            reason = "TIME_LIMIT" if first_window is not None else "NO_WINDOW"
            break
        if tick % COMMAND_STEPS == 0:
            proposed = clock.target(tick, history, nominal[tick])
            speed = (proposed - history.current) / interval
            if (
                np.any(proposed < bounds[:, 0] + 0.001)
                or np.any(proposed > bounds[:, 1] - 0.001)
                or np.max(np.abs(speed)) > analysis.MAX_SPEED + 1e-12
                or np.max(np.abs(speed - speed_previous)) / interval
                > analysis.MAX_ACCELERATION + 1e-12
            ):
                reason = "COMMAND_GUARD_REFUSAL"
                break
            backend.apply_joint_targets(
                replay.JointCommand(positions=proposed.tolist(), max_velocity=analysis.MAX_SPEED)
            )
            accepted = backend._command_records[-1]
            applied = backend._target_positions.copy()
            dispatches.append(
                {
                    "tick": tick,
                    "requested": proposed.tolist(),
                    "applied": applied.tolist(),
                    "record": accepted,
                }
            )
            if not accepted["accepted"] or not np.array_equal(proposed, applied):
                reason = "APPLIED_COMMAND_REFUSAL"
                break
            history.accept(tick, applied)
            speed_previous = speed
        backend.step(1)
    rows = np.stack(window_rows) if len(window_rows) == FEEDBACK_STEPS + 1 else None
    window_gates = analysis.window_gates(rows[:, -3:]) if rows is not None else None
    report = {
        "braking_enabled": braking,
        "status": reason,
        "integrated_steps": tick,
        "samples": len(observations),
        "issued_commands": len(dispatches),
        "first_feedback_within_16_mm": clock.trigger_tick,
        "first_brake_grid_tick": clock.brake_tick,
        "first_feedback_within_15_mm": first_window,
        "window_gates": window_gates,
        "qualified_model_window": bool(window_gates and all(window_gates.values())),
        "min_finger_position_m": min(min(record["finger_positions_m"]) for record in observations),
        "forbidden_contact_steps": sum(
            bool(record["forbidden_contacts"]) for record in observations
        ),
        "peak_tracking_error_rad": max(
            record["maximum_tracking_error_rad"] for record in observations
        ),
        "window_speeds_m_s": np.linalg.norm(rows[:, -3:], axis=1).tolist()
        if rows is not None
        else None,
    }
    return report, rows, {"steps": observations, "dispatches": dispatches}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--raw-output", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.candidate = args.candidate.resolve()
    args.raw_output.mkdir(mode=0o700, parents=False)
    analysis, replay, asset, jobs = check_inputs(args)
    lanes, windows, prechecks = {}, {}, {}
    for case in FIT:
        source = args.candidate / ARCHIVE / case
        backend, packed, original, states, handoff, commands, contacts = checkpoint(
            replay, asset, source, case
        )
        try:
            prechecks[case] = verify_original(
                replay, backend, packed, original, states, commands, contacts
            )
            write(args.raw_output / f"{case}-archive-check.json", prechecks[case])
        finally:
            backend.shutdown()
    for case in FIT:
        source = args.candidate / ARCHIVE / case
        for mode, braking in (("zero", False), ("update", True)):
            backend, packed, _, _, handoff, _, _ = checkpoint(replay, asset, source, case)
            try:
                lane = f"{case}/{mode}"
                report, windows[lane], raw = branch(
                    replay, analysis, backend, packed, handoff, jobs[case], braking
                )
                destination = args.raw_output / f"{case}-{mode}.json"
                write(destination, raw)
                lanes[lane] = report | {"raw_sha256": digest(destination)}
            finally:
                backend.shutdown()
    pair = analysis.pair_results(lanes, windows)
    names = {"zero": "no_brake", "update": "feedback_brake"}
    published = {f"{case}/{names[mode]}": lanes[f"{case}/{mode}"] for case in FIT for mode in names}
    write(
        args.output,
        {
            "scope": "offline_native_checkpoint_branches",
            "mujoco_version": mujoco.__version__,
            "archive_replays": prechecks,
            "branches": published,
            "pairs": {names[key]: value for key, value in pair.items()},
            "live_optics_measured": False,
            "hardware_trials": 0,
            "formal_trials": 0,
        },
    )


if __name__ == "__main__":
    main()
