"""Record an original offline teacher prefix with optional read-only dynamics samples."""

import json
import sys
import time
from dataclasses import asdict
from pathlib import Path
from unittest.mock import patch

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from read_finger_history import CACHE, PRIVATE, read, sha, validate_inputs  # noqa: E402

OWNER = CACHE / "g4-canonical-v5-owner-01"
RUNTIME = OWNER / "runtime"
H5 = OWNER / "v5/generation.json"
FIRST_SEED = 2026120201
egl_dir = HERE.parent / "round-proposal-g4-sol62-grasp-prefix-20261202"
sys.path[:0] = [str(RUNTIME / "src"), str(RUNTIME), str(egl_dir)]

import egl_probe  # noqa: E402

from cloud_edge_robot_arm.datasets.rgbd.models import DatasetConfig, SceneSpec  # noqa: E402
from cloud_edge_robot_arm.datasets.rgbd.scene_sampler import sample_scene  # noqa: E402
from cloud_edge_robot_arm.datasets.rgbd.teacher import (  # noqa: E402
    EpisodeRecorder,
    run_teacher_episode,
)
from cloud_edge_robot_arm.research.protocol_evidence import _eligible  # noqa: E402
from cloud_edge_robot_arm.research.protocol_generation import _physical_key  # noqa: E402
from cloud_edge_robot_arm.simulation.config import SimulatorConfig  # noqa: E402
from cloud_edge_robot_arm.simulation.models import PhysicalFault, PhysicalFaultType  # noqa: E402
from cloud_edge_robot_arm.simulation.mujoco.skill_robot import MuJoCoSkillRobot  # noqa: E402
from cloud_edge_robot_arm.vision.capture import MuJoCoCaptureSession  # noqa: E402


class PrefixComplete(Exception):
    """Stop the development program after the actual second skill frame."""


