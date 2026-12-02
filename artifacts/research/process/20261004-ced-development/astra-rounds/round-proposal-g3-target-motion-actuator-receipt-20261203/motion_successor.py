"""Run the independently registered successor with two exact comparison repairs."""

import ast
import sys
import tempfile
import types
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / "round-proposal-g3-marked-family-target-motion-20261203"
sys.path.insert(0, str(PARENT))
import motion_inputs as data  # noqa: E402
from motion_inputs import bridge, np, passive  # noqa: E402

from cloud_edge_robot_arm.simulation.mujoco.backend import ActuatorStepObservation  # noqa: E402

PRIOR_TRIAL = data.CACHE / "g3-marked-family-target-motion-01"
CURRENT = data.CACHE / "g3-marked-family-target-motion-02"
ACTUATOR_OLD = 'list(control["pre_joint_positions_rad"]) == prior["joint_positions_rad"]'
ACTUATOR_NEW = 'tuple(control["pre_joint_positions_rad"]) == tuple(prior["joint_positions_rad"])'
MARKER_OLD = 'estimate["observed_marker_ids"] == [7]'
MARKER_NEW = 'tuple(estimate["observed_marker_ids"]) == (7,)'


def source_pins():
    for name, digest in bridge.read(HERE / "plan.json")["inputs_sha256"].items():
        assert bridge.sha(data.ROOT / name) == digest, name
    data.check_inputs()


def repaired_module(filename, function, original, replacement):
    path = PARENT / filename
    raw = path.read_text()
    document = ast.parse(raw)
    (target,) = [
        node
        for node in document.body
        if isinstance(node, ast.FunctionDef) and node.name == function
    ]
    assert (
        sum(
            isinstance(node, ast.Compare) and ast.unparse(node) == original.replace('"', "'")
            for node in ast.walk(target)
        )
        == 1
    )
    assert raw.count(original) == 1 and replacement not in raw
    revised = raw.replace(original, replacement, 1)
    assert revised.replace(replacement, original, 1) == raw
    module = types.ModuleType(f"g3_motion_repaired_{path.stem}")
    module.__file__ = str(path)
    sys.modules[module.__name__] = module
    exec(compile(revised, str(HERE / f"repaired:{filename}"), "exec"), module.__dict__)
    return module, bridge.hashlib.sha256(revised.encode("utf-8")).hexdigest()


def modules():
    runner, runner_sha = repaired_module("target_motion.py", "collect", ACTUATOR_OLD, ACTUATOR_NEW)
    scorer, scorer_sha = repaired_module(
        "score_motion.py", "estimate_error", MARKER_OLD, MARKER_NEW
    )
    old_registration = runner.registration
    data.SEED = 24120302

    def register():
        registry, xml = old_registration()
        registry["assignment"] = "g3-r593-target-motion-24120302"
        registry["group"] = "g3-r593-target-motion-development-24120302"
        registry["scenario"]["scenario_id"] = "G3_R593_TARGET_MOTION_YAW_ZERO_24120302"
        registry["excluded_ancestors"].append("g3-r593-target-motion-24120301")
        registry["recovery_plan_sha256"] = bridge.sha(HERE / "plan.json")
        registry["incomplete_predecessor_sha256"] = bridge.sha(
            PRIOR_TRIAL / "session/terminal.json"
        )
        registry["sources"].update(
            {
                "motion_successor.py": bridge.sha(Path(__file__)),
                "repaired_target_motion.py": runner_sha,
                "repaired_score_motion.py": scorer_sha,
            }
        )
        return registry, xml

    runner.registration = register
    return runner, scorer


class FixtureComplete(Exception):
    """Stop the transparent two-step fixture before the motion event."""


class ReceiptFixture:
    def __init__(self, *, wrong_step):
        self.rows = data.lines(data.PRIOR / "session/physics.jsonl")[:3]
        self.total_physics_steps = 0
        self.command_records = []
        self.fault_records = []
        self._target_positions = np.asarray([-0.8, 0, 0, 0, 0, 0, 0])
        self.wrong_step = wrong_step

    def current_physics_observation(self):
        row = self.rows[self.total_physics_steps]
        values = {name: row[name] for name in passive.PhysicsStepObservation.__dataclass_fields__}
        for field in ("joint_positions_rad", "finger_positions_m"):
            values[field] = tuple(values[field])
        return passive.PhysicsStepObservation(**values)

    @contextmanager
    def observe_physics_steps(self, callback):
        self.on_physics = callback
        yield

    @contextmanager
    def observe_actuator_steps(self, callback):
        self.on_actuator = callback
        yield

    def step(self, count):
        assert count == 1
        if self.total_physics_steps == 2:
            raise FixtureComplete
        before = self.current_physics_observation()
        self.total_physics_steps += 1
        self.on_actuator(
            ActuatorStepObservation(
                episode_id=before.episode_id,
                physics_step=self.total_physics_steps + self.wrong_step,
                sim_time_s=before.sim_time_s,
                applied_joint_targets_rad=tuple(self._target_positions),
                pre_joint_positions_rad=before.joint_positions_rad,
                pre_gravity_bias_nm=(0.0,) * 7,
                control_rad=(0.0,) * 7,
                finger_control_targets_m=(0.0, 0.0),
                actuator_gains=(1.0,) * 7,
                actuator_ctrl_ranges=((-2.0, 2.0),) * 7,
            )
        )
        self.on_physics(self.current_physics_observation())
        return types.SimpleNamespace(physics_steps=1)


