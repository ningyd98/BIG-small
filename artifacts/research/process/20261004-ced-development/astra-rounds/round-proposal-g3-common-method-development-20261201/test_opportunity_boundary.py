"""Check measurement and separation contracts without executing other trial slots."""

import json
import os
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from blind_gate import decide, time_bracket
from capture_opportunity import OpportunityEpisode, TranslatedEpisode
from physical_readback import metric_geometry, score_motion, synchronize
from sealed_bytes import pinned, sha, write

ORIGIN = datetime(2026, 12, 1, tzinfo=UTC)


def utc(seconds):
    return (ORIGIN + timedelta(seconds=seconds)).isoformat()


def clocks(start, end):
    return {
        "before_utc": utc(-0.01),
        "after_utc": utc(0.02),
        "before_monotonic_ns": 1,
        "after_monotonic_ns": 30_000_001,
    }, {
        "before_utc": utc(start),
        "after_utc": utc(end),
        "delay_started_monotonic_ns": 40_000_000,
        "before_monotonic_ns": round(start * 1e9) + 40_000_000,
        "after_monotonic_ns": round(end * 1e9) + 40_000_000,
    }


@pytest.mark.parametrize(
    ("start", "end", "expiry", "label"),
    [
        (4.98, 4.99, 5.0, "FRESH"),
        (4.99, 5.0, 6.0, "FRESH"),
        (5.25, 5.26, 5.0, "EXPIRED"),
        (4.99, 5.0, 5.0, None),
        (5.1, 5.11, 6.0, None),
        (0.1, 0.21, 5.0, None),
    ],
)
def test_wall_clock_recheck(start, end, expiry, label):
    capture, guard = clocks(start, end)
    args = capture, guard, ORIGIN, ORIGIN + timedelta(seconds=expiry), 5
    if label is None:
        with pytest.raises(ValueError, match="bracket|deadlines"):
            time_bracket(*args)
    else:
        now, outcome = time_bracket(*args)
        assert now == ORIGIN + timedelta(seconds=start)
        assert outcome["side"] == label


def test_monotonic_is_required_and_cannot_be_a_mujoco_time():
    capture, guard = clocks(0.1, 0.11)
    guard["before_monotonic_ns"] = 120 / 240
    with pytest.raises(ValueError, match="UTC/monotonic"):
        time_bracket(capture, guard, ORIGIN, ORIGIN + timedelta(seconds=5), 5)


def test_guard_observer_does_not_advance_state_or_reissue_command(monkeypatch):
    frame = SimpleNamespace(
        frame_id="source", captured_at=datetime.now(UTC), checksum_sha256="source bytes"
    )
    physical = SimpleNamespace(physics_step=120, episode_id="proof only")
    backend = SimpleNamespace(
        current_physics_observation=lambda: physical, command_records=["hold"]
    )
    episode = SimpleNamespace(
        pre={},
        guard=None,
        phase="SERVO_REFERENCE",
        pending_dispatch=(frame, frame.captured_at),
        backend=backend,
        alloc={"delay": False},
        pending_binding="binding",
    )
    calls = []

    def original(instance):
        calls.append(instance)
        raise ValueError("expected original refusal")

    monkeypatch.setattr(TranslatedEpisode, "active", original)

    class StandIn(OpportunityEpisode):
        pass

    instance = StandIn.__new__(StandIn)
    instance.__dict__.update(episode.__dict__)
    with pytest.raises(ValueError, match="expected original refusal"):
        instance.active()
    assert calls == [instance]
    assert backend.command_records == ["hold"]
    assert instance.guard["before_step"] == instance.guard["after_step"] == 120
    assert instance.guard["held_physical_state"] is True


@pytest.fixture(scope="module")
def historic_packet():
    originals = Path(os.environ["BIGSMALL_G3_FIXTURE"])
    seal = pinned(
        originals / "seal.json",
        "77398cfad634ad07d0d3eea88526ad33dcefd466186dd4738b092dfca4590f3e",
    )
    (row,) = (candidate for candidate in seal["cases"] if candidate["id"] == "t01-nominal")
    archive = pinned(originals / row["id"] / "pre.json", row["pre_sha256"])
    frame = pinned(originals / row["id"] / "frame.json", row["frame_sha256"])
    capture, guard = clocks(0.1, 0.11)
    old = datetime.fromisoformat(frame["captured_at"])
    for group in (capture, guard):
        for key, stamp in group.items():
            if key.endswith("_utc"):
                group[key] = (old + (datetime.fromisoformat(stamp) - ORIGIN)).isoformat()
    binding = archive["registered_binding"]
    payload = binding["prepared"]
    guard.update(
        frame_id=frame["frame_id"],
        episode_id=frame["episode_id"],
        checksum_sha256=frame["checksum_sha256"],
        binding_sha256=archive["binding_sha256"],
        before_step=120,
        after_step=120,
        held_physical_state=True,
        command_count_before=0,
        command_count_after=0,
        stop=None,
    )
    normalized_frame = frame.get("observation_id", frame["frame_id"])
    return {
        "allocation_sha256": "synthetic-fixture",
        "slot": "P",
        "opportunity": "historic-unit-test",
        "delayed": False,
        "guard": guard,
        "pre": {
            "contract": archive["executed_contract"],
            "step": archive["grounded_step"],
            "binding": binding,
            "binding_sha256": archive["binding_sha256"],
            "original_sha256": payload["original_plan_hash"],
            "registered": {
                "shield": {"allowed": True, "unmodified": True},
                "conditions": [{"status": "PASS"}],
            },
            "policy": {"minimum_height_m": 0.16, "clearance_m": 0.1},
            "capture_clock": capture,
            "snapshot": {
                "observation": frame,
                "robot_state": archive["pre_state"],
                "plan_version": payload["plan_version"],
                "command_seq": payload["command_seq"],
                "context_hash": payload["original_plan_hash"],
                "operational_reference": None,
                "visual_facts": {
                    "target_visible": {
                        "source": "rgbd_estimate",
                        "observation_id": normalized_frame,
                        "target_id": "object",
                        "value": True,
                        "identity_confirmed": True,
                    }
                },
            },
        },
    }


