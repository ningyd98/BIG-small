"""Software-only comparison of the original example and unchanged decision fields."""

import json
from dataclasses import asdict, replace

from tests.test_research_acceptance import effect
from tests.test_research_assignments import frozen
from tests.test_research_statistics import records

from cloud_edge_robot_arm.research.acceptance import evaluate_goals
from cloud_edge_robot_arm.research.metrics import compute_research_metrics

protocol = frozen([])
rows = [
    replace(
        r,
        costs=r.costs.model_copy(
            update={"application_bytes": 50 if r.assignment.method_id == "JOINT" else 100}
        ),
    )
    for r in records(2)
]
measured = compute_research_metrics(rows, (), (), software_only=True)
example = {
    "scope": "SOFTWARE_ONLY",
    "main_paired_group_denominator": 2,
    "effects": {k: asdict(effect(0.4, 0.2, 0.6)) for k in ("G2A_BYTES", "G2A_DURATION")},
}
summary = {
    "required_groups": protocol.spec.selected_n,
    "primary_family": measured["primary_family"],
}
for name, metric in (("reported_example", example), ("two_generated_pairs", measured)):
    summary[name] = {
        "software": [asdict(v) for v in evaluate_goals(metric, protocol, software_only=True)],
        "formal": [asdict(v) for v in evaluate_goals(metric, protocol)],
    }
print(json.dumps(summary, indent=2, sort_keys=True))
