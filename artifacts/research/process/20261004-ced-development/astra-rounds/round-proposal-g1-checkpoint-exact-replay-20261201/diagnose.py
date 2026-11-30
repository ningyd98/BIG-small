"""Locate the first native replay divergence without supplying archived future state."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import mujoco
import numpy as np

HERE = Path(__file__).resolve().parent
CPU = HERE.parent / "round-proposal-g1-native-brake-binding-20261201"
sys.path.insert(0, str(CPU))
from cpu_checkpoint import (  # noqa: E402
    ARCHIVE,
    FIT,
    ROOT,
    actual_contacts,
    checkpoint,
    digest,
    load_module,
    post_kinematics,
    read,
    write,
)

HISTORICAL = "9ed09852"
CURRENT = "59772a83"


def checked_paths(candidate, plan):
    for name, expected in plan["input_sha256"].items():
        if digest(ROOT / name) != expected:
            raise ValueError(f"changed experiment source {name}")
    paths = {str(name): candidate / name for name in plan["local_readonly_inputs_sha256"]}
    for name, path in paths.items():
        if digest(path) != plan["local_readonly_inputs_sha256"][name]:
            raise ValueError(f"changed archive file {name}")
    fixed = {}
    for name, pin in plan["fixed_git_inputs"].items():
        entry = f"{pin['commit']}:{name}"
        raw = subprocess.check_output(["git", "show", entry], cwd=ROOT)
        blob = subprocess.check_output(["git", "rev-parse", entry], cwd=ROOT, text=True)
        path = candidate / name
        if (
            blob.strip() != pin["git_blob"]
            or hashlib.sha256(raw).hexdigest() != pin["sha256"]
            or path.read_bytes() != raw
        ):
            raise ValueError(f"changed historical Git file {name}")
        fixed[path.name] = path
    return paths, fixed


def model_meta(model):
    return {
        "integrator": int(model.opt.integrator),
        "solver": int(model.opt.solver),
        "gravity": model.opt.gravity.tolist(),
        "timestep": model.opt.timestep,
        "iterations": model.opt.iterations,
        "solver_tolerance": model.opt.tolerance,
        "gains": model.actuator_gainprm.tolist(),
        "gear": model.actuator_gear.tolist(),
        "damping": model.dof_damping.tolist(),
        "body_mass": model.body_mass.tolist(),
        "body_inertia": model.body_inertia.tolist(),
    }


def probe(backend):
    model, data = backend._model, backend._data
    q = data.qpos[:7]
    target = backend._target_positions
    gain = model.actuator_gainprm[:7, 0]
    bias = data.qfrc_bias[:7]
    control_before_feedforward = q + np.clip(target - q, -0.10, 0.10)
    controlled = np.clip(control_before_feedforward + bias / gain, *model.actuator_ctrlrange[:7].T)
    return {
        "q": data.qpos.tolist(),
        "dq": data.qvel.tolist(),
        "warmstart": data.qacc_warmstart.tolist(),
        "act": data.act.tolist(),
        "qacc": data.qacc.tolist(),
        "ctrl": data.ctrl.tolist(),
        "target": target.tolist(),
        "gain": gain.tolist(),
        "bias": bias.tolist(),
        "bias_over_gain": (bias / gain).tolist(),
        "pre_feedforward": control_before_feedforward.tolist(),
        "predicted_control": controlled.tolist(),
        "contacts": [list(pair) for pair in actual_contacts(data)],
    }


def apply_probe(backend, start, values):
    original_apply = backend._apply_control

    def record():
        tick = backend.total_physics_steps
        if tick in (0, start):
            values[str(tick)] = probe(backend)
        original_apply()
        if tick in (0, start):
            values[str(tick)]["written_control"] = backend._data.ctrl.tolist()

    backend._apply_control = record


def check_track(replay, backend, source, start, count, start_at, checkpoint_state=None):
    with np.load(source / "normal.npz") as archive:
        expected = {key: archive[key][:count] for key in archive.files}
    contacts = {
        step: sorted((c[0], c[1]) for c in records)
        for step, records in json.loads(
            gzip.decompress((source / "contact-manifolds.json.gz").read_bytes())
        )
        if step < count
    }
    commands = defaultdict(list)
    for row in read(source / "commands.json"):
        if start_at <= row["physics_step"] < count - 1:
            commands[row["physics_step"]].append(row)
    if checkpoint_state is not None:
        replay.restore(backend, checkpoint_state)
    controls = {}
    apply_probe(backend, start, controls)
    scratch = mujoco.MjData(backend._model)
    errors, selected = {}, {}
    first_divergence = None
    with backend.observe_physics_steps(lambda _row: None):
        for tick in range(start_at, count):
            data = backend._data
            post_kinematics(backend, scratch)
            actual = (
                data.qpos,
                data.qvel,
                data.ctrl,
                backend._target_positions,
                scratch.site("tcp").xpos,
                scratch.geom("object_geom").xpos,
                scratch.geom("object_geom").xmat.reshape(3, 3),
            )
            recorded = (
                expected["q"][tick],
                expected["qvel"][tick],
                expected["ctrl"][tick],
                expected["command_q"][tick],
                expected["tcp"][tick],
                expected["centers"][tick, 10],
                expected["rotation"][tick, 10],
            )
            names = ("q", "dq", "ctrl", "target", "tcp", "object", "rotation")
            differences = {
                name: float(np.max(np.abs(a - b)))
                for name, a, b in zip(names, actual, recorded, strict=True)
            }
            differences["time"] = abs(data.time - tick / 240)
            discrete = bool(
                backend.total_physics_steps == tick
                and expected["step"][tick] == tick
                and backend._gripper_open == expected["command_open"][tick]
                and actual_contacts(data) == contacts[tick]
            )
            for name, error in differences.items():
                errors[name] = max(errors.get(name, 0.0), error)
            if first_divergence is None and (max(differences.values()) > 1e-9 or not discrete):
                first_divergence = {"tick": tick, "errors": differences, "discrete_match": discrete}
            if tick in {0, 1, start, start + 1, start + 8}:
                selected[str(tick)] = {"errors": differences, "discrete_match": discrete}
            if tick < count - 1:
                for row in commands[tick]:
                    replay.actuate(backend, row)
                backend.step(1)
    return {
        "first_divergence": first_divergence,
        "maximum_residual_si": errors,
        "observations": selected,
        "control_probe": controls,
    }


def matrix(args, paths, fixed):
    config = next(
        path
        for name, path in paths.items()
        if args.backend in name and path.name == "runtime-build.json"
    )
    runtime = config.parent
    asset = next(
        path
        for name, path in paths.items()
        if args.backend in name and name.endswith("end_wings_v1.xml")
    )
    sys.path.insert(0, str(runtime / "src"))
    replay = load_module("g1_exact_historical_helpers", fixed["brake-physics-replay.py"])
    loaded = Path(replay.native.__file__).resolve()
    if not loaded.is_relative_to(runtime):
        raise ValueError("native backend resolved outside the exact runtime source")
    archive = load_module("g1_exact_capture_setup", fixed["handoff-physics-native.py"])
    if mujoco.__version__ != "3.3.7":
        raise ValueError("unexpected MuJoCo native version")
    results = {}
    for case, (seed, start) in FIT.items():
        source = args.candidate / ARCHIVE / case
        restored, packed, *_ = checkpoint(replay, asset, source, case)
        try:
            model = model_meta(restored._model)
            direct = check_track(replay, restored, source, start, start + 9, start, packed)
        finally:
            restored.shutdown()
        if args.backend == HISTORICAL:
            live, metadata = archive.setup(args.candidate, case)
            if int(metadata["seed"]) != seed:
                raise ValueError("historical seed differs")
        else:
            reg = archive.REG["fresh_poses"][case]
            angle = np.deg2rad(reg["yaw_deg"])
            c, s = float(np.cos(angle)), float(np.sin(angle))
            row = {
                "object_position_m": reg["object_center_m"],
                "object_geom_rotation_row_major": [c, -s, 0, s, c, 0, 0, 0, 1],
                "joint_positions_rad": [-0.8, 0, 0, 0, 0, 0, 0],
                "finger_positions_m": [0.04, 0.04],
            }
            live = replay.init(asset, row, {"case": {"seed": seed}})
        try:
            if model_meta(live._model) != model:
                raise ValueError("fresh model differs from restored model")
            continuous = check_track(replay, live, source, start, start + 9, 0)
        finally:
            live.shutdown()
        direct_ctrl = direct["control_probe"][str(start)]
        continuous_ctrl = continuous["control_probe"][str(start)]
        observed = (
            np.array(direct_ctrl["written_control"][:7]) - continuous_ctrl["written_control"][:7]
        )
        explained = (
            np.array(direct_ctrl["predicted_control"]) - continuous_ctrl["predicted_control"]
        )
        results[case] = {
            "handoff_step": start,
            "direct": direct,
            "continuous": continuous,
            "signed_control_delta_rad": observed.tolist(),
            "signed_control_prediction_rad": explained.tolist(),
            "signed_feedforward_delta_rad": (
                np.array(direct_ctrl["bias_over_gain"]) - continuous_ctrl["bias_over_gain"]
            ).tolist(),
            "signed_unexplained_control_rad": (observed - explained).tolist(),
        }
    module_dir = Path(mujoco.__file__).parent
    binaries = {path.name: digest(path) for path in sorted(module_dir.glob("libmujoco.so*"))}
    return {
        "backend_sha256": digest(loaded),
        "asset_sha256": digest(asset),
        "engine": mujoco.__version__,
        "engine_binaries": binaries,
        "model": model,
        "cases": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--backend", choices=[HISTORICAL, CURRENT])
    args = parser.parse_args()
    args.candidate = args.candidate.resolve()
    plan = read(args.plan)
    paths, fixed = checked_paths(args.candidate, plan)
    if args.backend:
        print(json.dumps(matrix(args, paths, fixed), allow_nan=False, sort_keys=True))
        return
    if args.output is None:
        parser.error("--output is required without --backend")
    variants = {
        variant: json.loads(
            subprocess.check_output(
                [
                    sys.executable,
                    str(Path(__file__).resolve()),
                    "--candidate",
                    str(args.candidate),
                    "--plan",
                    str(args.plan),
                    "--backend",
                    variant,
                ],
                cwd=ROOT,
            )
        )
        for variant in [HISTORICAL, CURRENT]
    }
    a, b = variants.values()
    if any(a[key] != b[key] for key in ("asset_sha256", "model", "engine", "engine_binaries")):
        raise ValueError("physics parameter mismatch across the two generations")
    write(
        args.output,
        {"variants": variants, "candidate_branches": 0, "hardware_trials": 0, "formal_trials": 0},
    )


if __name__ == "__main__":
    main()
