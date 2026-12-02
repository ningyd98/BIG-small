"""Independently distinguish a real cloud expiry from transport or motion failure."""

import json
import math
import sys
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from run_expired import ORIGINAL, PLAN, PRIVATE, TTL_REFUSAL, frozen_inputs, read, sha  # noqa: E402

sys.path.insert(0, str(ORIGINAL))
import read_prefix as prefix  # noqa: E402

assert Path(prefix.__file__) == ORIGINAL / "read_prefix.py"


def check_age(record, cloud, local):
    assert record["refusal"] == TTL_REFUSAL
    assert record["cloud_captured_at"] == cloud.isoformat()
    assert record["local_captured_at"] == local.isoformat()
    check_time = datetime.fromisoformat(record["decision_utc"])
    observed = ((check_time - cloud).total_seconds(), (check_time - local).total_seconds())
    assert observed == (record["cloud_age_s"], record["local_age_s"])
    assert observed[0] > 10 and 0 <= observed[1] <= 5
    try:
        prefix.check_age(cloud, local, check_time)
    except prefix.pair.PairRefusal as error:
        assert str(error) == TTL_REFUSAL
    else:
        raise AssertionError("cold age check did not re-create the refusal")
    return observed


def check_commands(events, commands, expected_prefix):
    attempts = [row for row in events if row["stage"] == "ATTEMPT"]
    executed = [row for row in attempts if row["action"] is not None]
    assert tuple(row["step_id"] for row in executed) == tuple(expected_prefix)
    assert all(row["success"] for row in executed)
    [planned_lift] = [row for row in attempts if row["action"] is None]
    assert planned_lift["step_id"] == "lift" and not planned_lift["success"]
    past = planned_lift["command_index_after"]
    assert past == planned_lift["command_index_before"]
    assert all(row["type"] == "hold_current_joints" for row in commands[past:])
    return past, len(commands) - past


def validate_terminal(final, speed, xyz):
    assert tuple(xyz) == tuple(final.object_position_m)
    assert not final.gripper_open and final.left_finger_contact and final.right_finger_contact
    assert speed <= 0.02
    assert any(
        abs(pos - center) + half > region + 1e-9
        for pos, center, half, region in zip(
            final.object_position_m[:2],
            final.region_center_xy_m,
            final.object_half_extent_xy_m,
            final.region_half_extent_xy_m,
            strict=True,
        )
    )


