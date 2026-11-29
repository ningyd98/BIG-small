"""Replay the registered physical evaluator locally without advancing the backend."""
import json
from dataclasses import asdict, replace
from pathlib import Path
import sys

from cloud_edge_robot_arm.research.protocol_evidence import _trace
from cloud_edge_robot_arm.simulation.mujoco.episode_evaluator import (
    CompletionCriteria, evaluate_evidence, sample_physical_observation,
)

criteria = CompletionCriteria("object", "target_region")


def compare(samples):
    return {name: asdict(evaluate_evidence(seq, criteria, evaluation_start_step=120))
            for name, seq in [("reset_to_terminal", samples), ("published_tail", samples[120:])]}


if sys.argv[1] == "archived":
    root = Path(__file__).resolve().parents[2] / "t8-real-raw-development"
    folder = root / "attempt-1"
    load = lambda p: json.loads(p.read_bytes())
    trace = _trace(folder, load(root / "assignment.json"), load(folder / "attempt.json"))
    result = compare([sample_physical_observation(x, criteria) for x in trace])
else:
    from tests.test_rgbd_trajectory_dataset import _sequence, _sample, _DT

    base = [_sample(i) for i in range(120)] + [
        replace(s, physics_step=s.physics_step+120, sim_time_s=s.sim_time_s+120*_DT)
        for s in _sequence()]
    base = [replace(x, self_collision_checked_pairs=(("base","link2"),)) for x in base]
    result = {}
    for step in [None,0,119,120,121]:
        seq = base.copy()
        if step is not None:
            seq[step] = replace(seq[step], workspace_violation=True)
        result[str(step)] = compare(seq)
print(json.dumps(result, sort_keys=True, indent=2))
