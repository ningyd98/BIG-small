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
        for k in range(1632, 1849):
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
                saved[k] = [paired.clone_context(b, prefix) for _ in range(2)]
            if k == 1848:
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


def contact_forces(model,data):
    rows=[]
    for i in range(data.ncon):
        con=data.contact[i]
        names=[model.geom(g).name for g in con.geom]
        if "object_geom" not in names or not any(n in names for n in ("left_finger_geom","right_finger_geom")):
            continue
        obj=names.index("object_geom")
        force=np.zeros(6)
        mujoco.mj_contactForce(model,data,i,force)
        frame=con.frame.reshape(3,3)
        velocities=[]
        for geom_id in con.geom:
            j=np.empty((3,model.nv))
            mujoco.mj_jac(model,data,j,None,con.pos,model.geom_bodyid[geom_id])
            velocities.append(j@data.qvel)
        sign=1 if obj==1 else -1
        rows.append(dict(finger=names[1-obj],dim=int(con.dim),mu=con.friction[:2].tolist(),
                         contact_force=force[:3].tolist(),on_object_world_n=(sign*frame.T@force[:3]).tolist(),
                         relative_world_m_s=(velocities[obj]-velocities[1-obj]).tolist()))
    return rows


def branch(b, tick, dest, mode):
    states, speeds, drives, pairs = [], [], [], []
    samples=[]
    positions, rotations, times = [], [], []
    commands_before = len(b.command_records)
    q0 = b._data.qpos[:7].copy()
    b.emergency_stop()
    require(
        [r["type"] for r in b.command_records[commands_before:]]
        == ["hold_current_joints", "emergency_stop"]
        and np.array_equal(b._target_positions, q0)
        and b._pending_joint_targets == []
        and b.estop_engaged
        and not b._gripper_open,
        f"nonoriginal stop contract at {tick}",
    )
    for dt in range(241):
        d = b._data
        samples.append(contact_forces(b._model,d))
        states.append(d.qpos.copy())
        speeds.append(d.qvel.copy())
        drives.append(d.ctrl.copy())
        positions.append(d.geom_xpos.copy())
        rotations.append(d.geom_xmat.copy())
        times.append(float(d.time))
        require(b.total_physics_steps == tick + dt, "wrong absolute branch tick")
        pairs.append([sorted(p) for p in plain(b.current_physics_observation())["contact_pairs"]])
        if dt < 240:
            require(b.step(1).physics_steps == 1, "off-grid stop branch")
    states, speeds, drives = map(np.asarray, (states, speeds, drives))
    if tick == 1840 and mode=="native":
        with np.load(REPO / PLAN["source_stop_reference"], allow_pickle=False) as f:
            require(
                np.array_equal(states, f["q"])
                and np.array_equal(speeds, f["qvel"])
                and np.array_equal(drives, f["ctrl"]),
                "first stop witness differs from frozen 1840 q/dq/ctrl",
            )
            names, counts = f["pair_names"].tolist(), f["contact_counts"]
            require(
                all(
                    all(pair in names for pair in sample)
                    and [sample.count(n) for n in names] == count.tolist()
                    for sample, count in zip(pairs, counts, strict=True)
                ),
                "first stop witness differs in frozen contact multiplicity",
            )
    raw = dest / f"{mode}-{tick}.npz"
    with raw.open("xb") as f:
        np.savez_compressed(
            f,
            q=states,
            qvel=speeds,
            ctrl=drives,
            time_s=times,
            geom_positions_m=positions,
            geom_rotations=rotations,
        )
    contacts = dest / f"{mode}-{tick}-contacts.json"
    write(contacts, pairs)
    forces=dest/f"{mode}-{tick}-forces.json"
    write(forces,samples)
    return {
        "state_file": raw.name, "forces_file":forces.name, "forces_sha256":sha(forces),
        "state_sha256": sha(raw),
        "contact_file": contacts.name,
        "contact_sha256": sha(contacts),
    }


def run():
    authority = tool(
        "round-g1-t01-lift-mechanical-authority-20261126", "original_lift_mechanical_bound.py"
    )
    prefix = tool("round-g1-t01-lift-entry-force-cache-20261126", "replay_entry_cache.py")
    helper = tool(
        "round-g1-t01-lift55-force-init-qualification-20261126", "screen_force_initialization.py"
    )
    pair = tool("round-g1-t01-lift-stop-motion-decomposition-20261126", "read_stop_dynamics.py")
    allocation, commands, truth, reset = helper.source_inputs()
    dest = OUT / "native"
    dest.mkdir()
    cfg = allocation["case"]
    asset = ROOT / cfg["asset_path"]
    b = RegisteredAssemblyBackend(dest, cfg)
    try:
        with patch.multiple(mujoco, Renderer=prefix.prohibited, mjr_render=prefix.prohibited):
            b.initialize(
                SimulatorConfig(
                    model_path=str(asset),
                    seed=cfg["visual_seed"],
                    physics_dt_s=1 / 240,
                    render_rgb=True,
                    render_depth=True,
                    domain_randomization=False,
                )
            )
            with prefix.no_render_context()(b, b.shutdown):
                geom_names = [b._model.geom(i).name for i in range(b._model.ngeom)]
                helper.cpu_entry(b, prefix, commands, truth, reset)
                anchors, recovered = original_path(b, authority, pair, prefix, truth)
                index={}
                model=b._model
                mass=float(model.body_subtreemass[model.geom_bodyid[model.geom("object_geom").id]])
                require(mass>0,"missing registered load")
                for tick in SLOTS:
                    for mode,state in zip(("gravity","noslip"),anchors[tick],strict=True):
                        pair.enter_context(b,state)
                        original_control=b._apply_control
                        def apply():
                            original_control()
                            if b.estop_engaged:
                                jp=np.zeros((3,model.nv))
                                mujoco.mj_jacSite(model,b._data,jp,None,model.site("tcp").id)
                                tau=jp[:,:7].T@(-mass*model.opt.gravity)
                                b._data.ctrl[:7]=np.clip(b._data.ctrl[:7]+tau/model.actuator_gainprm[:7,0],
                                                        model.actuator_ctrlrange[:7,0],model.actuator_ctrlrange[:7,1])
                        require(model.opt.noslip_iterations==0 and model.opt.cone==mujoco.mjtCone.mjCONE_PYRAMIDAL,"original solver changed")
                        try:
                            model.opt.noslip_iterations=5 if mode=="noslip" else 0
                            with patch.object(b,"_apply_control",apply):
                                index[f"{mode}-{tick}"]=branch(b,tick,dest,mode)
                        finally:
                            model.opt.noslip_iterations=0
    except BaseException as error:
        write(dest / "failure.json", {"reason": str(error)})
        raise
    write(
        dest / "seal.json",
        {
            "source_sha256": sha(Path(__file__)),
            "plan_sha256": sha(HERE / "plan.json"),
            "cpu_steps": 1848 + 4 * 240, "mass_kg":mass, "asset":str(asset),
            "camera": 0,
            "original_commands_exact": 44,
            "original_controls_exact": 216,
            "branches": index,
            "geom_names": geom_names,
        },
    )



if __name__ == "__main__":
    verify()
    OUT.mkdir(exist_ok=False)
    run()