def verify(raw):
    frozen_inputs()
    assert raw in {PRIVATE / "free/raw", PRIVATE / "paid/raw"} and raw == raw.resolve()
    assert all(not path.is_symlink() for path in raw.rglob("*"))
    with patch.object(prefix, "PRIVATE", PRIVATE):
        independent = prefix.verify(raw)
    result = read(raw / "result.json")
    events, commands = (read(raw / name) for name in ("events.json", "commands.json"))
    gate, delivery, binding = (
        read(raw / name) for name in ("gate.json", "delivery.json", "binding.json")
    )
    packed = {
        purpose: prefix.frame(raw / purpose)
        for purpose in ("initial", "request", "local-review", "final")
    }
    request, local = (packed[name] for name in ("request", "local-review"))
    assert len({frame.episode_id for frame in packed.values()}) == 1
    assert len({frame.frame_id for frame in packed.values()}) == len(packed)
    assert all((frame.width, frame.height) == (640, 480) for frame in packed.values())
    age_cloud, age_local = check_age(gate, request.captured_at, local.captured_at)
    queued, delivered = (delivery[phase] for phase in ("queued", "delivered"))
    assert datetime.fromisoformat(delivered["utc"]) <= local.captured_at
    assert gate["decision_monotonic_ns"] >= delivered["monotonic_ns"] >= queued["monotonic_ns"]
    elapsed = delivered["monotonic_ns"] - queued["monotonic_ns"]
    assert elapsed == delivery["actual_wait_ns"]
    queued_age = (datetime.fromisoformat(queued["utc"]) - request.captured_at).total_seconds()
    wait = delivery["requested_wait_s"]
    assert queued_age == delivery["age_at_queue_s"] and queued_age >= 0
    assert wait == (10.5 - queued_age if queued_age <= 10 else 0.0)
    assert delivery["binding_hash"] == binding["digest"]
    assert delivery["source_frame_sha256"] == request.checksum_sha256
    intent = prefix.pair.VisualRepairIntent.model_validate(read(raw / "intent.json"))
    assert tuple(prefix.parse_proposals(intent, binding["digest"])) == prefix.SUFFIX
    [refusal] = [row for row in events if row["stage"] == "REFUSED"]
    [bound] = [row for row in events if row["stage"] == "RECOVERY_BOUND"]
    assert bound["step"] == refusal["step"] and refusal["wall_since_fault_s"] < 60
    assert (
        not any(row["stage"] == "LOCAL_REVIEW" for row in events)
        and not (raw / "merged.json").exists()
    )
    assert refusal["reason"] == independent["local_refusal"] == TTL_REFUSAL
    assert independent["actual_gripper_close_dispatches"] == 1
    command_before, holds = check_commands(events, commands, prefix.PREFIX)
    assert holds == 2

    samples = [prefix.audit.read_sample(row) for row in read(raw / "physics.json")]
    clocks = read(raw / "clocks.json")
    final, speed = samples[-1], clocks["peak_joint_speed_rad_s"][-1]
    validate_terminal(final, speed, independent["final_center_xyz_m"])
    assert not independent["physical"]["success"]
    assert independent["physical"]["safety_assessment"] == "SCOPED_NO_VIOLATION"
    assert (
        all(
            not row.gripper_open and row.left_finger_contact and row.right_finger_contact
            for row in samples[-25:]
        )
        and max(clocks["peak_joint_speed_rad_s"][-25:]) <= 0.02
    )
    assert samples[-1].sim_time_s - samples[-25].sim_time_s >= 0.1 - 1e-8
    assert math.isclose(samples[-1].sim_time_s, packed["final"].sim_time_s, abs_tol=1e-9)

    provider = None
    live = independent["live"]
    assert live == (raw == PRIVATE / "paid/raw") and independent["requests"] == int(live)
    if live:
        clocks = read(raw / "transport-clocks.json")
        assert set(clocks) == {"REQUEST", "RESPONSE"}
        request_sent, response_received = (clocks[key] for key in ("REQUEST", "RESPONSE"))
        assert all(
            clocks[phase]["body_sha256"] == sha(raw / f"cloud-{phase.lower()}.body")
            for phase in clocks
        )
        ready = delivery["transport_done"]
        assert (
            request_sent["monotonic_ns"]
            < response_received["monotonic_ns"]
            <= ready["monotonic_ns"]
            <= queued["monotonic_ns"]
        )
        claim = read(PRIVATE / "paid.claim")
        assert claim == {"episode_id": result["episode_id"], "binding_hash": binding["digest"]}
        response = read(raw / "cloud-response.body")
        model = response.get("model", "")
        assert model == "gpt-6.2-sol" or model.startswith("gpt-6.2-sol-")
        at_response = (
            datetime.fromisoformat(response_received["utc"]) - request.captured_at
        ).total_seconds()
        assert at_response >= 0
        provider = {
            "model": model,
            "response_id": response.get("id"),
            "wire": independent["wire"],
            "application_transport_s": (
                response_received["monotonic_ns"] - request_sent["monotonic_ns"]
            )
            / 1e9,
            "frame_age_at_response_s": at_response,
            "arrived_within_ttl": at_response <= 10,
        }
    else:
        assert delivery["transport_done"] is None
        assert not (raw / "transport-clocks.json").exists() and not (raw / "wire.json").exists()
    return {
        "live": live,
        "preflight_refusal_verified": not live,
        "refusal": TTL_REFUSAL,
        "requests": independent["requests"],
        "provider": provider,
        "cloud_frame_age_s": age_cloud,
        "local_frame_age_s": age_local,
        "controlled_wait_s": elapsed / 1e9,
        "request_and_refusal_physics_step": bound["step"],
        "command_count_at_fault": command_before,
        "explicit_safety_holds_after_fault": holds,
        "actual_recovery_dispatches": 0,
        "actual_steps": independent["actual_steps"],
        "terminal_final_center_xyz_m": independent["final_center_xyz_m"],
        "terminal_held": True,
        "terminal_in_target_region": False,
        "terminal_25_step_peak_speed_rad_s": max(
            read(raw / "clocks.json")["peak_joint_speed_rad_s"][-25:]
        ),
        "physics_samples": len(samples),
        "official_online_g4_added": 0,
        "egl_fingerprint": independent["egl_fingerprint"],
        "raw_sha256": independent["raw_sha256"],
        "runner_sha256": sha(HERE / "run_expired.py"),
        "reader_sha256": sha(Path(__file__)),
        "plan_sha256": sha(PLAN),
    }


if __name__ == "__main__":
    mode, name = sys.argv[1:]
    assert (
        sys.flags.isolated
        and sys.dont_write_bytecode
        and mode in {"free", "paid"}
        and name in {"a", "b"}
    )
    result = verify(PRIVATE / mode / "raw")
    with (PRIVATE / f"{mode}-{name}.json").open("x") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")
