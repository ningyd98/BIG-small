"""Exercise the assembled entry's native control loop with recording-only feedback."""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import sys
import time
from contextlib import nullcontext
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from build_worker import ENTRY, ROOT, checked_inputs, digest, module_from

APPROACH_DIR = "round-g1-training-approach-dispatch-20261130"
VISUAL_DIR = "round-g1-training-visual-reference-update-20261130"


def archive_job_inputs(plan, candidate):
    selected = checked_inputs(plan, candidate)
    ((_record_name, record),) = (
        (key, value) for key, value in selected.items() if key.endswith("/record-complete.json")
    )
    ((_predicted_name, predicted),) = (
        (key, value)
        for key, value in selected.items()
        if "round-proposal-g1-discrete-motion-cwd-20261201/primary.json" in key
    )
    (analysis_file,) = (ROOT / key for key in selected if key.endswith("/analyze.py"))
    return (
        {(row["case"], row["mode"]): row["result"] for row in json.loads(record)},
        json.loads(predicted)["results"]["discrete_braking_candidate"]["lanes"],
        module_from(analysis_file, "independent_held_grid_comparator"),
    )


def load_recorder(tree, candidate, entry_v2, mujoco, backend_module, fixture_base):
    from scripts.graduation.g1_dual_asset import ASSET_PATH

    from cloud_edge_robot_arm.contracts import Pose

    trace_folder = ENTRY.parent.parent / APPROACH_DIR
    source = candidate / trace_folder / "verify.py"
    pinned = json.loads((tree / ENTRY.parent / "plan.json").read_bytes())["inputs"]
    # The dispatched V2 registration includes the exact original recording fixture bytes.
    if digest(source.read_bytes()) != pinned[(trace_folder / "verify.py").as_posix()]:
        raise ValueError("archived recording fixture digest changed")
    tree_source = ast.parse(source.read_bytes())
    (recorder,) = (node for node in tree_source.body if getattr(node, "name", None) == "Recorder")
    symbols = {
        "mujoco": mujoco,
        "np": np,
        "json": json,
        "Pose": Pose,
        "ASSET": str(tree / ASSET_PATH),
        "TRAIN": fixture_base,
        "REGISTRATIONS": entry_v2.REGISTRATIONS,
        "SimpleNamespace": SimpleNamespace,
        "JointCommandState": backend_module.JointCommandState,
        "MuJoCoPhysicsBackend": backend_module.MuJoCoPhysicsBackend,
        "nullcontext": nullcontext,
    }
    exec(compile(ast.Module([recorder], type_ignores=[]), str(source), "exec"), symbols)
    return symbols["Recorder"]


def position_for(seed_position, mode, tick, trigger):
    goal = seed_position.copy()
    if tick >= 8 and mode in {"update", "two", "slow"}:
        goal[0] += 0.001
    if tick >= 40 and mode == "two":
        goal[1] -= 0.001
    if tick >= 8 and mode == "jump":
        goal[0] += 0.012
    if tick >= trigger + 8 and mode == "late":
        goal[0] += 0.001
    return goal


def oracle_commands(job, trigger, terminal, analysis):
    nominal = {tick: np.array(command) for tick, command in job["commands"]}
    previous = None
    current = nominal[0].copy()
    expected = {}
    for tick in range(5, terminal, 5):
        target = nominal[tick]
        if tick >= trigger:
            target = analysis.brake_target(previous, current)
        expected[tick] = target
        previous, current = current, target
    return expected


