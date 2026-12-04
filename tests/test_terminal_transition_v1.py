"""Software physics boundary tests. Native MuJoCo qualification is a separate run."""

import hashlib
import json
from contextlib import contextmanager, nullcontext
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from cloud_edge_robot_arm.contracts.models import RobotState
from cloud_edge_robot_arm.research.raw_episode_v3 import (
    RawEpisodeEnvelopeV3,
    RawEpisodeRecordsV3,
    _digest,
    validate_raw_episode_v3,
)
from cloud_edge_robot_arm.research.terminal_transition_v1 import (
    SNAPSHOT_BUDGET_NS,
    manifest_path,
    verify_terminal_transition_v1,
)
from cloud_edge_robot_arm.simulation.config import SimulatorConfig
from cloud_edge_robot_arm.simulation.models import PhysicalScenarioConfig
from cloud_edge_robot_arm.vision import execution, raw_recorder_v3
from cloud_edge_robot_arm.vision.owner_registration import freeze_original_visual_plan
from cloud_edge_robot_arm.vision.raw_recorder_v3 import VisualRawRecorderV3, _plain
from tests.test_visual_raw_recorder_v3 import recorder_fixture


def reset_software_fixture(backend, *, seed=171):
    backend._mujoco.mj_resetData = lambda _model, data: setattr(data, "time", 0.0)
    backend._mujoco.mj_forward = lambda _model, _data: None
    backend._model.joint = lambda name: SimpleNamespace(
        id=0 if name == "finger_left_joint" else 1,
        qposadr=(0,),
    )
    backend._model.jnt_qposadr = [7, 8]
    backend._set_free_body_pose = lambda *_args: None
    backend._set_body_mass = lambda *_args: None
    backend._set_geom_friction = lambda *_args: None
    backend.reset(PhysicalScenarioConfig.scenario("S01_NORMAL_STATIC", seed=seed))


def run_stop(tmp_path, monkeypatch, mode):
    config = SimulatorConfig(physics_dt_s=1 / 240, domain_randomization=False)
    reset_source = {
        "config": _plain(config),
        "scenario": _plain(PhysicalScenarioConfig.scenario("S01_NORMAL_STATIC", seed=171)),
        "asset_hash": hashlib.sha256(Path(config.model_path).read_bytes()).hexdigest(),
    }
    options = (
        {}
        if mode == "default"
        else {
            "terminal_snapshot_budget_ns": SNAPSHOT_BUDGET_NS,
            "terminal_reset_source_sha256": _digest(reset_source),
        }
    )
    # This is a structural unit fixture. Native model/data admission is exercised separately.
    monkeypatch.setattr(VisualRawRecorderV3, "_is_native_terminal_backend", lambda self: True)
    recorder, backend, capture, executor, identity, original = recorder_fixture(tmp_path, **options)
    robot = executor._robot
    monkeypatch.setattr(
        robot, "get_state", lambda: RobotState(connected=True, estop_engaged=backend.estop_engaged)
    )
    stop = robot.safe_stop
    stop_error = RuntimeError("original stop exception")
    stop_calls = []

    def actual_stop():
        stop_calls.append(backend.total_physics_steps)
        action = stop()
        if mode == "stop_error":
            raise stop_error
        return action

    monkeypatch.setattr(robot, "safe_stop", actual_stop)

    def audit_error(*_args, **_kwargs):
        raise RuntimeError("injected evidence failure")

    class BrokenAuditList(list):
        def append(self, _item):
            raise RuntimeError("logging itself failed")

    with capture, recorder:
        reset_software_fixture(backend)
        owner = replace(original.identity, episode_id=backend._episode_id)
        original = freeze_original_visual_plan(**{**original.freeze_inputs(), "identity": owner})
        identity = replace(
            identity,
            episode_id=backend._episode_id,
            owner_identity=owner,
            scene_hash=_digest(reset_source["scenario"]),
            config_hash=_digest(reset_source["config"]),
            asset_hash=reset_source["asset_hash"],
            clock_domain_id=recorder._clock_domain_id,
        )
        if mode == "worker":
            with pytest.raises(ValueError, match="unavailable to workers"):
                recorder.bind_worker_source(object())
            return None
        if mode in {"wrong_asset", "online", "non_native"}:
            if mode == "wrong_asset":
                identity = replace(identity, asset_hash="0" * 64)
            elif mode == "online":
                identity = replace(identity, source_kind="ONLINE_CED")
            else:
                monkeypatch.setattr(recorder, "_is_native_terminal_backend", lambda: False)
            with pytest.raises(ValueError, match="registered native SOFTWARE_ONLY reset"):
                recorder.bind_source(identity, original)
            return None
        if mode == "registration_error":
            monkeypatch.setattr(raw_recorder_v3, "uuid4", audit_error)
        if mode == "live_slot_error":
            monkeypatch.setattr(raw_recorder_v3, "uuid4", audit_error)
        if mode != "live_unbound":
            recorder.bind_source(identity, original)
        if mode in {"live_bound", "live_unbound", "live_slot_error"}:
            with monkeypatch.context() as calls:
                calls.setattr(backend, "current_physics_observation", audit_error)
                calls.setattr(robot, "safe_stop", audit_error)
                calls.setattr(capture, "capture", audit_error)
                policy = SimpleNamespace(
                    scope="VISION_CLOSED_LOOP",
                    device_pipeline="OPENCV",
                    worker_runtime=object(),
                    raw_recorder=recorder,
                )
                with pytest.raises(ValueError, match="offline terminal diagnostic"):
                    execution.run_visual_episode(object(), robot, capture, policy)
            assert not backend.command_records and backend.total_physics_steps == 0
            return None
        with recorder.purpose("SETTLE"):
            backend.step(steps=120)
        if mode == "begin_error":
            monkeypatch.setattr(recorder, "begin_terminal_latch", audit_error)
        if mode == "finish_error":
            monkeypatch.setattr(recorder, "finish_terminal_latch", audit_error)
        if mode == "enter_error":
            monkeypatch.setattr(recorder, "purpose", audit_error)
        if mode == "exit_error":
            original_purpose = recorder.purpose

            @contextmanager
            def fail_on_exit(kind):
                with original_purpose(kind) as interval_id:
                    yield interval_id
                audit_error()

            monkeypatch.setattr(recorder, "purpose", fail_on_exit)
        if mode == "slow_sample":
            sample_terminal = recorder._sample_terminal

            def over_budget():
                sample = sample_terminal()
                start = sample.start
                return replace(
                    sample, start=(start[0], start[1] - SNAPSHOT_BUDGET_NS - 1, *start[2:])
                )

            monkeypatch.setattr(recorder, "_sample_terminal", over_budget)
        log = (
            BrokenAuditList()
            if mode in {"begin_error", "finish_error", "enter_error", "exit_error"}
            else []
        )
        with recorder.purpose("HOLD") if mode == "nested_parent" else nullcontext():
            if mode == "stop_error":
                with pytest.raises(RuntimeError) as caught:
                    execution._safe_stop_with_evidence(robot, recorder, log)
                assert caught.value is stop_error
            else:
                assert execution._safe_stop_with_evidence(robot, recorder, log).success
        if mode == "repeated":
            execution._safe_stop_with_evidence(robot, recorder, log)

    expected_calls = 2 if mode == "repeated" else 1
    assert stop_calls == [120] * expected_calls
    assert backend.total_physics_steps == 120
    assert backend.estop_engaged
    assert len(backend.command_records) == 2 * expected_calls
    assert recorder.terminal_transition_publication_error is None
    return recorder.directory, _digest(reset_source)


