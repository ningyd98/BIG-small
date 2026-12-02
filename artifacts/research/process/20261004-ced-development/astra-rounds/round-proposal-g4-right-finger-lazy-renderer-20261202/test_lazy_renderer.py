"""Check readiness and exclusive development paths without opening a renderer."""

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parent.parent / "round-proposal-g4-right-finger-mechanism-20261202"
    ),
)
import run_finger_control as probe  # noqa: E402


def test_lazy_camera_is_required_by_first_teacher_capture():
    backend = SimpleNamespace(_camera=None, total_physics_steps=120, command_records=[])
    assert probe.qualified_context(backend, {}, "AFTER_SETTLE", 0, 0, lambda: pytest.fail()) is None
    with pytest.raises(AssertionError):
        probe.qualified_context(backend, {}, "AFTER_CAPTURE", 0, 0, lambda: pytest.fail())


def test_real_observation_context_verifies_without_advancing_any_counter():
    calls = []
    gl = SimpleNamespace(make_current=lambda: calls.append("current"))
    camera = SimpleNamespace(_renderer=SimpleNamespace(_gl_context=gl))
    backend = SimpleNamespace(_camera=camera, total_physics_steps=120, command_records=[])
    expected = {"renderer": "test software identity"}
    evidence = probe.qualified_context(backend, expected, "AFTER_CAPTURE", 0, 0, lambda: expected)
    assert (
        calls == ["current"]
        and evidence["physics_step"] == 120
        and evidence["backend_commands"] == 0
    )
    with pytest.raises(AssertionError):
        probe.qualified_context(backend, expected, "AFTER_SETTLE", 0, 0, lambda: {})
    with pytest.raises(AssertionError):
        probe.qualified_context(backend, expected, "AFTER_CAPTURE", 1, 0, lambda: expected)


def test_original_failure_cannot_license_B_or_be_reused(tmp_path, monkeypatch):
    monkeypatch.setattr(probe, "PRIVATE", tmp_path)
    (tmp_path / "A").mkdir()
    assert probe.mode_path("A") == tmp_path / "A-recovered"
    assert probe.mode_path("B") == tmp_path / "B-recovered"
    with pytest.raises(FileNotFoundError):
        probe.completed_baseline(tmp_path / "A-recovered", "expected")
    with pytest.raises(AssertionError):
        probe.mode_path("A-recovered")
    (tmp_path / "A-recovered").mkdir()
    with pytest.raises(AssertionError):
        probe.mode_path("A")
