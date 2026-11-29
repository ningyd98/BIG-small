"""Replay the frozen mechanical path and sample only six original-HOLD branches."""

import argparse
import importlib.util
import sys
from pathlib import Path
from unittest.mock import patch

import mujoco
import numpy as np
from scripts.graduation.dynamic_vision import plain
from scripts.graduation.g1_clearance_score import verify_generation
from scripts.graduation.g1_complete_cv_geometry import Model
from scripts.graduation.g1_complete_cv_motion import MotionGeometry
from scripts.graduation.g1_complete_cv_payload import (
    AXES,
    PayloadClearance,
    object_matrix,
    positive_support,
    snapshot,
)
from scripts.graduation.g1_dual_trials import RegisteredAssemblyBackend
from scripts.graduation.g1_lift55_qualification import QualificationLiftReference
from scripts.graduation.perception_io import ROOT, pinned, read, sha, write

from cloud_edge_robot_arm.simulation.config import SimulatorConfig
from cloud_edge_robot_arm.simulation.models import JointCommand

HERE = Path(__file__).resolve().parent
REPO = next(p for p in HERE.parents if (p / ".git").exists())
PLAN = read(HERE / "plan.json")
RAW = REPO / PLAN["instance"]
OUT = REPO / PLAN["output"]
SLOTS = PLAN["profile"]
BODY = "g1_dual_id8_plate"
TABLE = ("object_geom", "table")
FINGERS = {("left_finger_geom", "object_geom"), ("object_geom", "right_finger_geom")}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def tool(label, name):
    p = HERE.parent / label / name
    spec = importlib.util.spec_from_file_location(p.stem, p)
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(p.parent))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    return module


def verify():
    require(ROOT == (REPO / PLAN["runtime"]).resolve(), "wrong original runtime import")
    verify_generation(ROOT, PLAN["sha256"][PLAN["runtime"] + "/runtime-build.json"])
    for file, expected in PLAN["sha256"].items():
        require(sha(REPO / file) == expected, "source changed: " + file)


def original_path(b, authority, paired, prefix, truth):
    path, quat = authority.path_contract()
    ref = QualificationLiftReference(
        b,
        path.start_m,
        path.target_m,
        quat,
        control_steps=5,
        timeout_s=8,
        max_velocity=0.5,
        max_acceleration=5 / 3,
        initialize_load_from_feedback=False,
    )
    recovered = {row["physics_step"]: row for row in read(REPO / PLAN["mechanical_route"])["rows"]}
    old = read(RAW.parent / "lift-qualification-trace.json")
    original_packed = {r["physics_step"]: r for r in old["before_integrations"]}
    entry_frames = {r["state"]["physics_step"]: r["state"] for r in old["frames"]}
    cmd = read(RAW / "backend-commands.json")
    target = {
        r["physics_step"]: r["target_positions_rad"]
        for r in cmd
        if 1632 <= r["physics_step"] < 1848 and r["type"] == "joint_target"
    }
    angles, velocity = b._data.qpos[:7].copy(), np.zeros(7)
    bounds = b._model.jnt_range[:7]
    saved = {}
    actual = 0
    emitted = 0
    peak_z = path.start_m[2]

    def observe(event):
        nonlocal actual
        k = event.physics_step - 1
        if k in original_packed:
            original = original_packed[k]
            require(
                prefix.packed(b).tolist() == original["integration"]
                and b._data.ctrl.tolist() == original["ctrl"],
                f"original applied drive or state did not close at {k}",
            )
            actual += 1

    with b.observe_actuator_steps(observe):
        for k in range(1632, 2282):
            row = plain(b.current_physics_observation())
            if k <= 2281:
                require(authority.same_state(recovered[k], row), f"counterfactual main trace drift at {k}")
            else:
                recovered[k] = row
            if k <= 1848:
                require(authority.same_state(truth[k], row), f"true original state mismatch at {k}")
                if k in entry_frames:
                    original = entry_frames[k]
                    require(
                        prefix.packed(b).tolist() == original["integration"]
                        and b._data.qfrc_bias[:7].tolist() == original["qfrc_bias_arm"]
                        and b._target_positions.tolist() == original["arm_target"]
                        and len(b.command_records) == original["command_count"],
                        f"original exact cache or phase differs at {k}",
                    )
            reason = authority.mechanical_check(row, path, peak_z, k > 1848, bounds)
            require(reason is None, f"mechanical main trace differs at {k}: {reason}")
            peak_z = max(peak_z, row["tcp_position_m"][2])
            if k in SLOTS:
                require(
                    not b._pending_joint_targets and not b.estop_engaged,
                    f"unexpected command queue or stop flag at {k}",
                )
                saved[k] = paired.clone_context(b, prefix)
            if k == 2281:
                break
            if (k - 1632) % 5 == 0:
                goal = ref.joint_target(k - 1632, 5)
                needed = np.clip((goal - angles) / (5 / 240), -0.5, 0.5)
                velocity += np.clip(needed - velocity, -(5 / 3) * (5 / 240), (5 / 3) * (5 / 240))
                angles += velocity * (5 / 240)
                if k < 1848:
                    require(angles.tolist() == target[k], f"original arm command mismatch at {k}")
                    emitted += 1
                b.apply_joint_targets(JointCommand(positions=angles.tolist(), max_velocity=0.5))
            require(b.step(1).physics_steps == 1, "unexpected path integration")
            ref.observe_step()
    require(
        actual == 216 and emitted == 44 and list(saved) == SLOTS, "incomplete main-path evidence"
    )
    return saved, recovered