def put(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


def collection_doc():
    sealed = read(H5)
    origin = Path(sealed["origin_directory"])
    archive = read(origin / "history.json")
    assert archive["complete"] and not archive["unresolved_sources"]
    pools = read(origin / "pools.json")
    keys, hashes, groups = (
        set(archive[name]) for name in ("physical_keys", "scene_hashes", "group_ids")
    )
    for members in (
        pools[name] for name in ("foundation", "selection", "power", "formal", "ood", "recovery")
    ):
        for row in members:
            scene = row.get("scene") or row["base_assignment"]["scene"]
            keys.add(_physical_key(scene["scene_parameters"]))
            identity = SceneSpec.model_validate(scene)
            hashes.add(identity.scene_hash)
            groups.add(identity.group_id)
    used = []
    config = DatasetConfig(
        dataset_id="g4-finger-development", model_path="assets/robots/franka_panda/scene.xml"
    )
    for seed in range(FIRST_SEED, FIRST_SEED + 8):
        candidate = sample_scene(config, seed)
        body = candidate.model_dump(mode="json")
        shape = _physical_key(candidate.scene_parameters)
        allowed = _eligible(
            {"scene": body, "scene_hash": candidate.scene_hash}, read(origin / "recipe.json")
        )
        if (
            shape in keys
            or candidate.scene_hash in hashes
            or candidate.group_id in groups
            or not allowed
        ):
            used.append(
                {
                    "seed": seed,
                    "already_seen": shape in keys
                    or candidate.scene_hash in hashes
                    or candidate.group_id in groups,
                    "within_original_workspace": allowed,
                }
            )
            continue
        break
    else:
        raise RuntimeError("all predetermined developer candidates are occupied or ineligible")
    return {
        "scene": body,
        "scene_hash": candidate.scene_hash,
        "source_h5_sha256": sha(H5),
        "prior_physical_keys": len(keys),
        "configuration": config.model_dump(mode="json"),
        "origin_ledger": {
            path.name: sha(path) for path in Path(sealed["allocation_directory"]).glob("*.json")
        },
        "preselected_rejections": used,
        "faculty": "ISOLATED_OFFLINE_DEVELOPMENT_PREFIX",
    }


def retained_state(mj, model, data):
    spec = int(mj.mjtState.mjSTATE_INTEGRATION)
    vector = np.empty(mj.mj_stateSize(model, spec))
    mj.mj_getState(model, data, vector, spec)
    return vector


def forces(mj, model, data):
    retained = retained_state(mj, model, data)
    contacts = []
    for index in range(data.ncon):
        contact = data.contact[index]
        force = np.zeros(6)
        if contact.efc_address >= 0:
            mj.mj_contactForce(model, data, index, force)
        contacts.append(
            {
                "geom": [int(contact.geom1), int(contact.geom2)],
                "pos": contact.pos.tolist(),
                "frame": contact.frame.tolist(),
                "dist_m": contact.dist,
                "dim": contact.dim,
                "constraint_address": contact.efc_address,
                "contact_frame_wrench": force.tolist(),
            }
        )
    arrays = (
        "qpos",
        "qvel",
        "ctrl",
        "act",
        "actuator_force",
        "qfrc_actuator",
        "qfrc_passive",
        "qfrc_bias",
        "qfrc_applied",
        "xfrc_applied",
        "qfrc_constraint",
        "qacc",
        "qacc_warmstart",
        "solver_niter",
        "actuator_length",
        "actuator_velocity",
        "actuator_moment",
        "moment_rowadr",
        "moment_rownnz",
        "moment_colind",
        "efc_type",
        "efc_id",
        "efc_state",
        "efc_force",
        "efc_J",
        "efc_J_rowadr",
        "efc_J_rownnz",
        "efc_J_colind",
    )
    result = {name: getattr(data, name).tolist() for name in arrays}
    assert np.array_equal(retained, retained_state(mj, model, data))
    return result | {"integration_state": retained.tolist(), "t": data.time, "contacts": contacts}


def model_details(mj, model):
    fields = (
        "jnt_qposadr",
        "jnt_dofadr",
        "jnt_range",
        "dof_armature",
        "dof_damping",
        "geom_bodyid",
        "geom_contype",
        "geom_conaffinity",
        "geom_friction",
        "geom_solref",
        "geom_solimp",
        "body_mass",
        "body_inertia",
        "actuator_trnid",
        "actuator_gear",
        "actuator_gainprm",
        "actuator_biasprm",
        "actuator_ctrlrange",
        "pair_geom1",
        "pair_geom2",
    )
    result = {name: getattr(model, name).tolist() for name in fields}
    for name, enum, total in (
        ("joint_names", mj.mjtObj.mjOBJ_JOINT, model.njnt),
        ("geom_names", mj.mjtObj.mjOBJ_GEOM, model.ngeom),
        ("actuator_names", mj.mjtObj.mjOBJ_ACTUATOR, model.nu),
    ):
        result[name] = [mj.mj_id2name(model, enum, idx) for idx in range(total)]
    return result | {
        "nv": model.nv,
        "integrator": int(model.opt.integrator),
        "physics_dt_s": model.opt.timestep,
        "is_sparse": bool(mj.mj_isSparse(model)),
        "solver": int(model.opt.solver),
        "integration_state_mask": int(mj.mjtState.mjSTATE_INTEGRATION),
        "solver_tolerance": model.opt.tolerance,
    }


def qualified_context(backend, expected, phase, action_count, frame_count, fingerprint):
    assert action_count == 0
    camera = backend._camera
    renderer = getattr(camera, "_renderer", None)
    if renderer is None:
        assert phase == "AFTER_SETTLE"
        return None
    renderer._gl_context.make_current()
    confirmation = fingerprint()
    assert confirmation == expected
    return {
        "phase": phase,
        "physics_step": backend.total_physics_steps,
        "trajectory_frames": frame_count,
        "completed_actions": action_count,
        "backend_commands": len(backend.command_records),
        "egl": confirmation,
    }


def mode_path(mode):
    assert mode in {"A", "B"}
    folder = PRIVATE / f"{mode}-recovered"
    assert not folder.exists() and not folder.is_symlink() and folder == folder.resolve()
    return folder


def completed_baseline(path, scene_hash):
    baseline = read(path / "result.json")
    assert baseline["termination"]["reason"] == "DEVELOPMENT_PREFIX_COMPLETE"
    assert baseline["scene_hash"] == scene_hash and 120 < baseline["last_step"] <= 2400
    assert len(read(path / "actions.json")) == len(read(path / "frames.json")) == 2
    assert all(action["result"]["success"] for action in read(path / "actions.json"))
    assert read(path / "actual-camera.json")["egl"] == read(path / "egl.json")


def run(mode, registered):
    folder = mode_path(mode)
    folder.mkdir(mode=0o700)
    egl = egl_probe.minimal_context()
    put(folder / "egl.json", egl)
    config = SimulatorConfig(
        **read(CACHE / "g4-canonical-prefix-0012-01/recovery-0012/raw/execution-plan.json")[
            "config"
        ]
    )
    scene = SceneSpec.model_validate(registered["scene"])
    actions, observations, actuators = [], [], []
    recorder = EpisodeRecorder()
    start = time.monotonic()
    terminal = None
    actual_camera = None
    with MuJoCoCaptureSession(config) as capture, (folder / "dynamics.jsonl").open("x") as stream:
        capture.apply_scene(scene)
        backend = capture._backend
        model, data, mj = backend._model, backend._data, backend._mujoco
        put(folder / "model.json", model_details(mj, model))
        mj.mj_saveModel(model, str(folder / "compiled.mjb"), None)
        original_step = mj.mj_step

        def watch(expected_model, expected_data):
            assert expected_model is model and expected_data is data
            pending = backend.total_physics_steps + 1
            assert pending <= 2400 and time.monotonic() - start <= 300
            if mode == "A":
                return original_step(expected_model, expected_data)
            before = forces(mj, model, data)
            returned = original_step(expected_model, expected_data)
            after = forces(mj, model, data)
            assert stream.tell() < 900 * 2**20
            stream.write(
                json.dumps({"step": pending, "pre": before, "post": after}, allow_nan=False) + "\n"
            )
            return returned

        def record(row):
            if not observations or row.physics_step != observations[-1].physics_step:
                observations.append(row)

        def observe_context(phase):
            nonlocal actual_camera
            actual_camera = qualified_context(
                backend,
                egl,
                phase,
                len(actions),
                len(recorder.frames),
                egl_probe.current_fingerprint,
            )
            if actual_camera is not None:
                put(folder / "actual-camera.json", actual_camera)

        def checkpoint(phase):
            if phase == "AFTER_CAPTURE" and not actions and actual_camera is None:
                observe_context(phase)
            if phase == "BEFORE_ACTION":
                assert actual_camera is not None
            if phase == "AFTER_CAPTURE" and len(actions) == 2:
                raise PrefixComplete

        try:
            record(backend.current_physics_observation())
            with (
                patch.object(mj, "mj_step", watch),
                backend.observe_actuator_steps(actuators.append),
            ):
                with backend.observe_physics_steps(record):
                    backend.step(120)
                    observe_context("AFTER_SETTLE")
                    backend.inject_fault(
                        PhysicalFault(
                            PhysicalFaultType.TARGET_MOTION,
                            {"direction_y": -1.0, "speed_m_s": 0.02, "duration_s": 1.0},
                        )
                    )
                    for _ in range(242):
                        if any(
                            row["event"] == "TARGET_MOTION_FINISHED"
                            for row in backend.fault_records
                        ):
                            break
                        backend.step(1)
                    assert any(
                        row["event"] == "TARGET_MOTION_FINISHED" for row in backend.fault_records
                    )
                robot = MuJoCoSkillRobot(backend)
                outcome = run_teacher_episode(
                    scene,
                    robot,
                    recorder,
                    settle_steps=0,
                    physical_observer=record,
                    action_observer=actions.append,
                    execution_checkpoint=checkpoint,
                )
                terminal = asdict(outcome)
        except PrefixComplete:
            terminal = {"reason": "DEVELOPMENT_PREFIX_COMPLETE"}
        finally:
            put(folder / "physical.json", [asdict(item) for item in observations])
            put(folder / "actuators.json", [asdict(item) for item in actuators])
            put(folder / "actions.json", actions)
            put(folder / "commands.json", backend.command_records)
            put(folder / "fault-events.json", backend.fault_records)
            put(
                folder / "frames.json", [frame.model_dump(mode="json") for frame in recorder.frames]
            )
            put(
                folder / "result.json",
                {
                    "termination": terminal,
                    "slots_consumed": 0,
                    "live_cloud_requests": 0,
                    "last_step": backend.total_physics_steps,
                    "scene_hash": scene.scene_hash,
                    "total_wall_s": time.monotonic() - start,
                },
            )
        assert len(actions) <= 2 and len(recorder.frames) <= 2
        assert terminal is not None


def deny_network(event, _args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.bind"}:
        raise RuntimeError("independent developer evidence is offline")


def main(stage):
    assert sys.flags.isolated and sys.dont_write_bytecode and Path.cwd() == RUNTIME
    sys.addaudithook(deny_network)
    validate_inputs()
    expected = read(PRIVATE / "history.json")["original_allocations"]
    prepared = collection_doc()
    assert prepared["origin_ledger"] == expected
    if stage == "register":
        put(PRIVATE / "registration.json", prepared)
        print(prepared["scene"]["seed"])
        return
    assert stage in {"A", "B"} and prepared == read(PRIVATE / "registration.json")
    if stage == "B":
        completed_baseline(PRIVATE / "A-recovered", prepared["scene_hash"])
    run(stage, prepared)
    assert collection_doc()["origin_ledger"] == expected
    validate_inputs()


if __name__ == "__main__":
    main(sys.argv[1])
