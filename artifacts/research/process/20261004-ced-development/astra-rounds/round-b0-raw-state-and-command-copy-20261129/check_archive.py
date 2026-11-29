"""Reconcile the candidate against archived native states and command results."""
import hashlib
import json
from pathlib import Path
from types import MappingProxyType
from unittest.mock import Mock

from cloud_edge_robot_arm.simulation.mujoco.backend import MuJoCoPhysicsBackend
from cloud_edge_robot_arm.vision.raw_recorder_v3 import _plain, _plain_digest

here = Path(__file__).parent
plan = json.loads((here / "plan.json").read_bytes())
source = Path("cache/research/raw/20261129-b0-bootstrap-episode-identity-01/raw_episode_v3/raw-records.json")
assert hashlib.sha256(source.read_bytes()).hexdigest() == plan["evidence_sha256"][str(source)]
records = json.loads(source.read_bytes())
state = json.loads(source.with_name("raw-envelope.json").read_bytes())["reset_state_payload"]

def frozen(value):
    if type(value) is dict:
        return MappingProxyType({key: frozen(item) for key, item in value.items()})
    if type(value) is list:
        return tuple(map(frozen, value))
    return value

def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()

for row in records["physics"]:
    assert _plain_digest(state) == row["previous_state_hash"]
    for name in ("control_payload", "post_state_payload"):
        assert wire(_plain(frozen(row[name]))) == wire(row[name])
    state = row["post_state_payload"]
backend = MuJoCoPhysicsBackend()
backend.current_physics_observation = Mock(return_value=state)
for row in records["commands"]:
    start = len(backend._command_records)
    command = row["command_payload"]
    backend._command_records.append(command)
    detached = backend._operation_result("COMMAND", None, start)["command_records"]
    assert wire(detached) == wire([command])
    detached[0].clear()
    assert backend._command_records[-1] == command and command
print(json.dumps(dict(physics=len(records["physics"]), controls=len(records["physics"]),
                      isolated_command_results=len(records["commands"]),
                      reset_envelope_sha256=hashlib.sha256(source.with_name("raw-envelope.json").read_bytes()).hexdigest())))