@pytest.mark.parametrize(
    ("mode", "status"),
    [
        ("default", "MISSING"),
        ("enabled", "COMPLETE"),
        ("enter_error", "INCOMPLETE"),
        ("exit_error", "INCOMPLETE"),
        ("begin_error", "INCOMPLETE"),
        ("finish_error", "INCOMPLETE"),
        ("nested_parent", "INCOMPLETE"),
        ("registration_error", "INCOMPLETE"),
        ("slow_sample", "INCOMPLETE"),
        ("stop_error", "INCOMPLETE"),
        ("repeated", "INVALID"),
    ],
)
def test_original_stop_and_graph_survive_independent_transition_capture(
    tmp_path, monkeypatch, mode, status
):
    raw, registered = run_stop(tmp_path, monkeypatch, mode)
    view = verify_terminal_transition_v1(raw, expected_reset_source_sha256=registered)
    assert view["status"] == status, view
    if status == "COMPLETE":
        assert view["physics_step"] == 120
        assert view["state_fields_changed"] == ["estop_engaged"]
        assert view["base_v3_status"] == "INVALID"
        assert view["base_v3_reasons"] == ["terminal_snapshot_mismatch"]


@pytest.mark.parametrize("mode", ["worker", "online", "wrong_asset", "non_native"])
def test_offline_native_registration_fails_closed(tmp_path, monkeypatch, mode):
    assert run_stop(tmp_path, monkeypatch, mode) is None


@pytest.mark.parametrize("mode", ["live_bound", "live_unbound", "live_slot_error"])
def test_normal_visual_entry_refuses_requested_offline_diagnostic(tmp_path, monkeypatch, mode):
    assert run_stop(tmp_path, monkeypatch, mode) is None


