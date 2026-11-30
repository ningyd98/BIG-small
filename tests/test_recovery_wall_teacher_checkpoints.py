from contextlib import nullcontext
from hashlib import sha256
from types import SimpleNamespace

import pytest

from cloud_edge_robot_arm.datasets.rgbd import teacher
from cloud_edge_robot_arm.edge.robot_adapter import build_action_result
from tests.test_rgbd_teacher_smoke import _observation


@pytest.mark.parametrize(
    ("stop_kind", "occurrence", "captures", "actions", "frames", "unframed"),
    [
        ("BEFORE_CAPTURE", 1, 0, 0, 0, 0),
        ("AFTER_CAPTURE", 1, 1, 0, 0, 0),
        ("BEFORE_ACTION", 1, 1, 0, 0, 0),
        ("AFTER_ACTION", 1, 1, 1, 0, 1),
        ("BEFORE_CAPTURE", 2, 1, 1, 0, 1),
        ("AFTER_CAPTURE", 2, 2, 1, 1, 0),
        ("BEFORE_ACTION", 2, 2, 1, 1, 0),
        ("AFTER_ACTION", 2, 2, 2, 1, 1),
        ("omitted", 0, 2, 1, 1, 0),
        ("none", 0, 2, 1, 1, 0),
        ("omitted-interrupt", 0, 1, 1, 0, 0),
        ("none-interrupt", 0, 1, 1, 0, 0),
        ("checkpoint-interrupt", 0, 1, 1, 0, 1),
        ("allow", 0, 2, 1, 1, 0),
    ],
)
def test_teacher_checkpoint_preserves_completed_effects(
    monkeypatch,
    tmp_path,
    stop_kind,
    occurrence,
    captures,
    actions,
    frames,
    unframed,
):
    asset = tmp_path / "model.xml"
    asset.write_bytes(b"cpu-test")
    scene = SimpleNamespace(
        group_id="scene-a", asset_family_hash=sha256(asset.read_bytes()).hexdigest()
    )
    backend = SimpleNamespace(
        _require_not_in_observer_callback=lambda: None,
        _config=SimpleNamespace(model_path=asset),
        _episode_id="episode-a",
        _scenario=SimpleNamespace(scenario_id="scene-a"),
        total_physics_steps=0,
        command_records=[],
        current_physics_observation=lambda: object(),
        observe_physics_steps=lambda observer: nullcontext(),
    )
    truth = SimpleNamespace(
        object_position_m=(0.4, 0, 0.03), region_center_xy_m=(0.3, 0), object_bottom_z_m=0
    )
    monkeypatch.setattr(teacher, "sample_physical_observation", lambda *args: truth)
    observed = []
    dispatched = []
    events = []
    checks = []

    interruption = KeyboardInterrupt("capture interrupted")

    def capture(backend):
        if stop_kind in {"omitted-interrupt", "none-interrupt"} and observed:
            raise interruption
        value = _observation(f"frame-{len(observed)}", backend.total_physics_steps / 240)
        observed.append(value)
        return value

    def move(*args, **kwargs):
        result = build_action_result(
            action_type="MOVE_ABOVE",
            success=True,
            state_before={},
            state_after={},
            duration_ms=4,
            details={"physics_steps": 1},
        )
        backend.total_physics_steps += 1
        backend.command_records.append(result.action_id)
        dispatched.append(result.action_id)
        return result

    def checkpoint(kind):
        if kind == "AFTER_ACTION":
            assert len(events) == len(dispatched) == checks.count(kind) + 1
        if stop_kind == "checkpoint-interrupt" and kind == "BEFORE_CAPTURE" and observed:
            raise interruption
        checks.append(kind)
        if kind == stop_kind and checks.count(kind) == occurrence:
            raise TimeoutError("fixed deadline")

    monkeypatch.setattr(teacher, "_capture", capture)
    robot = SimpleNamespace(_backend=backend, move_above=move, approach=move, grasp=move)
    recorder = teacher.EpisodeRecorder()
    complete = stop_kind in {"omitted", "none", "allow"}
    outcome = SimpleNamespace(success=True)
    monkeypatch.setattr(teacher, "evaluate_episode", lambda *a, **kw: outcome)
    kwargs = (
        {}
        if stop_kind.startswith("omitted")
        else {"execution_checkpoint": None if stop_kind.startswith("none") else checkpoint}
    )
    if stop_kind == "allow":
        from cloud_edge_robot_arm.research.protocol_generation import _dispatch_teacher_action
        dispatch_plan = {"row": {"assignment_id": "cpu"}, "attempt": 1, "protocol_hash": "b" * 64}
        kwargs["dispatch_action"] = lambda action: _dispatch_teacher_action(
            dispatch_plan, tmp_path, backend, 1, action
        )
    expected_exit = (
        nullcontext() if complete else pytest.raises(TimeoutError, match="fixed deadline")
    )
    if stop_kind.endswith("-interrupt"):
        expected_exit = pytest.raises(KeyboardInterrupt)
    with expected_exit as failure:
        teacher.run_teacher_episode(
            scene,
            robot,
            recorder,
            settle_steps=0,
            action_observer=events.append,
            case="NO_CONTACT" if complete else "NORMAL",
            **kwargs,
        )
    if stop_kind.endswith("-interrupt"):
        assert failure.value is interruption
    assert len(observed) == captures
    assert len(dispatched) == actions
    assert [event["result"]["action_id"] for event in events] == dispatched
    assert len(recorder.frames) == frames
    assert len(recorder.unframed_actions) == unframed
    assert [frame.action.action_id for frame in recorder.frames] + [
        action.action_id for action in recorder.unframed_actions
    ] == dispatched[: frames + unframed]
    if complete:
        assert recorder.outcome is outcome
    else:
        assert recorder.outcome is None
    if observed and not frames and not stop_kind.startswith(("omitted", "none")):
        assert recorder.pending_observation is observed[0]
    if frames:
        assert recorder.frames[0].observation is observed[0]
        assert recorder.frames[0].next_observation is observed[1]
    if stop_kind == "allow":
        import json

        terminal = json.loads((tmp_path / "teacher-dispatch-01-end.json").read_bytes())
        assert terminal["state"] == "RETURNED"
        assert terminal["action_id"] == dispatched[0] == events[0]["result"]["action_id"]
        assert checks == [
            "BEFORE_CAPTURE",
            "AFTER_CAPTURE",
            "BEFORE_ACTION",
            "AFTER_ACTION",
            "BEFORE_CAPTURE",
            "AFTER_CAPTURE",
        ]
