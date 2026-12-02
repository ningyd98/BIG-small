"""One source-bound MuJoCo prefix with safety stop before the next integration."""

import json
import shutil
import sys
import time
from dataclasses import asdict
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from force_window import PrefixStopped, Window, check_pending, target_delta  # noqa: E402

ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
PRIVATE = CACHE / "g4-readiness-after-0012-force-onset-01"
OLD = CACHE / "g4-right-finger-mechanism-dev-01"
PREVIOUS = HERE.parent / "round-proposal-g4-right-finger-mechanism-20261202"
sys.path.insert(0, str(PREVIOUS))

import run_finger_control as frozen  # noqa: E402

from cloud_edge_robot_arm.simulation.mujoco.episode_evaluator import (  # noqa: E402
    CompletionCriteria,
    _safety_events,
    sample_physical_observation,
)

read, sha, put = frozen.read, frozen.sha, frozen.put
RUNTIME = frozen.RUNTIME
LIMIT_BYTES = 2 * 2**30


def inputs():
    plan = read(HERE / "plan.json")
    for file, digest in plan["input_sha256"].items():
        assert sha(ROOT / file) == digest, file
    return plan


def register(plan):
    header = read(frozen.H5)
    origin = Path(header["origin_directory"])
    ledger = {
        path.name: sha(path) for path in Path(header["allocation_directory"]).glob("*.json")
    }
    assert ledger == plan["initial_allocation_sha256"] and len(ledger) == 12
    archive = read(origin / "history.json")
    assert archive["complete"] and not archive["unresolved_sources"]
    keys, groups, hashes = (
        set(archive[name]) for name in ("physical_keys", "group_ids", "scene_hashes")
    )
    pools = read(origin / "pools.json")
    old = read(OLD / "registration.json")["scene"]
    for row in [
        member for name in ("foundation", "selection", "power", "formal", "ood", "recovery")
        for member in pools[name]
    ] + [{"scene": old}]:
        scene = frozen.SceneSpec.model_validate(row.get("scene") or row["base_assignment"]["scene"])
        keys.add(frozen._physical_key(scene.scene_parameters))
        groups.add(scene.group_id)
        hashes.add(scene.scene_hash)
    config = frozen.DatasetConfig(
        dataset_id="g4-finger-development", model_path="assets/robots/franka_panda/scene.xml"
    )
    recipe = read(origin / "recipe.json")
    rejected = []
    for seed in range(2026120202, 2026120210):
        scene = frozen.sample_scene(config, seed)
        row = {"scene": scene.model_dump(mode="json"), "scene_hash": scene.scene_hash}
        if (
            frozen._physical_key(scene.scene_parameters) not in keys
            and scene.group_id not in groups and scene.scene_hash not in hashes
            and frozen._eligible(row, recipe)
        ):
            return row | {
                "seed": seed,
                "prior_physical_keys": len(keys),
                "earlier_rejected_seeds": rejected,
                "ledger": ledger,
                "source_h5_sha256": sha(frozen.H5),
                "scope": "INDEPENDENT_SIMULATOR_DEVELOPMENT",
            }
        rejected.append(seed)
    raise ValueError("none of the eight fixed seeds meets the geometry and isolation rules")


