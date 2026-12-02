"""Exercise the unmetered G4 call branches with CPU-only substitutes."""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

from cloud_edge_robot_arm.simulation.mujoco import camera, skill_robot

TRAINING_RUNNER = "scripts.graduation.g1_training_live_session"


def run():
    root = Path.cwd() / "src"
    assert all(
        Path(module.__file__).resolve().is_relative_to(root) for module in (camera, skill_robot)
    )
    assert TRAINING_RUNNER not in sys.modules
    sentinel = object()
    renders = []

    def render():
        renders.append("return")
        return sentinel

    failure = RuntimeError("renderer substitute exception")

    def broken_render():
        renders.append("raise")
        raise failure

    def render_pass(callback):
        instance = SimpleNamespace(_renderer=SimpleNamespace(render=callback))
        return camera.MuJoCoRGBDCamera._render_pass(instance)

    assert render_pass(render) is sentinel
    assert renders == ["return"]
    try:
        render_pass(broken_render)
    except RuntimeError as error:
        assert error is failure
    else:
        raise AssertionError("renderer exception did not propagate")
    assert renders == ["return", "raise"]

    moves = []
    target = object()

    def move(action, resolved, **kwargs):
        moves.append((action, resolved, kwargs))
        return sentinel

    settings = {"timeout_ms": 2048, "tcp_velocity": 0.02, "acceleration": 0.1}
    response = skill_robot.MuJoCoSkillRobot.approach(
        SimpleNamespace(_move=move), "object", resolved_target=target, **settings
    )
    assert response is sentinel
    assert moves == [("APPROACH", target, settings | {"details": {"object_id": "object"}})]
    assert TRAINING_RUNNER not in sys.modules
    return {
        "approach_forwarded_unchanged": True,
        "approach_calls": len(moves),
        "conditional_training_module_loaded": False,
        "native_steps": 0,
        "renderer_stub_calls": renders,
        "renderer_propagated_same_exception": True,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
