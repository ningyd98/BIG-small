"""Reject out-of-scope or stale replies before a live positive Workbench launch."""

import argparse
import http.client
import socket
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_workbench_bound import (
    FrameWindow,
    one_request_budget,
    options,
    prohibit_network,
    save,
    setup,
)


def verify(output):
    previous, role = setup(Path.cwd())
    planner, _ = options("queue-dry", output, previous, role)
    from check_vector_nominal_budget import FIXTURE

    from cloud_edge_robot_arm.vision.planner import RGBDModelCallFailed

    source = datetime.now(UTC)
    age = SimpleNamespace(seconds=0.0)
    clock = lambda: age.seconds  # noqa: E731
    window = FrameWindow(
        RGBDModelCallFailed, clock=clock, utc_now=lambda: source + timedelta(seconds=age.seconds)
    )
    frame = SimpleNamespace(captured_at=source, checksum_sha256="1" * 64)
    request = SimpleNamespace(observation=frame)
    budget = one_request_budget(previous, window)
    path = previous.transport.PATH
    body = {
        "model": previous.transport.MODEL,
        **previous.GENERATION,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": "data:image/png;base64,AA=="}},
                    {"type": "image_url", "image_url": {"url": "data:image/png;base64,AA=="}},
                ],
            }
        ],
    }
    wire = []
    response = {"choices": []}

    def connect(connection):
        connection.sock = FIXTURE.OfflineSocket(
            response, wire, status=302, redirect="https://invalid.example/"
        )

    def call(route=path, payload=body):
        return window.plan_wrapper(lambda _request: planner._post(route, payload))(request)

    def late(_request):
        age.seconds = 10.001
        return "late provider value"

    denied = previous.transport.RequestAdmissionError
    with (
        patch.object(previous.BASE, "MAX_REQUESTS", 1),
        patch.object(http.client.HTTPSConnection, "connect", connect),
        budget.installed(),
    ):
        FIXTURE.refuse(lambda: planner._post(path, body), RGBDModelCallFailed)
        FIXTURE.refuse(lambda: call("/v1/other"), denied, "REQUEST_PROFILE_NOT_ADMITTED")
        FIXTURE.refuse(
            lambda: call(payload=body | {"model": "gpt-other"}),
            denied,
            "REQUEST_PROFILE_NOT_ADMITTED",
        )
        FIXTURE.refuse(
            lambda: call(payload=body | {"reasoning_effort": "high"}),
            denied,
            "REQUEST_PROFILE_NOT_ADMITTED",
        )
        FIXTURE.refuse(
            lambda: call(payload=body | {"messages": []}), denied, "PLAN_REQUIRES_TWO_IMAGES"
        )
        FIXTURE.refuse(call, previous.transport.RGBDModelUnavailable)
        assert len(wire) == 1
        FIXTURE.refuse(call, denied, "REQUEST_BUDGET_EXHAUSTED")
        FIXTURE.refuse(lambda: window.plan_wrapper(late)(request), RGBDModelCallFailed)
        FIXTURE.refuse(lambda: socket.getaddrinfo(previous.transport.HOST, 443), PermissionError)

    result = budget.report()
    assert result["reserved_requests"] == result["http_request_entries"] == 1
    assert result["max_in_flight"] == 1
    assert len(wire) == 1
    save(
        output / "offline-controls.json",
        {
            "valid": True,
            "soft_frame_limit_s": 10,
            "synthetic_http_entries": len(wire),
            "actual_provider_requests": 0,
            "wrong_path_model_generation_and_image_count_rejected": True,
            "unscoped_repeated_redirected_late_and_network_bypass_rejected": True,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("parent_network_namespace")
    args = parser.parse_args()
    assert str(Path("/proc/self/ns/net").readlink()) != args.parent_network_namespace
    sys.addaudithook(prohibit_network)
    verify(args.output)
