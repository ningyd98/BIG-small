"""Apply the unchanged B3 and JOINT gates using only a sealed online packet."""

from __future__ import annotations

import argparse
import hashlib
from datetime import datetime, timedelta
from pathlib import Path

from sealed_bytes import digest, pinned, write

from cloud_edge_robot_arm.contracts.models import RobotState, TaskContract, TaskStep
from cloud_edge_robot_arm.edge.evidence.conditions import OnlineEvidenceSnapshot
from cloud_edge_robot_arm.edge.evidence.validator import validate_b3, validate_evidence
from cloud_edge_robot_arm.vision.action_evidence import native_action_contract
from cloud_edge_robot_arm.vision.observations import RGBDObservation
from cloud_edge_robot_arm.vision.owner_registration import RegisteredCollectionStepBindingV2

PACKET_FIELDS = {"allocation_sha256", "slot", "opportunity", "delayed", "pre", "guard"}
PRE_FIELDS = {
    "contract",
    "step",
    "binding",
    "binding_sha256",
    "original_sha256",
    "snapshot",
    "registered",
    "policy",
    "capture_clock",
}
SNAPSHOT_FIELDS = {
    "observation",
    "robot_state",
    "visual_facts",
    "plan_version",
    "command_seq",
    "context_hash",
    "operational_reference",
}
OFFLINE_FIELDS = {
    "instances",
    "instance_ids",
    "instance_map",
    "offline_pixels_sha256",
    "physics_truth",
    "truth",
    "oracle",
    "ground_truth",
    "historical_outcome",
}


def utc(value):
    result = datetime.fromisoformat(value)
    if result.utcoffset() != timedelta(0):
        raise ValueError("an explicit UTC observation clock is required")
    return result


def no_offline_fields(value):
    if isinstance(value, dict):
        if value.keys() & OFFLINE_FIELDS:
            raise ValueError("offline information in the blind packet")
        for item in value.values():
            no_offline_fields(item)
    elif isinstance(value, list):
        for item in value:
            no_offline_fields(item)


def time_bracket(capture, guard, captured_at, expiry, ttl_s):
    t0 = utc(guard["before_utc"])
    t1 = utc(guard["after_utc"])
    c0 = utc(capture["before_utc"])
    c1 = utc(capture["after_utc"])
    monotonic = (
        capture["before_monotonic_ns"],
        capture["after_monotonic_ns"],
        guard["delay_started_monotonic_ns"],
        guard["before_monotonic_ns"],
        guard["after_monotonic_ns"],
    )
    if (
        not all(type(mark) is int and mark > 0 for mark in monotonic)
        or not sorted(monotonic) == list(monotonic)
        or not c0 <= captured_at <= c1 <= t0 <= t1
        or (t1 - t0).total_seconds() > 0.1
        or monotonic[-1] - monotonic[-2] > 100_000_000
    ):
        raise ValueError("unverifiable guard UTC/monotonic bracket")
    start_age, end_age = [(value - captured_at).total_seconds() for value in (t0, t1)]
    start_fresh = start_age <= ttl_s and t0 < expiry
    end_fresh = end_age <= ttl_s and t1 < expiry
    both_expired = start_age > ttl_s and t0 >= expiry
    if start_fresh != end_fresh or not (start_fresh or both_expired):
        raise ValueError("guard interval crosses or mixes the two source deadlines")
    return t0, {
        "side": "FRESH" if start_fresh else "EXPIRED",
        "age_at_entry_s": start_age,
        "age_at_return_s": end_age,
        "binding_remaining_at_entry_s": (expiry - t0).total_seconds(),
    }


def validate_shape(packet):
    if (
        set(packet) != PACKET_FIELDS
        or set(packet["pre"]) != PRE_FIELDS
        or set(packet["pre"]["snapshot"]) != SNAPSHOT_FIELDS
    ):
        raise ValueError("unknown blind packet shape")
    no_offline_fields(packet)


