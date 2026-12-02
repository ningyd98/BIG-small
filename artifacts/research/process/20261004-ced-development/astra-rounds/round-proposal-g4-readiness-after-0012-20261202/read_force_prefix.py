"""Cold-read the native force window and close forces on a detached MuJoCo state."""

import hashlib
import json
import sys
from pathlib import Path

import mujoco as mj
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
PRIVATE = CACHE / "g4-readiness-after-0012-force-onset-01"


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def jacobian(packet, nv, sparse):
    count = len(packet["efc_force"])
    values = np.asarray(packet["efc_J"])
    if not sparse:
        return values.reshape((count, nv))
    matrix = np.zeros((count, nv))
    for row, (start, length) in enumerate(zip(
        packet["efc_J_rowadr"], packet["efc_J_rownnz"], strict=True
    )):
        stop = start + length
        matrix[row, packet["efc_J_colind"][start:stop]] = values[start:stop]
    return matrix


def close(matrix, individual, total):
    residual = float(np.max(np.abs(matrix.T @ individual - total)))
    assert residual <= 1e-8 + 1e-8 * np.max(np.abs(total))
    return residual


def partition(packet, model_info, relevant):
    matrix = jacobian(packet, model_info["nv"], model_info["is_sparse"])
    forces = np.array(packet["efc_force"])
    residual = close(matrix, forces, packet["qfrc_constraint"])
    types = np.asarray(packet["efc_type"])
    ids = np.asarray(packet["efc_id"])
    contact_types = (
        mj.mjtConstraint.mjCNSTR_CONTACT_FRICTIONLESS,
        mj.mjtConstraint.mjCNSTR_CONTACT_PYRAMIDAL,
        mj.mjtConstraint.mjCNSTR_CONTACT_ELLIPTIC,
    )
    contact_rows = np.isin(types, contact_types)
    assert len(forces) == len(types) == len(ids)
    assert all(0 <= index < len(packet["contacts"]) for index in ids[contact_rows])
    force_by_finger = {}
    normal_by_finger = {}
    for name, (finger_geom, object_geom, dof) in relevant.items():
        contact_ids = [
            index for index, row in enumerate(packet["contacts"])
            if set(row["geom"]) == {finger_geom, object_geom} and row["constraint_address"] >= 0
        ]
        rows_for_finger = contact_rows & np.isin(ids, contact_ids)
        force_by_finger[name] = float(matrix[rows_for_finger, dof] @ forces[rows_for_finger])
        normal_by_finger[name] = [
            packet["contacts"][index]["contact_frame_wrench"][0] for index in contact_ids
        ]
    return residual, force_by_finger, normal_by_finger


def detached_residual(model, state, packet, object_y_dof):
    mask = int(mj.mjtState.mjSTATE_INTEGRATION)
    mj.mj_setState(model, state, np.array(packet["integration_state"]), mask)
    for name in ("qpos", "qvel", "ctrl", "qfrc_applied", "xfrc_applied", "qacc_warmstart"):
        assert np.array_equal(getattr(state, name), packet[name]), name
    assert not np.any(state.xfrc_applied)
    assert state.time == packet["t"]
    mj.mj_forward(model, state)
    forces = np.zeros(model.nv)
    mj.mj_mulM(model, state, forces, state.qacc)
    projected = np.zeros(model.nv)
    mj.mj_mulJacTVec(model, state, projected, state.efc_force)
    assert np.allclose(projected, state.qfrc_constraint, atol=1e-8, rtol=1e-8)
    smooth = state.qfrc_actuator + state.qfrc_passive + state.qfrc_applied - state.qfrc_bias
    residual = float(np.max(np.abs(forces - (smooth + state.qfrc_constraint))))
    assert residual <= 1e-8 + 1e-8 * np.max(np.abs(forces))
    return residual, float(state.qfrc_constraint[object_y_dof])


def physical_windows(physical, first, last):
    observations = physical[first:last + 1]
    summary = {}
    for index, finger in enumerate(("left", "right")):
        contact = {f"{finger}_finger_geom", "object_geom"}
        matches = [
            step["physics_step"] for step in observations
            if any(set(pair) == contact for pair in step["contact_pairs"])
        ]
        peak = max(observations, key=lambda row: row["finger_positions_m"][index])
        summary[finger] = {
            "object_contact_step_count": len(matches),
            "first_object_contact": matches[0] if matches else None,
            "last_object_contact": matches[-1] if matches else None,
            "peak_opening_m": peak["finger_positions_m"][index],
            "peak_step": peak["physics_step"],
            "upper_limit_violations": sum(
                row["finger_positions_m"][index] > row["finger_ranges_m"][index][1] + 0.0001
                for row in observations
            ),
        }
    return summary