def test_cold_reader_rejects_changed_sample_identity_clocks_and_base(tmp_path, monkeypatch):
    raw, registered = run_stop(tmp_path, monkeypatch, "enabled")
    path = manifest_path(raw)
    sealed = path.read_bytes()
    assert verify_terminal_transition_v1(raw)["reasons"] == ["reset_registration_unavailable"]
    assert verify_terminal_transition_v1(raw, expected_reset_source_sha256="a" * 64)["reasons"] == [
        "reset_registration_mismatch"
    ]
    mutations = (
        (lambda row: row.update(schema_version="rgbd.terminal-transition.v9"), None),
        (lambda row: row["identity"].update(attempt_id="different-attempt"), "source_identity"),
        (
            lambda row: row["pre"]["start"].update(clock_domain_id="another-clock"),
            "stop_clock_order",
        ),
        (lambda row: row["post"]["physics"].update(estop_engaged=False), "sample_digest"),
        (
            lambda row: row["post"]["start"].update(sequence=row["pre"]["start"]["sequence"]),
            "stop_clock_order",
        ),
    )
    for change, reason in mutations:
        row = json.loads(sealed)
        change(row)
        path.write_text(json.dumps(row))
        view = verify_terminal_transition_v1(raw, expected_reset_source_sha256=registered)
        assert view["status"] == "INVALID", view
        if reason is not None:
            assert view["reasons"] == [reason]

    path.write_bytes(sealed)
    worker = raw / "worker-source.json"
    worker.write_text("{}")
    assert verify_terminal_transition_v1(raw, expected_reset_source_sha256=registered)[
        "reasons"
    ] == ["worker_source_mixed_with_offline_diagnostic"]
    worker.unlink()
    ledger = raw / "allocation-ledger.json"
    original = ledger.read_bytes()
    ledger.write_bytes(original + b" ")
    assert verify_terminal_transition_v1(raw, expected_reset_source_sha256=registered)[
        "reasons"
    ] == ["base_digest"]
    ledger.write_bytes(original)
    path.unlink()
    assert verify_terminal_transition_v1(raw)["status"] == "INCOMPLETE"


def test_cold_reader_rejects_resealed_physical_change_and_late_operation(tmp_path, monkeypatch):
    raw, registered = run_stop(tmp_path, monkeypatch, "enabled")
    path = manifest_path(raw)
    sealed = json.loads(path.read_bytes())
    report_path = raw / "raw-artifacts.json"
    original_report = report_path.read_bytes()

    def reseal_base(documents, row):
        report = json.loads(original_report)
        for name, document in documents.items():
            modified = json.dumps(document).encode()
            (raw / name).write_bytes(modified)
            digest = hashlib.sha256(modified).hexdigest()
            report["file_hashes"][name] = digest
            row["base_file_hashes"][name] = digest
        updated_report = json.dumps(report).encode()
        report_path.write_bytes(updated_report)
        row["base_file_hashes"]["raw-artifacts.json"] = hashlib.sha256(updated_report).hexdigest()
        path.write_text(json.dumps(row))

    envelope_path = raw / "raw-envelope.json"
    original_envelope = envelope_path.read_bytes()
    consistency_path = raw / "raw-consistency.json"
    original_consistency = consistency_path.read_bytes()
    row = json.loads(json.dumps(sealed))
    envelope = json.loads(original_envelope)
    envelope["terminal_state_payload"]["object_bottom_z_m"] += 0.001
    row["post"]["physics"] = envelope["terminal_state_payload"]
    row["post"]["physics_sha256"] = _digest(row["post"]["physics"])
    parsed_envelope = RawEpisodeEnvelopeV3.from_json(json.dumps(envelope))
    records = RawEpisodeRecordsV3.from_json((raw / "raw-records.json").read_text())
    consistency = validate_raw_episode_v3(parsed_envelope, records).to_payload()
    reseal_base({"raw-envelope.json": envelope}, row)
    assert verify_terminal_transition_v1(raw, expected_reset_source_sha256=registered)[
        "reasons"
    ] == ["v3_cold_read_mismatch"]
    reseal_base({"raw-envelope.json": envelope, "raw-consistency.json": consistency}, row)
    assert verify_terminal_transition_v1(raw, expected_reset_source_sha256=registered)[
        "reasons"
    ] == ["unexpected_physical_change"]

    envelope_path.write_bytes(original_envelope)
    consistency_path.write_bytes(original_consistency)
    ledger = json.loads((raw / "allocation-ledger.json").read_bytes())
    ledger["backend_operation_ledger"].append(
        {**ledger["backend_operation_ledger"][-1], "operation_id": 999, "kind": "CAPTURE"}
    )
    ledger["backend_operation_allocations"] += 1
    reseal_base({"allocation-ledger.json": ledger}, sealed)
    assert verify_terminal_transition_v1(raw, expected_reset_source_sha256=registered)[
        "reasons"
    ] == ["backend_stop_ledger"]
