"""Opt-in source graph evidence exercises the recorded runtime and unchanged v3 API."""

import hashlib
import json
from dataclasses import replace
from pathlib import Path
from threading import Thread

import pytest

from cloud_edge_robot_arm.contracts import RobotState
from cloud_edge_robot_arm.research.raw_episode_v3 import _digest, validate_raw_episode_v3
from cloud_edge_robot_arm.simulation.config import SimulatorConfig
from cloud_edge_robot_arm.simulation.models import (
    PhysicalFault,
    PhysicalFaultType,
    PhysicalScenarioConfig,
)
from cloud_edge_robot_arm.vision import execution
from cloud_edge_robot_arm.vision.owner_registration import freeze_original_visual_plan
from cloud_edge_robot_arm.vision.raw_recorder_v3 import RECORDER_SOURCE_PATHS, _plain
from tests.test_raw_episode_v3 import fixture
from tests.test_terminal_transition_v1 import reset_software_fixture
from tests.test_visual_raw_recorder_v3 import recorder_fixture, software_sensor_camera


def test_no_terminal_variant_is_implicitly_selected():
    from cloud_edge_robot_arm.research.raw_episode_v4 import verify_raw_episode_v4

    envelope, records = fixture()
    latch = dict(envelope.terminal_state_payload, estop_engaged=True)
    original = validate_raw_episode_v3(replace(envelope, terminal_state_payload=latch), records)
    assert original.status == "INVALID"
    assert "terminal_snapshot_mismatch" in original.reasons
    with pytest.raises(TypeError):
        verify_raw_episode_v4(envelope, records)


