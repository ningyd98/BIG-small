"""Exercise only installed BIG-small modules from an empty clean directory."""

import hashlib
import json
import site
import sys
from datetime import UTC, datetime
from importlib import metadata, util
from pathlib import Path
from urllib.parse import unquote, urlsplit


def deny_network(event, _args):
    if event.startswith("socket."):
        raise RuntimeError(f"offline installed probe opened a socket: {event}")


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify(
    *,
    repo: Path,
    expected_wheel: Path,
) -> dict:
    assert sys.flags.isolated and sys.dont_write_bytecode and not site.ENABLE_USER_SITE
    assert not any(Path.cwd().iterdir())
    sys.addaudithook(deny_network)
    from cloud_edge_robot_arm.contracts import TaskContract, TaskState
    from cloud_edge_robot_arm.dashboard.event_stream import DashboardEventStream
    from cloud_edge_robot_arm.edge.runtime.demo_contracts import build_pick_place_contract
    from cloud_edge_robot_arm.edge.runtime.state_machine import TaskStateMachine
    from cloud_edge_robot_arm.edge.runtime.task_context import TaskRuntimeContext

    prefix = Path(sys.prefix).resolve()
    assert prefix != Path(sys.base_prefix).resolve()
    paths = [Path(value).resolve() for value in sys.path]
    assert all(path != repo and repo not in path.parents for path in paths)
    assert all(path != Path.cwd() for path in paths)
    distribution = metadata.distribution("BIG-small")
    assert distribution.files is not None
    files = {
        Path(distribution.locate_file(entry)).resolve()
        for entry in distribution.files if entry.parts[0] == "cloud_edge_robot_arm"
    }
    dist_info = distribution.read_text("direct_url.json")
    assert dist_info is not None
    archive = json.loads(dist_info)
    source = urlsplit(archive["url"])
    assert source.scheme == "file" and Path(unquote(source.path)) == expected_wheel
    assert archive["archive_info"]["hashes"]["sha256"] == sha(expected_wheel)
    assert "dir_info" not in archive

    contract = build_pick_place_contract(
        task_id="installed-offline", command_seq=1, plan_version=1,
        issued_at=datetime(2026, 12, 2, tzinfo=UTC),
    )
    wire = contract.model_dump_json()
    assert TaskContract.model_validate_json(wire).model_dump(mode="json") == json.loads(wire)
    schema = TaskContract.model_json_schema()
    assert {"task_id", "steps", "plan_version"} <= set(schema["properties"])
    machine = TaskStateMachine()
    context = TaskRuntimeContext.from_contract(contract)
    reject = machine.transition(context, TaskState.COMPLETED, reason="illegal jump")
    assert not reject.success and reject.error is not None
    assert reject.error.code == "INVALID_STATE_TRANSITION" and context.state == TaskState.CREATED
    transitions = [context.state.value]
    for target in (TaskState.VALIDATING, TaskState.READY, TaskState.EXECUTING, TaskState.COMPLETED):
        result = machine.transition(context, target, reason="installed offline smoke")
        assert result.success and context.state == target
        transitions.append(context.state.value)

    event_stream = DashboardEventStream()
    started = event_stream.publish("started", "offline", {"count": 1}, task_id=contract.task_id)
    finished = event_stream.publish("finished", "offline", {"count": 2}, task_id=contract.task_id)
    assert event_stream.replay_after(0) == [started, finished]
    assert event_stream.replay_after(1) == [finished] and event_stream.replay_after(2) == []
    assert [event.sequence for event in (started, finished)] == [1, 2]
    assert [event.payload for event in (started, finished)] == [{"count": 1}, {"count": 2}]
    assert started.task_id == finished.task_id == contract.task_id

    loaded = {}
    for name, module in sys.modules.copy().items():
        if name == "cloud_edge_robot_arm" or name.startswith("cloud_edge_robot_arm."):
            origin = Path(module.__file__).resolve()
            assert origin in files and prefix in origin.parents
            loaded[name] = sha(origin)
    return {
        "version": distribution.version,
        "installed_project_modules": loaded,
        "python": sys.version,
        "wheel_sha256": sha(expected_wheel),
        "dependencies": sorted(
            (item.metadata["Name"], item.version) for item in metadata.distributions()
        ),
        "console_scripts": sorted(
            entry.name for entry in distribution.entry_points if entry.group == "console_scripts"
        ),
        "package_main": util.find_spec("cloud_edge_robot_arm.__main__") is not None,
        "task_steps": len(contract.steps),
        "contract_sha256": hashlib.sha256(wire.encode()).hexdigest(),
        "schema_property_count": len(schema["properties"]),
        "accepted_transitions": transitions,
        "illegal_transition": reject.error.code,
        "replay_sequences_after_0_1_2": [
            [event.sequence for event in event_stream.replay_after(cursor)] for cursor in (0, 1, 2)
        ],
        "socket_operations": 0,
        "formal_research_started": False,
    }


if __name__ == "__main__":
    result = verify(repo=Path(sys.argv[1]), expected_wheel=Path(sys.argv[2]))
    print(json.dumps(result, indent=2, sort_keys=True))
