"""Independently read the written CPU traces and recompute the registered first-window gates."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

EXPECTED = {
    "fit-a/zero/control": 856,
    "fit-a/zero/brake": 856,
    "fit-b/zero/control": 864,
    "fit-b/zero/brake": 864,
}
TOLERANCES = np.repeat([0.10, 0.10, 0.003, 0.030, 0.025, 0.035], [7, 7, 2, 2, 3, 3])


def angles(left, right):
    cosines = np.sum(left * right, axis=1) / (
        np.linalg.norm(left, axis=1) * np.linalg.norm(right, axis=1)
    )
    return np.degrees(np.arccos(np.clip(cosines, -1, 1)))


def speed_checks(velocity):
    speed = np.linalg.norm(velocity, axis=1)
    return {
        "band": bool(np.all((speed > 0.0025) & (speed <= 0.020))),
        "down": bool(np.all(velocity[:, 2] < 0)),
        "direction": bool(np.all(angles(velocity, velocity[:1]) <= 18)),
        "strict_deceleration": bool(np.all(np.diff(speed) < 0)),
    }


def read_lane(raw, recorded, start):
    rows = raw["steps"]
    tick = len(rows) - 1
    trajectory = np.array([row["qualification_row"] for row in rows])
    assert trajectory.shape == (tick + 1, 24)
    assert raw["prefix"]["first_divergence"] is None
    assert raw["handoff"]["type"] == "hold_current_joints"
    assert raw["handoff"]["physics_step"] == start and raw["handoff"]["accepted"] is True
    assert all(row["tick"] == i and row["physics_step"] == start + i for i, row in enumerate(rows))
    assert np.allclose(
        [row["time_s"] for row in rows], (start + np.arange(tick + 1)) / 240, atol=1e-9, rtol=0
    )
    q = np.array([row["q"] for row in rows])
    dq = np.array([row["dq"] for row in rows])
    tcp = np.array([row["tcp"] for row in rows])
    cube = np.array([row["cube"] for row in rows])
    world = np.array([row["velocity_world_m_s"] for row in rows])
    fk = np.array([row["velocity_fk_m_s"] for row in rows])
    assert np.array_equal(
        trajectory, np.column_stack([q[:, :7], dq[:, :7], q[:, 7:9], dq[:, 7:9], tcp - cube, world])
    )
    distance = np.linalg.norm(tcp - raw["goal"], axis=1)
    assert np.allclose(distance, [row["distance_m"] for row in rows], atol=1e-14, rtol=0)
    assert all(
        row["open"] and min(row["q"][7:9]) >= 0.035 and not row["forbidden_contacts"]
        for row in rows[:-1]
    )
    assert min(float(x) for x in q[:, 7:9].flatten()) == recorded["minimum_finger_m"]
    assert abs(float(distance.min()) - recorded["minimum_distance_m"]) < 1e-14
    accepted = [row for row in raw["dispatches"] if row["accepted"]]
    if accepted:
        assert (
            accepted[0]["tick"] == 0
            and accepted[0]["requested"] == raw["handoff"]["applied_target_positions_rad"]
        )
    assert len(accepted) == recorded["accepted_commands"]
    for attempt in accepted:
        i = attempt["tick"]
        assert i % 5 == 0 and i <= tick
        assert attempt["requested"] == attempt["applied"]
        assert (
            attempt["record"]["accepted"] is True and attempt["record"]["physics_step"] == start + i
        )
        if i < tick:
            assert rows[i + 1]["target"] == attempt["applied"]
    for key, limit in [("feedback_16mm", 0.016), ("feedback_15mm", 0.015)]:
        candidates = [i for i in range(0, tick + 1, 8) if distance[i] <= limit]
        if raw["status"] == "PHYSICAL_GUARD_REFUSAL" and tick in candidates:
            candidates.remove(tick)
        assert recorded[key] == (candidates[0] if candidates else None)
    assert tick == recorded["observed_simulation_steps"]
    first = recorded["feedback_15mm"]
    if raw["status"] != "MEASURED_WINDOW":
        assert not recorded["whole_window"] and not recorded["window_pass"]
        assert raw["status"] in {
            "PHYSICAL_GUARD_REFUSAL",
            "COMMAND_GUARD_REFUSAL",
            "APPLIED_COMMAND_REFUSAL",
            "TIME_LIMIT",
            "NO_WINDOW",
        }
        if raw["status"] in {"TIME_LIMIT", "NO_WINDOW"}:
            assert tick == 1920
        return None
    assert first is not None and tick == first + 8 and tick <= 1920
    assert recorded["whole_window"] and np.array_equal(
        trajectory[first:], recorded["window_rows_world"]
    )
    for key, velocity in [("world", world), ("fk", fk)]:
        assert speed_checks(velocity[first:]) == recorded["gates"][key]
    assert recorded["window_pass"] == all(speed_checks(world[first:]).values())
    return {
        "world": trajectory[first:],
        "fk": np.column_stack([trajectory[first:, :-3], fk[first:]]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    src = args.result.read_bytes()
    result = json.loads(src)
    assert result["cpu_branch_requests"] == result["cpu_branch_starts"] == 4
    assert result["branches"].keys() == EXPECTED.keys()
    assert not result["live_optics_measured"]
    assert all(
        result[key] == 0
        for key in ["worker_training_runs", "formal_trials", "hardware_trials", "paid_calls"]
    )
    windows = {}
    for lane, start in EXPECTED.items():
        path = args.raw / (lane.replace("/", "-") + ".json")
        data = path.read_bytes()
        recorded = result["branches"][lane]
        assert hashlib.sha256(data).hexdigest() == recorded["raw_sha256"]
        windows[lane] = read_lane(json.loads(data), recorded, start)
    for mode in ("control", "brake"):
        a, b = (windows[f"{case}/zero/{mode}"] for case in ("fit-a", "fit-b"))
        for speed in ("world", "fk"):
            pair = result["pairs"][mode][speed]
            if a is None or b is None:
                assert pair == {"available_pairs": 0, "pair_pass": False}
                continue
            left, right = a[speed], b[speed]
            normalized = np.abs(left - right) / TOLERANCES
            direction = angles(left[:, -3:], right[:, -3:])
            qualified = (
                np.all(normalized <= 1)
                and np.all(direction <= 18)
                and all(speed_checks(left[:, -3:]).values())
                and all(speed_checks(right[:, -3:]).values())
            )
            assert pair["available_pairs"] == 1 and pair["pair_pass"] == bool(qualified)
            assert np.allclose(normalized.max(axis=1), pair["maximum_normalized_delta"], atol=1e-14)
            assert np.allclose(direction, pair["angles_deg"], atol=1e-9)
    with args.output.open("x") as stream:
        json.dump(
            {
                "result_sha256": hashlib.sha256(src).hexdigest(),
                "trace_count": len(windows),
                "whole_window_count": sum(window is not None for window in windows.values()),
                "native_dynamics_steps": sum(
                    row["observed_simulation_steps"] for row in result["branches"].values()
                ),
                "pairs_recomputed": result["pairs"],
            },
            stream,
            indent=2,
            sort_keys=True,
        )
        stream.write("\n")


if __name__ == "__main__":
    main()
