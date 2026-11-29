"""Exercise the original trace checker on in-memory mutations of the archived prefix."""
import json
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
from cloud_edge_robot_arm.research import protocol_evidence as protocol
from cloud_edge_robot_arm.research.protocol import content_digest

root = Path(__file__).resolve().parents[2] / "t8-real-raw-development"
folder = root / "attempt-1"
read = lambda path: json.loads(path.read_bytes())
assignment = read(root / "assignment.json")
rows = read(folder / "physical-observations.json")[:3]
header = read(folder / "attempt.json")
header.update(terminal_step=2, terminal_sim_time_s=rows[-1]["sim_time_s"],
              terminal_observation_hash=content_digest(rows[-1]))
results = {}
for mutation in ["control", "missing_step", "missing_collision_pair"]:
    fixture = deepcopy(rows)
    if mutation == "missing_step":
        del fixture[1]
    if mutation == "missing_collision_pair":
        fixture[1]["self_collision_distances_m"].pop()
    with patch.object(protocol, "_read", return_value=fixture):
        try:
            trace = protocol._trace(folder, assignment, header)
        except (ValueError, protocol.IncompleteEvidence) as exc:
            assert mutation != "control"
            results[mutation] = str(exc)
        else:
            assert mutation == "control" and len(trace) == 3
            results[mutation] = "complete three-step fixture"
print(json.dumps(results, indent=2))