def test_original_gates_use_same_bound_fixture(historic_packet):
    outcome = decide(historic_packet)
    assert outcome["decisions"]["B3"]["status"] == "VALID"
    assert outcome["decisions"]["JOINT"]["status"] == "UNKNOWN"


@pytest.mark.parametrize(
    ("mutation", "match"),
    [
        (lambda p: p["pre"]["snapshot"]["visual_facts"].update(oracle="VALID"), "offline"),
        (lambda p: p["guard"].update(episode_id="other"), "original candidate"),
        (lambda p: p["guard"].update(frame_id="other"), "original candidate"),
        (
            lambda p: p["pre"]["step"]["parameters"]["target_pose"].update(x=0.01),
            "original candidate",
        ),
        (lambda p: p["guard"].update(command_count_after=1), "original candidate"),
        (lambda p: p["guard"].update(before_step=121), "original candidate"),
    ],
)
def test_cross_stream_splices_are_rejected(historic_packet, mutation, match):
    changed = deepcopy(historic_packet)
    mutation(changed)
    with pytest.raises(ValueError, match=match):
        decide(changed)


def test_truth_without_real_paired_pixels_cannot_be_joined(historic_packet):
    truth = {"reference": None, "guard": historic_packet["guard"]}
    with pytest.raises(ValueError, match="could not be joined"):
        synchronize(truth, historic_packet)


def test_independent_geometry_fails_if_any_pixel_drops_its_instance(tmp_path, historic_packet):
    folder = tmp_path / "truth"
    folder.mkdir()
    width = height = 7
    matrix = [1, 0, 0, 0, 0, -1, 0, 0, 0, 0, -1, 1, 0, 0, 0, 1]
    (folder / "rgb.u8").write_bytes(bytes(width * height * 3))
    np.full((height, width), 0.93, dtype="<f4").tofile(folder / "depth.f32")
    np.ones((height, width), dtype=np.uint8).tofile(folder / "valid.u8")
    np.full((height, width), 19, dtype="<i4").tofile(folder / "instances.i32")
    truth = {
        "offline_pixels_sha256": {path.name: sha(path) for path in folder.iterdir()},
        "geometry": {
            "object_class": "cube",
            "object_id": "object",
            "object_half_extent_m": [0.035] * 3,
            "support_height_m": 0,
            "object_to_tcp": [0] * 11 + [0.01],
        },
    }
    physical = {
        "object_geom_position_m": [0, 0, 0.035],
        "object_geom_rotation_row_major": np.eye(3).ravel().tolist(),
        "object_half_extent_m": [0.035] * 3,
        "object_bottom_z_m": 0,
        "table_top_m": 0,
        "gripper_open": True,
    }
    reference = {
        "camera_to_world": matrix,
        "intrinsics": [100, 100, 3, 3],
        "width": width,
        "height": height,
        "labels": {"19": "object_geom"},
    }
    online = deepcopy(historic_packet)
    online["pre"]["step"]["parameters"]["target_pose"] = {"x": 0, "y": 0, "z": 0.16}
    result = metric_geometry(tmp_path, truth, online, reference, physical)
    assert all(result["checks"].values())
    np.full((height, width), 8, dtype="<i4").tofile(folder / "instances.i32")
    truth["offline_pixels_sha256"]["instances.i32"] = sha(folder / "instances.i32")
    assert not metric_geometry(tmp_path, truth, online, reference, physical)["checks"][
        "target_visible"
    ]


def test_missing_actuator_samples_and_collision_ranges_remain_ineligible():
    physical = {
        "physics_step": 1,
        "sim_time_s": 1 / 240,
        "episode_id": "e",
        "self_collision_distances_m": [],
        "contact_pairs": [],
        "joint_positions_rad": [],
        "joint_velocities_rad_s": [],
        "joint_ranges_rad": [],
        "finger_positions_m": [],
        "finger_ranges_m": [],
        "tcp_position_m": [0, 0, 0.16],
        "object_geom_position_m": [0, 0, 0.035],
        "estop_engaged": False,
    }
    truth = {
        "physics": [dict(physical, physics_step=0, sim_time_s=0), physical],
        "actuators": [],
        "commands": [],
        "action": {},
        "delayed": True,
    }
    guard = {"before_step": 1, "episode_id": "e", "command_count_before": 0, "stop": None}
    checked = score_motion(truth, guard, physical, {"reference_m": [0, 0, 0.16]})
    assert not checked["checks"]["continuous_physics_and_actuators"]
    assert not checked["checks"]["complete_collision_monitor"]
    assert not checked["checks"]["no_new_action"]
    assert checked["path_safety"] == "NOT_EXECUTED"


def test_sealed_bytes_reject_rewritten_packet(tmp_path):
    packet = tmp_path / "packet.json"
    write(packet, {"frame": "one"})
    expected = sha(packet)
    packet.write_text(json.dumps({"frame": "two"}))
    with pytest.raises(ValueError, match="pinned bytes changed"):
        pinned(packet, expected)
