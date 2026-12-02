"""Command-line access to the BIG-small offline software demo."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from datetime import UTC, datetime

from cloud_edge_robot_arm.contracts import TaskContract, TaskState
from cloud_edge_robot_arm.dashboard.event_stream import DashboardEventStream
from cloud_edge_robot_arm.edge.runtime.demo_contracts import build_pick_place_contract
from cloud_edge_robot_arm.edge.runtime.state_machine import TaskStateMachine
from cloud_edge_robot_arm.edge.runtime.task_context import TaskRuntimeContext


def _offline_demo() -> dict[str, object]:
    contract = build_pick_place_contract(
        task_id="bigsmall-offline-demo",
        issued_at=datetime(2026, 12, 2, tzinfo=UTC),
    )
    serialized = contract.model_dump_json()
    restored = TaskContract.model_validate_json(serialized)
    if restored != contract:
        raise RuntimeError("the task contract changed after JSON round-trip")
    schema = TaskContract.model_json_schema()
    if not {"task_id", "steps", "plan_version"} <= schema["properties"].keys():
        raise RuntimeError("the task contract schema is missing required fields")

    machine = TaskStateMachine()
    invalid = TaskRuntimeContext.from_contract(restored)
    rejected = machine.transition(invalid, TaskState.COMPLETED, reason="invalid offline jump")
    if rejected.success or rejected.error is None or invalid.state != TaskState.CREATED:
        raise RuntimeError("the state machine accepted an invalid transition")
    if rejected.error.code != "INVALID_STATE_TRANSITION":
        raise RuntimeError(f"unexpected refusal code {rejected.error.code}")

    context = TaskRuntimeContext.from_contract(restored)
    states = [context.state.value]
    for target in (TaskState.VALIDATING, TaskState.READY, TaskState.EXECUTING, TaskState.COMPLETED):
        transition = machine.transition(context, target, reason="offline lifecycle demonstration")
        if not transition.success or context.state != target:
            raise RuntimeError(f"the state machine failed to enter {target.value}")
        states.append(context.state.value)

    stream = DashboardEventStream()
    first = stream.publish(
        "demo_started", "offline", {"state": states[0]}, task_id=restored.task_id
    )
    last = stream.publish(
        "demo_completed", "offline", {"state": states[-1]}, task_id=restored.task_id
    )
    cursors = (0, first.sequence, last.sequence)
    replay = {str(cursor): stream.replay_after(cursor) for cursor in cursors}
    if replay != {"0": [first, last], str(first.sequence): [last], str(last.sequence): []}:
        raise RuntimeError("the event stream replay did not preserve event order and cursors")
    if any(event.task_id != restored.task_id for event in replay["0"]):
        raise RuntimeError("the event stream replay did not preserve the task identity")

    return {
        "scope": "offline_software_demo",
        "task_id": restored.task_id,
        "steps": len(restored.steps),
        "contract_round_trip": True,
        "states": states,
        "invalid_transition": rejected.error.code,
        "replay_sequences": {
            cursor: [event.sequence for event in events] for cursor, events in replay.items()
        },
    }


def main(argv: Sequence[str] | None = None) -> int:
    """Run the selected command and return its process exit code."""
    parser = argparse.ArgumentParser(prog="bigsmall", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("demo", help="exercise the task contract and lifecycle offline")
    parser.parse_args(argv)

    try:
        report = _offline_demo()
    except (RuntimeError, ValueError) as error:
        print(f"bigsmall demo: {error}", file=sys.stderr)
        return 1
    print(json.dumps(report, sort_keys=True))
    return 0