def record_graph(tmp_path, monkeypatch, mode):
    from cloud_edge_robot_arm.research.raw_episode_v4 import V4_SOURCE_PATHS, RawV4Registration

    config = SimulatorConfig(physics_dt_s=1 / 240, domain_randomization=False)
    if mode == "post_frame":
        config = config.model_copy(update={"render_rgb": True, "render_depth": True})
    scenario = PhysicalScenarioConfig.scenario("S01_NORMAL_STATIC", seed=171)
    files = RECORDER_SOURCE_PATHS | V4_SOURCE_PATHS
    root = Path(__file__).resolve().parents[1]
    registration = RawV4Registration(
        "b" * 64,
        "raw-attempt-1",
        "assignment-1",
        "SOFTWARE_ONLY",
        _digest(_plain(scenario)),
        hashlib.sha256(Path(config.model_path).read_bytes()).hexdigest(),
        _digest(_plain(config)),
        {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in files},
    )
    options = {} if mode == "default" else {"raw_v4_registration": registration}
    recorder, backend, capture, executor, identity, original = recorder_fixture(tmp_path, **options)
    if mode == "post_frame":
        software_sensor_camera(backend)
    robot = executor._robot
    stop = robot.safe_stop
    observation = backend.current_physics_observation
    calls = []

    def count_read():
        calls.append(backend.total_physics_steps)
        return observation()

    monkeypatch.setattr(backend, "current_physics_observation", count_read)
    monkeypatch.setattr(
        robot,
        "get_state",
        lambda: RobotState(
            connected=True,
            estop_engaged=backend.estop_engaged,
            stopped=backend.estop_engaged,
        ),
    )
    error = RuntimeError("foreground stop returned an exception")
    if mode == "stop_error":

        def fail_after_stopping():
            stop()
            raise error

        monkeypatch.setattr(robot, "safe_stop", fail_after_stopping)

    with capture, recorder:
        reset_software_fixture(backend)
        owner = replace(original.identity, episode_id=backend._episode_id)
        original = freeze_original_visual_plan(**{**original.freeze_inputs(), "identity": owner})
        identity = replace(
            identity,
            episode_id=backend._episode_id,
            owner_identity=owner,
            clock_domain_id=recorder._clock_domain_id,
            scene_hash=registration.scene_hash,
            asset_hash=registration.asset_hash,
            config_hash=registration.config_hash,
        )
        recorder.bind_source(identity, original)
        with recorder.purpose("SETTLE"):
            backend.step(steps=120)
        calls.clear()
        if mode == "fault":
            recorded_friction = []
            monkeypatch.setattr(
                backend, "_set_geom_friction", lambda _geom, value: recorded_friction.append(value)
            )
            backend.inject_fault(
                PhysicalFault(PhysicalFaultType.FRICTION_VARIATION, {"friction_coefficient": 0.2})
            )
            backend.inject_fault(
                PhysicalFault(
                    PhysicalFaultType.FRICTION_VARIATION,
                    {"friction_coefficient": scenario.friction_coefficient},
                )
            )
            assert recorded_friction == [0.2, scenario.friction_coefficient]
        if mode == "foreign_thread":

            def attempt_invalid_step():
                with pytest.raises(ValueError, match="steps must be positive"):
                    backend.step(steps=0)

            thread = Thread(target=attempt_invalid_step)
            thread.start()
            thread.join()
        changed_source = (
            recorder.source_root / "src/cloud_edge_robot_arm/research/raw_episode_v4.py"
        )
        if mode == "source_drift":
            original_source = changed_source.read_bytes()
            changed_source.write_bytes(original_source + b"\n")
        if mode == "stop_error":
            with pytest.raises(RuntimeError) as caught:
                execution._safe_stop_with_evidence(robot, recorder, [])
            assert caught.value is error
        elif mode == "early_seal":
            original_report = recorder.flush()
            sealed = [path for path in recorder.directory.parent.rglob("*") if path.is_file()]
            first = {
                path: (path.read_bytes(), path.stat().st_mtime_ns, path.stat().st_ino)
                for path in sealed
            }
            with recorder.purpose("VERIFY_ADVANCE"):
                backend.step(steps=1)
            with monkeypatch.context() as hooks:
                hooks.setattr(recorder, "_write_json", lambda *_: pytest.fail("sealed graph write"))
                assert recorder.flush() == original_report
        elif mode not in {"unchanged", "source_drift"}:
            assert execution._safe_stop_with_evidence(robot, recorder, []).success
        stop_reads = list(calls)
        if mode == "post_frame":
            recorder.capture(source_only=True)
    if mode == "early_seal":
        assert backend.total_physics_steps == 121
        assert {
            path: (path.read_bytes(), path.stat().st_mtime_ns, path.stat().st_ino)
            for path in sealed
        } == first
        assert recorder.raw_v4_publication_error == "post_seal_activity_outside_originals"
    else:
        assert backend.total_physics_steps == 120
    if mode == "source_drift":
        changed_source.write_bytes(original_source)
    return recorder, registration, stop_reads


@pytest.mark.parametrize(
    ("mode", "status", "variant"),
    [
        ("default", "MISSING", None),
        ("unchanged", "COMPLETE", "UNCHANGED"),
        ("stop", "COMPLETE", "SAFE_STOP_LATCH"),
        ("stop_error", "INCOMPLETE", None),
    ],
)
def test_v4_source_must_be_declared_and_same_step_stop_reuses_existing_reads(
    tmp_path, monkeypatch, mode, status, variant
):
    from cloud_edge_robot_arm.research.raw_episode_v4 import verify_raw_episode_v4

    recorder, registration, stop_reads = record_graph(tmp_path, monkeypatch, mode)
    raw = recorder.directory
    view = verify_raw_episode_v4(
        raw,
        expected_registration=registration,
        source_root=recorder.source_root,
    )
    assert view["status"] == status, (view, recorder.raw_v4_publication_error)
    assert view.get("terminal_variant") == variant
    assert stop_reads == ([] if mode == "unchanged" else [120, 120])
    old = json.loads((raw / "raw-consistency.json").read_bytes())
    assert old["status"] == ("COMPLETE" if mode == "unchanged" else "INVALID")
    if mode == "stop":
        assert old["reasons"] == ["terminal_snapshot_mismatch"]