def writer_controls(runner, scorer):
    settings, _ = runner.registration()
    outcome = {"frames": 0, "cached_step_frames": 0, "bytes": 0}
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp)
        with (
            patch.object(
                runner, "physical_row", lambda _backend, physical, _begin, _stamp: asdict(physical)
            ),
            patch.object(
                runner,
                "save_frame",
                lambda _session, _capture, _backend, step, _reg, _current: {
                    "step": step,
                    "data_bytes": 0,
                },
            ),
            patch.object(runner, "check_clearance", lambda _row, _center: None),
        ):
            good = path / "valid"
            good.mkdir()
            try:
                runner.collect(
                    ReceiptFixture(wrong_step=False), None, good, settings, outcome, 10**21
                )
            except FixtureComplete:
                pass
            else:
                raise AssertionError("software boundary probe did not reach both steps")
            bad = path / "bad"
            bad.mkdir()
            assert scorer.must_refuse(
                lambda: runner.collect(
                    ReceiptFixture(wrong_step=True),
                    None,
                    bad,
                    settings,
                    dict(outcome),
                    10**21,
                )
            )
        positions = [row["pre_joint_positions_rad"] for row in data.lines(good / "actuators.jsonl")]
        assert len(positions) == 2 and all(len(row) == 7 for row in positions)
        assert data.lines(bad / "actuators.jsonl") == []
        assert [row["step"] for row in data.lines(good / "frames.jsonl")] == [0, 1, 2]
    return {
        "fixture_physical_steps": 0,
        "writer_records": len(positions),
        "out_of_order_refused": True,
    }


def controls(runner, scorer):
    source_pins()
    results = scorer.controls()
    values = tuple(float(i) for i in range(7))
    control = {"pre_joint_positions_rad": values}
    prior = {"joint_positions_rad": values}
    old, new = (
        compile(expr, "<exact-comparison>", "eval") for expr in (ACTUATOR_OLD, ACTUATOR_NEW)
    )
    assert not eval(old, {}, {"control": control, "prior": prior})
    assert eval(new, {}, {"control": control, "prior": prior})
    assert eval(new, {}, {"control": {"pre_joint_positions_rad": list(values)}, "prior": prior})
    for other in (values[::-1], values[:6], values + (7.0,), values[:6] + (7.0,)):
        assert not eval(new, {}, {"control": control, "prior": {"joint_positions_rad": other}})
    state = PRIOR_TRIAL / "session"
    (physical,) = data.lines(state / "physics.jsonl")
    (frame,) = data.lines(state / "frames.jsonl")
    original_registration = bridge.read(PRIOR_TRIAL / "registration.json")
    observation = data.read_blind(state / "blind/0000")
    assert score_step_zero(scorer, observation, frame, original_registration, physical)
    result = scorer.blind_decode(state / "blind", original_registration["marker"])[0]
    position, rotation = scorer.rigid_reference(
        physical, bridge.read(state / "marker-reference.json")
    )
    ids = data.read_instances(state / "instances/0000.z")
    assert result["observed_marker_ids"] == (7,) and result["observed_marker_ids"] != [7]
    assert (
        scorer.estimate_error(result, position, rotation, frame["instance_labels"], ids)["status"]
        == "OBSERVED"
    )
    for identifiers in ((), (8,), (7, 7)):
        assert scorer.must_refuse(
            lambda identifiers=identifiers: scorer.estimate_error(
                result | {"observed_marker_ids": identifiers},
                position,
                rotation,
                frame["instance_labels"],
                ids,
            )
        )
    assert scorer.must_refuse(
        lambda: scorer.estimate_error(
            result | {"geometric_error_bound_m": 0.0},
            position,
            rotation,
            frame["instance_labels"],
            ids,
        )
    )
    return results | {
        "old_comparison_failed_equal_values": True,
        "seven_joint_comparisons_verified": True,
        "fault_free_step_zero_marker": True,
        "invalid_marker_identity_refused": True,
        "software_writer": writer_controls(runner, scorer),
    }


def score_step_zero(scorer, observation, frame, registration, physical):
    assert scorer.state_sha(physical) == physical["state_sha256"]
    scorer.verify_frame(frame, physical, observation, registration, physical["episode_id"])
    return True


if __name__ == "__main__":
    source_pins()
    run_module, score_module = modules()
    stage = sys.argv[1]
    if stage == "receipt-controls":
        bridge.write(Path(sys.argv[2]), controls(run_module, score_module))
    elif stage in ("register", "run"):
        run_module.main()
    else:
        score_module.main()