def run_trial(recorder, entry_v2, backend_module, causal, case, mode, baseline):
    initial = np.array(entry_v2.REGISTRATIONS[case][1])
    trigger = baseline["first_feedback_within_16_mm"]
    first_window = baseline["first_feedback_within_15_mm"]
    stop_tick = 2399 if mode == "retain" else baseline["last_model_tick"]

    class WorkerRecorder(recorder):
        def __init__(self):
            super().__init__(case, "ok")
            self._command_records = self.command_records
            self._actuator_delay_steps = 0
            self._pending_joint_targets = []

        @property
        def next_command_sequence(self):
            return self.command_records[-1]["command_seq"] + 1

        def get_joint_command_state(self):
            return backend_module.JointCommandState(
                tuple(self.command), (0.0,) * 7, self.get_sim_time(), retained_target=True
            )

        def guard(self):
            if self.tick >= stop_tick:
                raise ValueError("end of registered model fixture")
            if mode == "guard" and self.tick == 7:
                raise ValueError("recording owner refused")

        def current_physics_observation(self):
            observation = super().current_physics_observation()
            goal = position_for(initial, mode, self.tick, trigger)
            distance = 0.021 if self.tick < trigger else 0.0155
            if self.tick >= first_window:
                distance = baseline["anchor_distance_m"]
            if mode == "retain":
                distance = 0.021
            return replace(observation, tcp_position_m=tuple(goal + [0.0, 0.0, distance]))

        def log_command(self, kind):
            super().log_command(kind)
            row = self.command_records[-1]
            row.update(
                reason="", after_emergency_stop=False, target_positions_rad=self.command.tolist()
            )
            if mode == "altered" and kind == "joint_target" and self.tick == 10:
                row["applied_target_positions_rad"] = (self.command + 0.00001).tolist()

    worker = WorkerRecorder()
    trace = entry_v2.TrainingTrace()
    exposure = {}

    def sample(previous):
        tick = worker.tick
        pos = position_for(initial, mode, tick, trigger)
        if mode == "missing" and tick == 8:
            raise ValueError("recording exposure unavailable")
        label = f"recording-{case}-{mode}-{tick}"
        exposure.update(
            episode_id=worker._episode_id,
            physics_step=worker.total_physics_steps,
            sim_time_s=worker.get_sim_time(),
            frame_id=label,
            checksum_sha256=hashlib.sha256(label.encode()).hexdigest(),
        )
        if mode == "stale" and tick == 8:
            exposure["physics_step"] -= 1
        return replace(
            previous,
            position=previous.position.model_copy(update=dict(zip("xyz", pos, strict=True))),
        )

    def delayed(*args):
        time.sleep(0.11)
        return original(*args)

    original = causal.endpoint_ik
    session = entry_v2.VisualServoSession(sample)
    with patch.object(causal, "endpoint_ik", delayed if mode == "slow" else original):
        result = entry_v2.run_registered_approach(
            worker,
            role="train",
            case=case,
            episode_id=worker._episode_id,
            session=session,
            trace=trace,
            read_exposure=lambda: exposure.copy(),
        )
    if (
        result.success != (mode == "retain")
        or trace.identity["source"] != "test_or_unverified_backend"
        or trace.evidence_errors
    ):
        raise ValueError(
            f"unexpected recording success, identity or telemetry error on {case}/{mode}"
        )
    return {
        "case": case,
        "mode": mode,
        "recorded_tick": worker.tick,
        "terminal_reason": session.terminal_reason,
        "servo_result": result.error_code,
        "controller_readback": trace.terminal["causal_brake"],
        "accepted_backend_records": [
            row for row in trace.commands if row["type"] == "joint_target"
        ],
    }