def test_resealed_command_end_cannot_hide_non_latch_state_change(tmp_path, monkeypatch):
    from cloud_edge_robot_arm.research.raw_episode_v4 import verify_raw_episode_v4

    recorder, registration, _ = record_graph(tmp_path, monkeypatch, "stop")
    raw = recorder.directory
    manifest = raw.parent / "raw_episode_v4" / "manifest.json"
    original = manifest.read_text()
    checks = [
        (
            lambda row: row["hold_end"]["physics"].update(gripper_open=False),
            "hold_end_not_integration",
        ),
        (
            lambda row: row["emergency_end"]["physics"].update(gripper_open=False),
            "emergency_end_not_terminal_latch",
        ),
        (lambda row: row["emergency_end"].update(operation_id=1), None),
        (lambda row: row.update(emergency_end=None), "closed_terminal_variant"),
        (lambda row: row["terminal"].update(operation_after=1), "terminal_read_state_or_cursor"),
    ]
    for change, expected in checks:
        row = json.loads(original)
        change(row)
        for name in ("emergency_end", "hold_end"):
            if row[name] is not None:
                row[name]["physics_sha256"] = _digest(row[name]["physics"])
        manifest.write_text(json.dumps(row))
        view = verify_raw_episode_v4(
            raw, expected_registration=registration, source_root=recorder.source_root
        )
        assert view["status"] == "INVALID", view
        if expected:
            assert view["reasons"] == [expected]
    manifest.write_text(original)
    with (raw / "allocation-ledger.json").open("a") as f:
        f.write(" ")
    view = verify_raw_episode_v4(
        raw, expected_registration=registration, source_root=recorder.source_root
    )
    assert view["reasons"] == ["original_length_changed"]


@pytest.mark.parametrize("side", ["before", "after", "overlap", "overlap_post"])
def test_shared_graph_joins_same_step_frame_to_the_right_observation(side):
    from cloud_edge_robot_arm.research.raw_episode_v3 import (
        _TerminalLatchWindow,
        _validate_raw_episode_graph,
    )

    envelope, records = fixture()
    post = dict(envelope.terminal_state_payload, estop_engaged=True)
    envelope = replace(envelope, terminal_state_payload=post)
    before, frame = records.frames
    capture = next(row for row in records.intervals if row.interval_id == frame.interval_id)
    assert capture.end is not None
    start, end = capture.start.mono_before_ns, capture.end.mono_after_ns
    if side == "after":
        window = _TerminalLatchWindow(start - 150, start - 10)
        frame = replace(frame, joined_physics_observation_hash=_digest(post))
    elif side == "before":
        window = _TerminalLatchWindow(end + 10, end + 150)
    else:
        window = _TerminalLatchWindow(start + 50, end + 150)
        if side == "overlap_post":
            frame = replace(frame, joined_physics_observation_hash=_digest(post))
    graph = replace(records, frames=(before, frame))
    view = _validate_raw_episode_graph(envelope, graph, latch=window)
    if side.startswith("overlap"):
        assert view.status == "INCOMPLETE"
        assert view.reasons == ("terminal_capture_overlaps_latch",)
    else:
        assert view.status == "COMPLETE", view.reasons
    old = validate_raw_episode_v3(envelope, graph)
    assert old.status == "INVALID"
    assert "terminal_snapshot_mismatch" in old.reasons


def test_unrelated_source_corruption_still_fails_with_verified_latch():
    from cloud_edge_robot_arm.research.raw_episode_v3 import (
        _TerminalLatchWindow,
        _validate_raw_episode_graph,
    )

    envelope, records = fixture()
    post = dict(envelope.terminal_state_payload, estop_engaged=True)
    envelope = replace(envelope, terminal_state_payload=post)
    frame = records.frames[-1]
    capture = next(row for row in records.intervals if row.interval_id == frame.interval_id)
    assert capture.end is not None
    end = capture.end.mono_after_ns
    window = _TerminalLatchWindow(end + 10, end + 150)
    graph = replace(
        records, frames=(records.frames[0], replace(frame, pass_state_hashes=("0" * 64,) * 3))
    )
    view = _validate_raw_episode_graph(envelope, graph, latch=window)
    assert view.status == "INVALID" and "camera_pass_state_hash_mismatch" in view.reasons