def run():
    authority=tool("round-g1-t01-lift-mechanical-authority-20261126","original_lift_mechanical_bound.py")
    prefix=tool("round-g1-t01-lift-entry-force-cache-20261126","replay_entry_cache.py")
    helper=tool("round-g1-t01-lift55-force-init-qualification-20261126","screen_force_initialization.py")
    allocation,commands,truth,reset=helper.source_inputs()
    cfg=allocation["case"]
    asset=ROOT/cfg["asset_path"]
    tape=None
    packed={}
    for kind in ("carry","slide"):
        for iterations in (0,5):
            label=f"{kind}-{iterations}"
            dest=OUT/label
            dest.mkdir()
            b=RegisteredAssemblyBackend(dest,cfg)
            with patch.multiple(mujoco,Renderer=prefix.prohibited,mjr_render=prefix.prohibited):
                b.initialize(SimulatorConfig(model_path=str(asset),seed=cfg["visual_seed"],physics_dt_s=1/240,
                                            render_rgb=True,render_depth=True,domain_randomization=False))
                with prefix.no_render_context()(b,b.shutdown):
                    b._model.opt.noslip_iterations=iterations
                    if kind=="carry" and iterations==0:
                        helper.cpu_entry(b,prefix,commands,truth,reset)
                        _,hist=original_path(b,authority,None,prefix,truth)
                        tape=list(b.command_records)
                        history=[truth[t] if t<1632 else hist[t] for t in range(2282)]
                    else:
                        req=dict(reset)
                        for k in ("object_pose","target_region_pose"):
                            req[k]=prefix.Pose(**req[k])
                        b.reset(prefix.PhysicalScenarioConfig(**req))
                        history=[plain(b.current_physics_observation())]
                        cursor=0
                        for t in range(2281 if kind=="carry" else 120):
                            if kind=="carry":
                                while cursor<len(tape) and tape[cursor]["physics_step"]==t:
                                    cmd=tape[cursor]
                                    if cmd["type"]=="hold_current_joints":
                                        b.hold_current_joints()
                                    else:
                                        prefix.replay_command(b,cmd)
                                    cursor+=1
                            b.step()
                            history.append(plain(b.current_physics_observation()))
                        if kind=="carry":
                            assert cursor==len(tape)
                    if kind=="carry":
                        for t in range(360):
                            if t==120:
                                b.apply_gripper_command(prefix.GripperCommand(open=True))
                            b.step()
                            history.append(plain(b.current_physics_observation()))
                    else:
                        adr=b._model.jnt_dofadr[b._model.joint("object_free").id]
                        b._data.qvel[adr]=0.2
                        for _ in range(120):
                            b.step()
                            history.append(plain(b.current_physics_observation()))
                    assert b._model.opt.noslip_iterations==iterations
                    path=dest/"trajectory.json"
                    fields=("physics_step","object_geom_position_m","object_linear_velocity_m_s","contact_pairs","finger_positions_m","gripper_open")
                    write(path,[{k:row[k] for k in fields} for row in history])
                    write(dest/"commands.json",b.command_records)
                    packed[label]=dict(steps=b.total_physics_steps,trajectory=sha(path),commands=sha(dest/"commands.json"))
    write(OUT/"seal.json",dict(plan=sha(HERE/"plan.json"),driver=sha(Path(__file__)),runs=packed))

if __name__=="__main__":
    verify()
    OUT.mkdir(exist_ok=False)
    try:
        run()
    except Exception as exc:
        write(OUT/"failure.json",dict(reason=str(exc),type=type(exc).__name__))
        raise
