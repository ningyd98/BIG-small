"""Screen a frozen causal brake against the archived response model.

Records model-predicted state only. This analysis cannot grant action authority.
"""

from __future__ import annotations

import argparse
import ast
import gzip
import hashlib
import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np

CADENCE = 5
FEEDBACK = 8
RATE_HZ = 240
INTERVAL = CADENCE / RATE_HZ
TIME_LIMIT = 1920
TRIGGER_M = 0.016
WINDOW_M = 0.015
MAX_SPEED = 0.5
MAX_ACCELERATION = 0.5 / 0.3
MAX_ANGLE = 18.0
TOLERANCE = np.repeat([0.10, 0.10, 0.003, 0.030, 0.025, 0.035], [7, 7, 2, 2, 3, 3])


@dataclass
class StepClock:
    brake_tick: int | None = None

    def observe(self, tick: int, distance_m: float) -> bool:
        if tick % FEEDBACK or self.brake_tick is not None or distance_m > TRIGGER_M:
            return False
        self.brake_tick = ((tick + CADENCE - 1) // CADENCE) * CADENCE
        return True

    def braking_at(self, tick: int) -> bool:
        return self.brake_tick is not None and tick >= self.brake_tick and tick % CADENCE == 0


def brake_target(previous: np.ndarray, current: np.ndarray) -> np.ndarray:
    velocity = (current - previous) / INTERVAL
    peak = float(np.max(np.abs(velocity)))
    if peak == 0.0:
        return current.copy()
    factor = max(0.0, 1.0 - MAX_ACCELERATION * INTERVAL / peak)
    return current + INTERVAL * velocity * factor


def qualification_window_reason(anchor: int | None, last_tick: int) -> str | None:
    if anchor is None:
        return "NO_WINDOW"
    if anchor + FEEDBACK > min(TIME_LIMIT, last_tick):
        return "TIME_LIMIT"
    return None


def angle_between_rows(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    denominator = np.linalg.norm(a, axis=-1) * np.linalg.norm(b, axis=-1)
    cosines = np.divide(
        (a * b).sum(axis=-1),
        denominator,
        out=np.zeros_like(denominator),
        where=denominator > 0,
    )
    return np.degrees(np.arccos(np.clip(cosines, -1, 1)))


def window_gates(velocity: np.ndarray) -> dict[str, bool]:
    speed = np.linalg.norm(velocity, axis=1)
    return {
        "band": bool(((speed > 0.0025) & (speed <= 0.020)).all()),
        "down": bool((velocity[:, 2] < 0).all()),
        "direction": bool((angle_between_rows(velocity, velocity[0]) <= MAX_ANGLE).all()),
        "strict_deceleration": bool((np.diff(speed) < 0).all()),
    }


def window_speed_ok(velocity: np.ndarray) -> bool:
    return all(window_gates(velocity).values())


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def checked_inputs(plan: dict, git_root: Path, candidate: Path) -> dict[str, bytes]:
    blobs = {}
    for name, details in plan["git_inputs"].items():
        revision = f"{details['commit']}:{name}"
        object_id = subprocess.check_output(["git", "rev-parse", revision], cwd=git_root)
        data = subprocess.check_output(["git", "show", revision], cwd=git_root)
        if object_id.decode().strip() != details["git_blob"] or sha256(data) != details["sha256"]:
            raise ValueError(f"fixed Git object mismatch for {name}")
        blobs[name] = data
    for name, expected in plan["local_readonly_inputs_sha256"].items():
        if sha256((candidate / name).read_bytes()) != expected:
            raise ValueError(f"fixed private input mismatch for {name}")
    return blobs


def blob_path(blobs: dict[str, bytes], suffix: str) -> str:
    matches = [name for name in blobs if name.endswith(suffix)]
    if len(matches) != 1:
        raise ValueError(f"ambiguous frozen source {suffix}")
    return matches[0]


def load_frozen_plant(blobs: dict[str, bytes], candidate: Path) -> dict:
    source = blob_path(blobs, "round-g1-eight-step-static-dynamics-20261130/dynamics.py")
    plan_path = str(Path(source).with_name("plan.json"))
    if (candidate / plan_path).read_bytes() != blobs[plan_path]:
        raise ValueError("private plant plan differs from the pinned Git object")
    tree = ast.parse(blobs[source], filename=source)
    boundary = next(
        i
        for i, node in enumerate(tree.body)
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "controls"
    )
    tree.body = tree.body[:boundary]
    namespace = {"__file__": str(candidate / source)}
    # Load the archived plant and its own recursively hash-checked data, without
    # running the historical analysis or writing to the candidate checkout.
    exec(compile(tree, source, "exec"), namespace)
    return namespace


def read_jobs(blobs: dict[str, bytes], candidate: Path) -> tuple[dict, dict, dict]:
    path = blob_path(blobs, "round-g1-v2-held-command-response-20261130/plan.json")
    parents = json.loads(blobs[path])["inputs"]
    parent_files = [Path(p) for p in parents]
    for file in parent_files:
        if not file.is_relative_to(candidate) or sha256(file.read_bytes()) != parents[str(file)]:
            raise ValueError(f"archived held-response input differs: {file.name}")
    archive = json.loads(
        gzip.decompress(next(p for p in parent_files if p.suffix == ".gz").read_bytes())
    )
    historical = {
        (row["case"], row["mode"]): row
        for row in archive
        if row["mode"] in {"zero", "update", "two"}
    }
    record = blob_path(
        blobs, "round-g1-decelerating-reference-time-law-20261130/record-complete.json"
    )
    newer = {(row["case"], row["mode"]): row["result"] for row in json.loads(blobs[record])}
    traces = {p.parent.name: p.parent for p in parent_files if p.name == "normal.npz"}
    if historical.keys() != newer.keys() or len(newer) != 5 or set(traces) != {"fit-a", "fit-b"}:
        raise ValueError("frozen two-placement, five-lane denominator differs")
    return historical, newer, traces


def read_handoff(plant: dict, source: Path) -> tuple:
    read = plant["m"]["read"]
    summary = read(source / "summary.json")
    (phase,) = (a for a in read(source / "actions.json") if a["stage"] == "APPROACH")
    start = phase["start_step"]
    (handoff,) = (
        a["actual_active_commands"]
        for a in read(source / "handoffs.json")
        if a["start_step"] == start and a["incoming"] == "APPROACH"
    )
    with np.load(source / "normal.npz") as data:
        q0, v0, object_center = (
            data["q"][start, :9],
            data["qvel"][start, :9],
            data["centers"][start, 10],
        )
    hold = handoff["last_accepted_native_arm_command"]
    if (
        summary["role"] != "train"
        or hold["physics_step"] != start
        or hold["type"] != "hold_current_joints"
    ):
        raise ValueError("original trained approach handoff identity differs")
    if not np.array_equal(q0, handoff["q"][:9]) or not np.array_equal(v0, handoff["qvel"][:9]):
        raise ValueError("physics handoff differs from the prior accepted observation")
    return (
        q0,
        v0,
        object_center,
        np.array(summary["aim_m"]),
        np.array(hold["applied_target_positions_rad"]),
    )


def simulate(
    plant: dict, mode: str, job: dict, handoff: tuple, *, braking: bool, historical: bool = False
):
    q0, v0, center, goal, hold = handoff
    goal = goal.copy()
    m = plant["m"]
    commands = {tick: np.array(q) for tick, q in job["commands"]}
    if sorted(commands) != list(range(0, job["tick"] + 1, CADENCE)) or not np.array_equal(
        commands[0], hold
    ):
        raise ValueError("archived dispatch stream differs from the registered grid or handoff")
    q, v, applied = q0[:7].copy(), v0[:7].copy(), hold.copy()
    qs, vs, issued = [q.copy()], [v.copy()], [hold.copy()]
    clock = StepClock()
    anchor = None
    trigger_feedback = None
    anchor_distance = None
    minimum_distance = float("inf")
    last_tick = job["tick"] if historical else min(job["tick"], TIME_LIMIT)
    for tick in range(last_tick + 1):
        if tick == 8 and mode != "zero":
            goal[0] += 0.001
        if tick == 40 and mode == "two":
            goal[1] -= 0.001
        if tick % FEEDBACK == 0:
            bias, mass = plant["static"](np.r_[q, q0[7:]], np.r_[v, v0[7:]], True)
            distance = float(np.linalg.norm(m["fk"](q) - goal))
            minimum_distance = min(minimum_distance, distance)
            if braking and clock.observe(tick, distance):
                trigger_feedback = tick
            if distance <= WINDOW_M and anchor is None:
                anchor, anchor_distance = tick, distance
        if tick == last_tick or (anchor is not None and tick == anchor + FEEDBACK):
            break
        if tick % CADENCE == 0:
            if clock.braking_at(tick) and len(issued) >= 2:
                applied = brake_target(issued[-2], issued[-1])
            else:
                applied = commands[tick]
            if tick:
                issued.append(applied.copy())
        predicted_q, predicted_v = plant["predict"](q, v, [applied], bias, mass)
        q, v = predicted_q[-1], predicted_v[-1]
        qs.append(q.copy())
        vs.append(v.copy())
    trajectory = np.stack(issued)
    speed = np.diff(trajectory, axis=0) / INTERVAL
    acceleration = np.diff(np.vstack([np.zeros(7), speed]), axis=0) / INTERVAL
    bounds = plant["model"].jnt_range[:7]
    brake_speeds = np.max(np.abs(speed), axis=1)
    brake_speeds = (
        []
        if clock.brake_tick is None
        else brake_speeds[max(0, clock.brake_tick // CADENCE - 2) :].tolist()
    )
    command_gates = {
        "within_joint_margin": bool(
            ((trajectory >= bounds[:, 0] + 0.001) & (trajectory <= bounds[:, 1] - 0.001)).all()
        ),
        "within_speed": bool(np.max(np.abs(speed), initial=0.0) <= MAX_SPEED + 1e-12),
        "within_acceleration": bool(
            np.max(np.abs(acceleration), initial=0.0) <= MAX_ACCELERATION + 1e-12
        ),
        "nonincreasing_command_peak_speed_after_trigger": all(
            a >= b - 1e-12 for a, b in zip(brake_speeds, brake_speeds[1:], strict=False)
        ),
    }
    report = {
        "first_feedback_within_16_mm": trigger_feedback,
        "first_brake_command_tick": clock.brake_tick,
        "first_feedback_within_15_mm": anchor,
        "anchor_distance_m": anchor_distance,
        "minimum_feedback_distance_m": minimum_distance,
        "last_model_tick": tick,
        "command_gates": command_gates,
        "max_command_speed_rad_s": float(np.max(np.abs(speed), initial=0.0)),
        "max_command_acceleration_rad_s2": float(np.max(np.abs(acceleration), initial=0.0)),
        "command_peak_speed_near_brake_rad_s": brake_speeds,
        "finger_contact_and_object_state": "UNVERIFIED_MODEL_PROXY",
    }
    reason = qualification_window_reason(anchor, tick)
    if historical and anchor is not None and tick >= anchor + FEEDBACK:
        reason = None
    if reason is not None:
        return report | {"status": reason, "qualified_model_window": False}, None
    window = slice(anchor, anchor + FEEDBACK + 1)
    count = FEEDBACK + 1
    rows, _ = m["states"](
        np.array(qs)[window],
        np.array(vs)[window],
        np.tile(q0[7:], (count, 1)),
        np.tile(v0[7:], (count, 1)),
        np.tile(center, (count, 1)),
    )
    velocity = rows[:, -3:]
    window_tests = window_gates(velocity)
    speeds_mm = np.linalg.norm(velocity, axis=1) * 1000
    passed = all(window_tests.values()) and all(command_gates.values())
    report.update(
        status="PREDICTED_PASS" if passed else "PREDICTED_REFUSAL",
        window_gates=window_tests,
        prediction_rows=rows.tolist(),
        world_velocity_mm_s=(velocity * 1000).tolist(),
        speeds_mm_s=speeds_mm.tolist(),
        minimum_speed_drop_mm_s=float(-np.diff(speeds_mm).max()),
        qualified_model_window=passed,
    )
    return report, rows


def verify_historical(plant: dict, blobs: dict, jobs: dict, handoffs: dict) -> None:
    name = blob_path(blobs, "round-g1-v2-held-command-response-20261130/primary.json")
    expected = json.loads(blobs[name])
    for (case, mode), job in jobs.items():
        result, rows = simulate(plant, mode, job, handoffs[case], braking=False, historical=True)
        original = expected["lanes"][f"{case}/{mode}"]
        if result["first_feedback_within_15_mm"] != original["relative"][0]:
            raise ValueError(f"archived held-response first tick differs for {case}/{mode}")
        np.testing.assert_allclose(result["speeds_mm_s"], original["speed_mm_s"], rtol=0, atol=1e-8)
        if (case, mode) == ("fit-a", "update"):
            last_tick = result["last_model_tick"]
            altered = job | {
                "commands": [
                    (tick, target if tick <= last_tick else (np.array(target) + 0.0001).tolist())
                    for tick, target in job["commands"]
                ]
            }
            assert altered["commands"][-1][1] != job["commands"][-1][1]
            changed, changed_rows = simulate(
                plant,
                mode,
                altered,
                handoffs[case],
                braking=False,
                historical=True,
            )
            assert changed == result
            np.testing.assert_array_equal(changed_rows, rows)


def pair_results(lanes: dict, row_bank: dict) -> dict:
    results = {}
    for mode in ("zero", "update"):
        a, b = (row_bank[f"{case}/{mode}"] for case in ("fit-a", "fit-b"))
        individual = all(
            lanes[f"{case}/{mode}"]["qualified_model_window"] for case in ("fit-a", "fit-b")
        )
        if a is None or b is None:
            results[mode] = {"pair_pass": False, "missing_first_window": True}
            continue
        ratios = np.abs(a - b) / TOLERANCE
        angles = angle_between_rows(a[:, -3:], b[:, -3:])
        results[mode] = {
            "pair_pass": bool(individual and (ratios <= 1.0).all() and (angles <= MAX_ANGLE).all()),
            "max_normalized_per_row": ratios.max(axis=1).tolist(),
            "angle_deg": angles.tolist(),
        }
    return results


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    for field in ("git-root", "candidate-inputs", "plan", "output"):
        cli.add_argument(f"--{field}", type=Path, required=True)
    args = cli.parse_args()
    plan = json.loads(args.plan.read_bytes())
    blobs = checked_inputs(plan, args.git_root, args.candidate_inputs)
    plant = load_frozen_plant(blobs, args.candidate_inputs)
    historical, current, traces = read_jobs(blobs, args.candidate_inputs)
    handoffs = {case: read_handoff(plant, path) for case, path in traces.items()}
    verify_historical(plant, blobs, historical, handoffs)
    results = {}
    for braking, label in [(False, "recorded_timed_control"), (True, "discrete_braking_candidate")]:
        lanes, row_bank = {}, {}
        for (case, mode), job in current.items():
            key = f"{case}/{mode}"
            lanes[key], row_bank[key] = simulate(plant, mode, job, handoffs[case], braking=braking)
        results[label] = {"lanes": lanes, "pairs": pair_results(lanes, row_bank)}
    qualified = all(p["pair_pass"] for p in results["discrete_braking_candidate"]["pairs"].values())
    with args.output.open("x") as stream:
        json.dump(
            {
                "source_plan_sha256": sha256(args.plan.read_bytes()),
                "historical_model_lanes_reproduced": len(historical),
                "later_commands_leave_the_first_window_unchanged": True,
                "results": results,
                "candidate_recommended_for_native_verification": qualified,
                "physical_or_training_qualification": "NOT_RUN",
                "formal_accepted": False,
            },
            stream,
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
        stream.write("\n")


if __name__ == "__main__":
    main()