@pytest.mark.parametrize("mode", ["fault", "source_drift", "early_seal", "foreign_thread"])
def test_unaudited_mutation_drift_and_interrupted_run_cannot_change_a_sealed_graph(
    tmp_path, monkeypatch, mode
):
    from cloud_edge_robot_arm.research.raw_episode_v4 import verify_raw_episode_v4

    recorder, registration, _ = record_graph(tmp_path, monkeypatch, mode)
    result = verify_raw_episode_v4(
        recorder.directory, expected_registration=registration, source_root=recorder.source_root
    )
    if mode == "early_seal":
        assert result["status"] == "COMPLETE" and result["counts"]["physics_recorded"] == 120
    else:
        assert result["status"] in {"INCOMPLETE", "INVALID"}, result
        if mode in {"fault", "foreign_thread"}:
            assert "original_source_mutation_or_lifecycle" in recorder.raw_v4_publication_error


def test_second_recorder_cannot_overwrite_claimed_originals(tmp_path, monkeypatch):
    recorder, registration, _ = record_graph(tmp_path / "one", monkeypatch, "stop")
    from cloud_edge_robot_arm.research.raw_episode_v4 import verify_raw_episode_v4

    before = (recorder.directory / "raw-artifacts.json").read_bytes()
    second, _, capture, *_ = recorder_fixture(tmp_path / "two")
    second.directory = recorder.directory
    with capture, second, pytest.raises(RuntimeError, match="cannot overwrite originals"):
        second.flush()
    assert (recorder.directory / "raw-artifacts.json").read_bytes() == before
    result = verify_raw_episode_v4(
        recorder.directory,
        expected_registration=registration,
        source_root=recorder.source_root,
    )
    assert result["status"] == "COMPLETE", result


def test_durable_frame_version_parity(tmp_path, monkeypatch):
    from cloud_edge_robot_arm.research.raw_episode_v4 import verify_raw_episode_v4

    recorder, registration, reads = record_graph(tmp_path, monkeypatch, "post_frame")
    assert reads == [120, 120]
    raw = recorder.directory
    old = json.loads((raw / "raw-consistency.json").read_bytes())
    assert old["status"] == "INVALID"
    assert old["reasons"] == ["terminal_snapshot_mismatch", "frame_render_pass_state_join_mismatch"]
    result = verify_raw_episode_v4(
        raw, expected_registration=registration, source_root=recorder.source_root
    )
    assert result["status"] == "COMPLETE", (result, recorder.raw_v4_publication_error)
    assert result["counts"]["recorded_acquisitions"] == 1
    report_path = raw / "raw-artifacts.json"
    original_report = report_path.read_bytes()
    manifest_path = raw.parent / "raw_episode_v4" / "manifest.json"
    original_manifest = manifest_path.read_bytes()
    for edit in (
        lambda report: report["reasons"].reverse(),
        lambda report: report["reasons"].pop(),
        lambda report: report.update(allocated_acquisitions=0),
        lambda report: report["reasons"].append("source_inventory: transient source drift"),
    ):
        report = json.loads(original_report)
        edit(report)
        altered = json.dumps(report).encode()
        report_path.write_bytes(altered)
        manifest = json.loads(original_manifest)
        manifest["originals"]["raw-artifacts.json"] = {
            "sha256": hashlib.sha256(altered).hexdigest(),
            "bytes": len(altered),
        }
        manifest_path.write_text(json.dumps(manifest))
        result = verify_raw_episode_v4(
            raw, expected_registration=registration, source_root=recorder.source_root
        )
        assert result["status"] == "INVALID" and result["reasons"] == [
            "base_source_verdict_not_accepted"
        ]