def compare_trial(trial, job, baseline, analysis):
    clock = trial["controller_readback"]
    feedback = clock["feedback"]
    triggered = [row["tick"] for row in feedback if row["triggered"]]
    cutoff = baseline["last_model_tick"]
    expected = oracle_commands(job, baseline["first_brake_command_tick"], cutoff, analysis)
    first_window = next(row["tick"] for row in feedback if row["distance_m"] <= 0.015)
    if (
        triggered != [baseline["first_feedback_within_16_mm"]]
        or first_window != baseline["first_feedback_within_15_mm"]
    ):
        raise ValueError(f"wrong first window on {trial['case']}/{trial['mode']}")
    rows = clock["dispatch"]
    if trial["recorded_tick"] != cutoff or list(expected) != [row["tick"] for row in rows]:
        raise ValueError(f"wrong original joint dispatch grid on {trial['case']}/{trial['mode']}")
    residuals = {}
    for field in ("proposal", "request", "applied"):
        residuals[field] = max(
            float(np.max(np.abs(row[field] - expected[row["tick"]]))) for row in rows
        )
        if residuals[field] > 1e-10:
            raise ValueError(
                f"held-grid {field} residual {residuals[field]} on {trial['case']}/{trial['mode']}"
            )
    return {
        "first_applied_tick": rows[0]["tick"],
        "confirmed_trigger": triggered[0],
        "first_15mm_feedback_tick": first_window,
        "dispatched": len(rows),
        "projection_max_error_rad": residuals,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    candidate = args.candidate.resolve()
    tree = Path(json.loads(args.build.read_bytes())["source_root"]).resolve()
    sys.path[:0] = [
        str(tree),
        str(tree / "src"),
        str(tree / "training/site"),
        str(tree / ENTRY.parent),
        str(tree / ENTRY.parent.parent / APPROACH_DIR),
    ]
    os.environ["MUJOCO_GL"] = "disable"
    import causal_reference
    import entry_v2
    import mujoco

    from cloud_edge_robot_arm.simulation.mujoco import backend, visual_servo

    fixture_base = candidate / "experiments/results/g1-skill-handoff-20261125/physical-capture-01"
    jobs, baselines, analysis = archive_job_inputs(json.loads(args.plan.read_bytes()), candidate)
    recorder = load_recorder(tree, candidate, entry_v2, mujoco, backend, fixture_base)
    traces = []
    with (
        patch.object(mujoco, "mj_step", side_effect=AssertionError("native integration forbidden")),
        patch.object(mujoco, "mj_resetData", side_effect=AssertionError("native reset forbidden")),
        patch.object(mujoco, "Renderer", side_effect=AssertionError("native exposure forbidden")),
    ):
        for (case, mode), job in jobs.items():
            label = f"{case}/{mode}"
            trial = run_trial(
                recorder, entry_v2, backend, causal_reference, case, mode, baselines[label]
            )
            trial["comparison"] = compare_trial(trial, job, baselines[label], analysis)
            traces.append(trial)
            print(label, trial["comparison"], flush=True)
        refusal_reasons = {
            "stale": (8, "stale or unbound training feedback"),
            "missing": (8, "recording exposure unavailable"),
            "guard": (7, "recording owner refused"),
            "jump": (8, "visual servo target jump"),
            "altered": (10, "training backend reported a different applied joint target"),
            "slow": (8, "visual servo sample/IK deadline exceeded"),
            "late": (1696, "current command differs from correction anchor"),
        }
        for mode, (expected_stop, expected_reason) in refusal_reasons.items():
            trial = run_trial(
                recorder,
                entry_v2,
                backend,
                causal_reference,
                "fit-a",
                mode,
                baselines["fit-a/zero"],
            )
            dispatch = trial["controller_readback"]["dispatch"]
            if (
                trial["recorded_tick"] != expected_stop
                or expected_reason not in trial["terminal_reason"]
                or any(row["tick"] >= expected_stop for row in dispatch)
            ):
                raise ValueError(f"unexpected recording refusal evidence on {mode}: {trial}")
            traces.append(trial)
            print(mode, trial["terminal_reason"], "stop", trial["recorded_tick"], flush=True)
        retained = run_trial(
            recorder,
            entry_v2,
            backend,
            causal_reference,
            "fit-a",
            "retain",
            baselines["fit-a/zero"],
        )
        dispatch = retained["controller_readback"]["dispatch"]
        if (
            retained["terminal_reason"] != "SUCCEEDED"
            or not dispatch[-1]["terminal"]
            or dispatch[-1]["applied"] != dispatch[-2]["applied"]
            or any(row["terminal"] for row in dispatch[:-1])
        ):
            raise ValueError("original terminal joint hold was not accepted exactly once")
        traces.append(retained)
        print("terminal retained command", retained["recorded_tick"], flush=True)
    forwarded = []
    standard = visual_servo.MuJoCoVisualServoController(
        SimpleNamespace(apply_joint_targets=forwarded.append)
    )
    ordinary, terminal = object(), object()
    standard._dispatch_joint_target(ordinary)
    standard._dispatch_joint_target(terminal, terminal=True)
    if forwarded != [ordinary, terminal]:
        raise ValueError("ordinary controller default dispatch changed")
    with args.output.open("x") as stream:
        json.dump(
            {
                "recording_only": True,
                "native_physics_steps": 0,
                "ordinary_dispatch_checked": True,
                "trials": traces,
            },
            stream,
            indent=2,
        )
        stream.write("\n")


if __name__ == "__main__":
    main()