def main(output):
    assert mj.__version__ == "3.3.7"
    source = PRIVATE / "native-egl-admitted-01"
    assert (PRIVATE / "native.exit").read_text().strip() == "1"
    assert not any((PRIVATE / "native").iterdir())
    assert (PRIVATE / "native-egl-admitted.exit").read_text().strip() == "0"
    plan = read(HERE / "plan.json")
    for file, digest in plan["input_sha256"].items():
        assert sha(ROOT / file) == digest, file
    result = read(source / "result.json")
    registration = read(PRIVATE / "registration.json")
    assert result["scene_hash"] == registration["scene_hash"]
    origin = read(Path(
        CACHE / "g4-canonical-v5-owner-01/v5/generation.json"
    ))
    allocation_dir = Path(origin["allocation_directory"])
    assert {f.name: sha(f) for f in allocation_dir.glob("*.json")} == registration["ledger"]
    terminal_step = result["last_integrated_step"]
    physical = read(source / "physical.json")
    controls = read(source / "actuators.json")
    assert [row["physics_step"] for row in physical] == list(range(terminal_step + 1))
    assert [row["physics_step"] for row in controls] == list(range(1, terminal_step + 2))
    assert result["termination"]["reason"] == "STEP_LIMIT" and terminal_step == 2400
    assert result["termination"]["safety_events"] == []
    assert controls[-1]["pre_joint_positions_rad"] == physical[-1]["joint_positions_rad"]
    [action] = read(source / "actions.json")
    assert action["result"]["action_type"] == "MOVE_ABOVE" and action["result"]["success"]
    assert len(read(source / "frames.json")) == 1
    assert read(source / "actual-camera.json")["egl"] == read(source / "egl.json")
    begin, finish = read(source / "fault-events.json")
    assert (begin["event"], finish["event"]) == ("TARGET_MOTION_STARTED", "TARGET_MOTION_FINISHED")
    assert begin["direction_y"] == -1
    start, end = begin["physics_step"], finish["physics_step"]
    actual = physical[start]["object_position_m"][1] - physical[end]["object_position_m"][1]
    assert actual == result["fault_negative_y_m"]
    model_info = read(source / "model.json")
    assert model_info["compiled_model_sha256"] == sha(source / "compiled.mjb")
    model = mj.MjModel.from_binary_path(str(source / "compiled.mjb"))
    state = mj.MjData(model)
    relevant = {
        side: (
            model.geom(f"{side}_finger_geom").id,
            model.geom("object_geom").id,
            int(model.joint(f"finger_{side}_joint").dofadr[0]),
        )
        for side in ("left", "right")
    }
    assert int(model.opt.integrator) == mj.mjtIntegrator.mjINT_RK4
    dynamics = [
        json.loads(line) for line in (source / "force-window.jsonl").read_bytes().splitlines()
    ]
    retained = [row["step"] for row in dynamics]
    assert retained == result["force_steps_retained"]
    onset = result["trigger"]["step"]
    assert retained == sorted(set(range(119, 362)) | set(range(onset - 32, onset + 65)))
    approach = physical_windows(physical, action["end_step"] + 1, terminal_step)
    assert all(row["upper_limit_violations"] == 0 for row in approach.values())
    assert approach["right"]["first_object_contact"] == onset
    force_y_dof = model_info["object_y_dof"]
    aperture_dof = relevant["right"][2]
    forces, native_residuals, detached_residuals, friction_coefficients = [], [], [], []
    window_events = []
    for row in dynamics:
        step = row["step"]
        pre, post = row["pre"], row["post"]
        assert abs(post["t"] - pre["t"] - model.opt.timestep) < 1e-12
        assert abs(post["t"] - physical[step]["sim_time_s"]) < 1e-12
        residual, finger_forces, normals = partition(post, model_info, relevant)
        native_residuals.append(residual)
        detached, object_constraint = detached_residual(model, state, pre, force_y_dof)
        detached_residuals.append(detached)
        if start < step <= end:
            forces.append(pre["qfrc_applied"][force_y_dof])
            friction_coefficients.append(object_constraint)
        if onset <= step < onset + 5:
            window_events.append({
                "step": step,
                "native_right_contact_generalized_n": finger_forces["right"],
                "native_right_actuator_generalized_n": post["qfrc_actuator"][aperture_dof],
                "native_right_contact_normal_n": normals["right"],
                "opening_change_m": (
                    physical[step]["finger_positions_m"][1]
                    - physical[step - 1]["finger_positions_m"][1]
                ),
            })
    record = {
        "scene_hash": registration["scene_hash"],
        "ledger_unchanged": True,
        "physical_samples": len(physical),
        "actual_command_count": len(read(source / "commands.json")),
        "last_pre_control_step": controls[-1]["physics_step"],
        "run": result | {"force_steps_retained": len(retained)},
        "fault_negative_y_m": actual,
        "fault_y_native_applied_n_min_max": [min(forces), max(forces)],
        "fault_y_detached_constraint_n_min_max": [
            min(friction_coefficients), max(friction_coefficients)
        ],
        "only_move_above_completed": True,
        "approach": approach,
        "contact_onset": window_events,
        "native_jacobian_max_residual": max(native_residuals),
        "detached_force_balance_max_residual": max(detached_residuals),
        "rk4_substep_impulse": "NOT_OBSERVED",
        "source_files_sha256": {
            path.name: sha(path) for path in sorted(source.iterdir()) if path.is_file()
        },
    }
    with output.open("x") as stream:
        stream.write(json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    assert sys.flags.isolated and sys.dont_write_bytecode
    main(Path(sys.argv[1]).resolve())
