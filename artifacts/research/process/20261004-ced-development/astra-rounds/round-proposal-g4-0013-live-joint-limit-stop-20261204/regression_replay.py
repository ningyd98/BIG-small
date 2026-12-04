"""Replay untouched chronological events through the candidate's real recorder."""
import hashlib
import json
import math
import sys
from dataclasses import replace
from pathlib import Path

from cloud_edge_robot_arm.research.protocol_evidence import _observation
from cloud_edge_robot_arm.research.protocol_generation import (
    RecoveryHardLimitStop, StepSpool, _record_recovery_physics,
)
from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend
from cloud_edge_robot_arm.simulation.mujoco.episode_evaluator import first_joint_limit_breach

source, target = map(Path, sys.argv[1:])
target.mkdir()
original = source / "raw-step-journal.jsonl"
sha = hashlib.sha256(original.read_bytes()).hexdigest()
assert sha == "eb1ee236a54145c387f024d9acdaf55a450de50f09e2d1633e49236a3e4c1cd6"
path = target / "replay.jsonl"
backend = MuJoCoPhysicsBackend()
spool = StepSpool(path)
raw = []
trigger = None

def feed(snapshot, check=lambda _: None, writer=spool):
    _record_recovery_physics(
        snapshot, backend=backend, raw=raw, spool=writer, physics_check=check,
    )

with original.open() as events:
    try:
        for line in events:
            event = json.loads(line)
            if event["kind"] == "PHYSICS":
                feed(_observation(event["payload"]))
            else:
                assert event["kind"] == "ACTUATOR_PRE"
                spool.append(event["kind"], event["payload"])
    except RecoveryHardLimitStop as error:
        trigger = str(error)
        next_event = json.loads(next(events))
    finally:
        spool.close()
assert trigger and event["record_seq"] == 3251
assert next_event["record_seq"] == 3252 and next_event["kind"] == "ACTUATOR_PRE"
assert next_event["payload"]["physics_step"] == 1626
retained = [json.loads(line) for line in path.open()]
assert retained[-1]["payload"] == event["payload"]
assert retained[-1]["record_seq"] == len(retained) == 3251
with original.open() as events:
    assert retained == [json.loads(next(events)) for _ in range(3251)]
assert len(raw) == 1626 and raw[-1].physics_step == 1625

clean = raw[0]
assert first_joint_limit_breach(clean) is None
boundaries = 0
for axis, (lower, upper) in enumerate((*clean.joint_ranges_rad, *clean.finger_ranges_m)):
    for value, fails in (
        (lower - 1e-4, False), (upper + 1e-4, False),
        (math.nextafter(lower - 1e-4, -math.inf), True),
        (math.nextafter(upper + 1e-4, math.inf), True),
        (float("nan"), True),
    ):
        positions = [*clean.joint_positions_rad, *clean.finger_positions_m]
        positions[axis] = value
        new = replace(clean, joint_positions_rad=tuple(positions[:7]),
                      finger_positions_m=tuple(positions[7:]))
        breach = first_joint_limit_breach(new)
        assert (breach is not None) is fails
        if breach is not None:
            assert breach[0] == axis
        boundaries += 1

class BrokenSpool:
    def append(self, *_):
        raise OSError("fixture disk error")

def wall_failure(_):
    raise TimeoutError("fixture wall deadline")

fault_checks = []
for label, initial, destination, wall in (
    ("spool-only", clean, BrokenSpool(), lambda _: None),
    ("spool-and-physical", raw[-1], BrokenSpool(), lambda _: None),
    ("wall-and-physical", raw[-1], StepSpool(target / "wall.jsonl"), wall_failure),
):
    new_backend = MuJoCoPhysicsBackend()
    seen = []
    try:
        _record_recovery_physics(
            initial, backend=new_backend, raw=seen, spool=destination, physics_check=wall,
        )
    except Exception as first:
        if label == "spool-only":
            assert isinstance(first, OSError)
        else:
            assert isinstance(first, RecoveryHardLimitStop) and first.__notes__
        try:
            new_backend.step()
        except Exception as duplicate:
            assert duplicate is first
        else:
            raise AssertionError("no latch")
        assert seen == [initial]
        fault_checks.append(label)
    else:
        raise AssertionError(label)
    finally:
        if isinstance(destination, StepSpool):
            destination.close()

print(json.dumps({
    "sha256": sha, "trigger": trigger, "retained_records": len(retained),
    "next_original_record": next_event["record_seq"], "boundary_checks": boundaries,
    "competing_failure_checks": fault_checks,
}, sort_keys=True))