def run(registration):
    assert shutil.disk_usage(PRIVATE).free > 10 * 2**30 + LIMIT_BYTES + 64 * 2**20
    directory = PRIVATE / "native-egl-admitted-01"
    directory.mkdir(mode=0o700)
    camera = frozen.egl_probe.minimal_context()
    put(directory / "egl.json", camera)
    config = frozen.SimulatorConfig(
        **read(
            CACHE / "g4-canonical-prefix-0012-01/recovery-0012/raw/execution-plan.json"
        )["config"]
    )
    scene = frozen.SceneSpec.model_validate(registration["scene"])
    criteria = CompletionCriteria(object_id="object", target_region_id="target_region")
    recorder = frozen.EpisodeRecorder()
    actions, physical, controls = [], [], []
    phase = "SETTLE"
    camera_verified = False
    start = time.clock_gettime(time.CLOCK_BOOTTIME)
    fault_wall = None
    native = None
    stopped = None
    current_spot = None
    fault_delta = None
    with (
        frozen.MuJoCoCaptureSession(config) as capture,
        (directory / "force-window.jsonl").open("x") as stream,
    ):
        capture.apply_scene(scene)
        backend = capture._backend
        model, data, mj = backend._model, backend._data, backend._mujoco
        model_file = directory / "compiled.mjb"
        mj.mj_saveModel(model, str(model_file), None)
        put(directory / "model.json", frozen.model_details(mj, model) | {
            "object_y_dof": int(model.joint("object_free").dofadr[0]) + 1,
            "compiled_model_sha256": sha(model_file),
        })
        original_step = mj.mj_step

        def save(item):
            if stream.tell() > LIMIT_BYTES // 2:
                raise PrefixStopped("OUTPUT_LIMIT", backend.total_physics_steps)
            stream.write(json.dumps(item, sort_keys=True, allow_nan=False) + "\n")

        window = Window(save)

        def watch(expected_model, expected_data):
            nonlocal native
            assert expected_model is model and expected_data is data
            pending = backend.total_physics_steps + 1
            now = time.clock_gettime(time.CLOCK_BOOTTIME)
            check_pending(pending, now - start, fault_elapsed=(
                now - fault_wall if fault_wall is not None else None
            ))
            pre = frozen.forces(mj, model, data)
            returned = original_step(expected_model, expected_data)
            post = frozen.forces(mj, model, data)
            native = {"step": pending, "phase": phase, "pre": pre, "post": post}
            return returned

        def observe(row):
            nonlocal current_spot
            if physical and row.physics_step == physical[-1].physics_step:
                return
            current_spot = row
            physical.append(row)
            safety = _safety_events(sample_physical_observation(row, criteria))
            if row.physics_step == 0:
                if safety:
                    raise PrefixStopped("SAFETY_EVENT", 0, safety_events=safety)
                return
            assert native is not None
            window.accept(native, row, safety)

        def verify_camera(moment):
            nonlocal camera_verified
            receipt = frozen.qualified_context(
                backend, camera, moment, len(actions), len(recorder.frames),
                frozen.egl_probe.current_fingerprint,
            )
            if receipt is not None:
                put(directory / "actual-camera.json", receipt)
                camera_verified = True

        def checkpoint(moment):
            nonlocal phase
            if moment == "AFTER_CAPTURE" and not actions and not camera_verified:
                verify_camera(moment)
            if moment == "BEFORE_ACTION":
                assert camera_verified
                phase = ("MOVE_ABOVE", "APPROACH")[len(actions)]
            if moment == "AFTER_CAPTURE" and len(actions) == 2:
                raise PrefixStopped("APPROACH_RETURNED", backend.total_physics_steps)

        try:
            observe(backend.current_physics_observation())
            with (
                patch.object(mj, "mj_step", watch),
                backend.observe_actuator_steps(controls.append),
            ):
                with backend.observe_physics_steps(observe):
                    backend.step(120)
                    verify_camera("AFTER_SETTLE")
                    phase = "FAULT"
                    fault_wall = time.clock_gettime(time.CLOCK_BOOTTIME)
                    backend.inject_fault(
                        frozen.PhysicalFault(
                            frozen.PhysicalFaultType.TARGET_MOTION,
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
                    [finish] = [
                        row for row in backend.fault_records
                        if row["event"] == "TARGET_MOTION_FINISHED"
                    ]
                    fault_delta = target_delta(
                        physical[120].object_position_m,
                        physical[finish["physics_step"]].object_position_m,
                    )
                outcome = frozen.run_teacher_episode(
                    scene, frozen.MuJoCoSkillRobot(backend), recorder, settle_steps=0,
                    physical_observer=observe, action_observer=actions.append,
                    execution_checkpoint=checkpoint,
                )
                stopped = {"reason": "TEACHER_RETURNED", "outcome": asdict(outcome)}
        except PrefixStopped as end:
            assert backend.total_physics_steps == end.step
            stopped = {"reason": end.reason, "safety_events": list(end.safety_events)}
        finally:
            stream.flush()
            put(directory / "physical.json", [asdict(row) for row in physical])
            put(directory / "actuators.json", [asdict(row) for row in controls])
            put(directory / "commands.json", backend.command_records)
            put(directory / "fault-events.json", backend.fault_records)
            put(directory / "actions.json", actions)
            frames = [frame.model_dump(mode="json") for frame in recorder.frames]
            put(directory / "frames.json", frames)
            put(directory / "result.json", {
                "termination": stopped,
                "phase": phase,
                "last_integrated_step": backend.total_physics_steps,
                "last_observation_step": current_spot.physics_step if current_spot else None,
                "fault_negative_y_m": fault_delta,
                "trigger": window.trigger,
                "force_steps_retained": sorted(window.saved),
                "wall_s": time.clock_gettime(time.CLOCK_BOOTTIME) - start,
                "scene_hash": registration["scene_hash"],
                "cloud_requests": 0,
                "original_slots_consumed": 0,
            })
    assert stopped and len(actions) <= 2 and len(recorder.frames) <= 2
    assert sum(path.stat().st_size for path in directory.iterdir()) < LIMIT_BYTES


if __name__ == "__main__":
    assert sys.flags.isolated and sys.dont_write_bytecode and Path.cwd() == RUNTIME
    sys.addaudithook(frozen.deny_network)
    plan = inputs()
    registration = register(plan)
    if sys.argv[1] == "register":
        put(PRIVATE / "registration.json", registration)
        print(registration["seed"])
    else:
        assert sys.argv[1] == "run" and registration == read(PRIVATE / "registration.json")
        run(registration)
        inputs()