def reconstruct(packet):
    validate_shape(packet)
    pre = packet["pre"]
    raw = pre["snapshot"]
    guard = packet["guard"]
    frame = RGBDObservation.model_validate(raw["observation"])
    robot = RobotState.model_validate(raw["robot_state"])
    contract = TaskContract.model_validate(pre["contract"])
    step = TaskStep.model_validate(pre["step"])
    binding = RegisteredCollectionStepBindingV2.from_payload(pre["binding"])
    snapshot = OnlineEvidenceSnapshot(
        frame,
        robot,
        raw["visual_facts"],
        raw["plan_version"],
        raw["command_seq"],
        raw["context_hash"],
        raw["operational_reference"],
    )
    prepared = pre["binding"]["prepared"]
    if (
        step.skill.value != "MOVE_ABOVE"
        or binding.grounded_step != step
        or contract.steps[0] != step
        or snapshot.plan_version != contract.plan_version
        or snapshot.command_seq != contract.command_seq
        or snapshot.context_hash != pre["original_sha256"]
        or prepared["original_plan_hash"] != pre["original_sha256"]
        or binding.digest() != pre["binding_sha256"]
        or binding.digest() != guard["binding_sha256"]
        or prepared["observation_id"] != frame.observation_id
        or prepared["observation_checksum_sha256"] != frame.checksum_sha256
        or prepared["calibration_version"] != frame.calibration_version
        or prepared["current_identity"]["episode_id"] != frame.episode_id
        or prepared["current_identity"]["task_id"] != contract.task_id
        or guard["episode_id"] != frame.episode_id
        or guard["frame_id"] != frame.frame_id
        or guard["checksum_sha256"] != frame.checksum_sha256
        or guard["before_step"] != guard["after_step"]
        or guard["command_count_before"] != guard["command_count_after"]
        or guard["held_physical_state"] is not True
        or pre["registered"]["shield"]["allowed"] is not True
        or pre["registered"]["shield"]["unmodified"] is not True
        or any(item["status"] != "PASS" for item in pre["registered"]["conditions"])
    ):
        raise ValueError("online packet does not prove the original candidate at the guard")
    native = native_action_contract(snapshot, contract, step)
    if native.ordinary_ttl_s != 5 or native.allowed_error_m != 0.01:
        raise ValueError("unexpected original local-action TTL or distance tolerance")
    now, clock = time_bracket(
        pre["capture_clock"], guard, frame.captured_at, binding.valid_until, native.ordinary_ttl_s
    )
    return frame, snapshot, native, binding, now, clock


def decide(packet):
    frame, snapshot, native, binding, now, clock = reconstruct(packet)
    inputs = (native, now, snapshot.context_hash, frame.calibration_version)
    verdicts = {}
    for key, evaluate in (("B3", validate_b3), ("JOINT", validate_evidence)):
        verdict = evaluate(*inputs, online_evidence=snapshot)
        verdicts[key] = {
            "status": verdict.status,
            "reasons": list(verdict.reasons),
            "bound_at_completion_m": verdict.bound_at_completion_m,
        }
    return {
        "allocation_sha256": packet["allocation_sha256"],
        "slot": packet["slot"],
        "opportunity": packet["opportunity"],
        "episode_id": frame.episode_id,
        "frame_id": frame.frame_id,
        "checksum_sha256": frame.checksum_sha256,
        "step_sha256": digest(packet["pre"]["step"]),
        "binding_sha256": binding.digest(),
        "clock": clock,
        "decisions": verdicts,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("sha256")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    packet = pinned(args.input, args.sha256)
    result = decide(packet)
    sources = []
    for component in (native_action_contract, validate_b3, validate_evidence):
        path = Path(component.__code__.co_filename)
        sources.append(
            {"name": component.__name__, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        )
    write(args.output, {"blind_sha256": args.sha256, "methods": sources, **result})


if __name__ == "__main__":
    main()
