"""Independently reconcile the new role probe, wire budget, usage and reset observations."""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from run_g3_nominal import MAX_REQUESTS, OFFLINE, WINDOW_S, digest, read, write  # noqa: E402
from run_g3_nominal import probe as collector

from cloud_edge_robot_arm.research.freeze_evidence import verify_role_probe_evidence  # noqa: E402


def reconcile(directory):
    probe, support = directory / "probe", directory / "supervisor"
    expected = read(OFFLINE / "candidate-envelope.json")
    report = read(probe / "role-probe-report.json")
    independent = verify_role_probe_evidence(probe)
    assert independent["available"] and not independent["errors"]
    assert independent["scope"] == "NOMINAL_PROBE_ONLY"
    assert not independent["edge_acceptance"] and not independent["physical_acceptance"]
    assert report["bundle_hash"] == expected["bundle_hash"] and collector.can_accept_role_probe(
        report
    )
    assert "llvmpipe" in read(support / "egl.json")["renderer"].lower()
    events = [json.loads(row) for row in (support / "transport.jsonl").read_text().splitlines()]
    ends = [json.loads(row) for row in (support / "attempt-end.jsonl").read_text().splitlines()]
    assert len(events) == 3 * MAX_REQUESTS and len(ends) == MAX_REQUESTS
    assert report["status"] == "PASS" and report["dispatch"] is False
    guard = read(support / "transport-terminal.json")
    assert guard["reserved_requests"] == guard["http_request_entries"] == MAX_REQUESTS
    assert guard["max_in_flight"] == 1 and guard["rejected"] == []
    frames = [json.loads(row) for row in (support / "capture.jsonl").read_text().splitlines()]
    assert len(frames) == MAX_REQUESTS
    assert len({frame["physics_state_sha256"] for frame in frames}) == 1
    assert all(frame["physics_steps"] == frame["commands"] == 0 for frame in frames)
    rows = []
    for attempt, permit, frame in zip(report["attempts"], guard["permits"], frames, strict=True):
        index = attempt["index"]
        case = probe / f"attempt-{index:02d}"
        request_path, response_path = case / "request.raw", case / "response.raw"
        assert digest(request_path) == attempt["request_sha256"] == permit["request_sha256"]
        assert digest(response_path) == attempt["response_sha256"]
        assert permit["http_request_entered"] and permit["result"] == "PLANNER_RETURNED"
        assert read(case / "observation.json")["checksum_sha256"] == frame["frame_sha256"]
        response = read(response_path)
        assert response["id"] and response["model"].startswith("gpt-6.2-sol")
        usage = response["usage"]
        reserved, entered, settled = events[3 * index : 3 * index + 3]
        assert [row["event"] for row in (reserved, entered, settled)] == [
            "RESERVED",
            "HTTP_REQUEST_ENTERED",
            "SETTLED",
        ]
        assert all(row["permit"]["number"] == index + 1 for row in (reserved, entered, settled))
        end = ends[index]
        assert end["index"] == index and end["status"] == "COMPLETE"
        assert frame["monotonic_ns"] <= reserved["monotonic_ns"] <= entered["monotonic_ns"]
        assert entered["monotonic_ns"] < settled["monotonic_ns"] <= end["monotonic_ns"]
        stored_attempt = read(case / "attempt.json")
        assert stored_attempt == attempt
        costs = stored_attempt["cost_ledger"]
        (recorded,) = costs["requests"]
        assert recorded["status"] == "SUCCESS"
        assert recorded["serialized_sent_bytes"] == request_path.stat().st_size
        assert recorded["serialized_received_bytes"] == response_path.stat().st_size
        rows.append(
            {
                "phase": attempt["phase"],
                "sample_return_to_http_ms": (entered["monotonic_ns"] - frame["monotonic_ns"]) / 1e6,
                "post_return_to_geometry_check_ms": (end["monotonic_ns"] - settled["monotonic_ns"])
                / 1e6,
                "source_frame_to_geometry_check_wall_s": (
                    datetime.fromisoformat(end["utc"])
                    - datetime.fromisoformat(frame["camera_captured_at"])
                ).total_seconds(),
                "wall_latency_ms": attempt["wall_latency_ms"],
                "bytes_sent": recorded["serialized_sent_bytes"],
                "bytes_received": recorded["serialized_received_bytes"],
                "reported_model": response.get("model"),
                "input_tokens": usage.get("prompt_tokens"),
                "output_tokens": usage.get("completion_tokens"),
                "total_tokens": usage.get("total_tokens"),
                "target_hit": attempt["target_hit"],
                "destination_hit": attempt["destination_hit"],
                "monetary_cost": recorded["monetary_cost"],
            }
        )
    return {
        "scope": independent["scope"],
        "available": True,
        "model": report["request_settings"]["model"],
        "bundle_hash": report["bundle_hash"],
        "role_hashes": read(support / "started.json")["role_hashes"],
        "live_action_eligibility": "NOT_EVALUATED",
        "profile_config_version": report["request_settings"]["config_version"],
        "http_requests": MAX_REQUESTS,
        "in_flight_limit": 1,
        "total_sending_window_s": WINDOW_S,
        "frames": len(frames),
        "resets": 1,
        "physics_steps": 0,
        "commands": 0,
        "formal_credited": 0,
        "edge_acceptance": False,
        "physical_acceptance": False,
        "attempts": rows,
        "role_probe_sha256": digest(probe / "role-probe-report.json"),
        "transport_timeline_sha256": digest(support / "transport.jsonl"),
        "capture_timeline_sha256": digest(support / "capture.jsonl"),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    write(args.output, reconcile(args.input))
