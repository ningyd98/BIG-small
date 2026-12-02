"""Offline checks for the four-slot nominal Sol transport and sending cutoff."""

import argparse
import http.client
import json
import socket
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from copy import copy
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))

from run_g3_nominal import (
    GENERATION,
    GUARD,
    NominalBudget,
    claim_once,
    digest,
    load_local,
    transport,
)  # noqa: E402

from cloud_edge_robot_arm.vision.model_resolver import (  # noqa: E402
    ModelConfigSnapshot,
    resolve_visual_planner,
)
from cloud_edge_robot_arm.vision.planner import RGBDModelUnavailable  # noqa: E402

FIXTURE = load_local("nominal_wire_fixture", GUARD.with_name("verify-sol-request-budget.py"))
BODY = {
    "model": transport.MODEL,
    **GENERATION,
    "messages": [{"role": "user", "content": "offline"}],
}


def main(mode, output):
    sys.addaudithook(FIXTURE.no_network)
    model = ModelConfigSnapshot(
        provider="openai_compatible",
        model=transport.MODEL,
        endpoint=transport.BASE_URL,
        weight_digest=None,
        quantization=None,
        image_size=(320, 240),
        generation_parameters=GENERATION,
        timeout_s=30,
        coordinate_system="normalized_1000",
        grasp_profile="mujoco_upright_box_v2",
    )
    planner = resolve_visual_planner(model, api_key="synthetic-only", allow_paid=True)
    budget = NominalBudget(time.monotonic() + 30)
    wire = []
    server = {"choices": []}
    entered, release = threading.Event(), threading.Event()

    def connect(connection):
        if mode == "concurrency":
            entered.set()
            assert release.wait(3)
        redirect = mode == "redirect"
        connection.sock = FIXTURE.OfflineSocket(
            server,
            wire,
            status=302 if redirect else 200,
            redirect="https://invalid.example/" if redirect else None,
        )

    def call(adapter=planner):
        return adapter._post(transport.PATH, BODY)

    expected = transport.RequestAdmissionError
    with patch.object(http.client.HTTPSConnection, "connect", connect), budget.installed():
        if mode == "serial":
            for adapter in (planner, copy(planner), planner, copy(planner)):
                assert call(adapter) == server
            FIXTURE.refuse(call, expected, "REQUEST_BUDGET_EXHAUSTED")
            assert len(wire) == 4
        elif mode == "wrong_timeout":
            wrong = copy(planner)
            wrong.timeout_s = 29.0
            FIXTURE.refuse(lambda: call(wrong), expected, "NOMINAL_TRANSPORT_TIMEOUT_MISMATCH")
            assert not wire
        elif mode == "mismatched_model":
            wrong = resolve_visual_planner(model, api_key="synthetic-only", allow_paid=False)
            FIXTURE.refuse(lambda: call(wrong), expected, "REQUEST_PROFILE_NOT_ADMITTED")
            assert not wire
        elif mode == "duplicate_claim":
            claim, directory = output.with_suffix(".claim"), output.with_suffix(".claimed")
            claim_once(claim, directory)
            FIXTURE.refuse(lambda: claim_once(claim, directory), FileExistsError)
            FIXTURE.refuse(
                lambda: claim_once(claim, directory.with_suffix(".other")), FileExistsError
            )
            assert not wire
        elif mode == "concurrency":
            with ThreadPoolExecutor(max_workers=1) as pool:
                pending = pool.submit(call)
                try:
                    assert entered.wait(3)
                    FIXTURE.refuse(call, expected, "REQUEST_ALREADY_IN_FLIGHT")
                finally:
                    release.set()
                assert pending.result(timeout=3) == server
            assert len(wire) == 1
        elif mode == "window":
            budget.deadline = time.monotonic() - 1
            FIXTURE.refuse(call, expected, "NOMINAL_SENDING_WINDOW_EXPIRED")
            assert not wire and budget.report()["reserved_requests"] == 0
        elif mode == "late_lower_boundary":
            original = budget._checked_opener

            def expire_before_http(*args, **kwargs):
                budget.deadline = time.monotonic() - 1
                return original(*args, **kwargs)

            with patch.object(budget, "_checked_opener", expire_before_http):
                FIXTURE.refuse(call, RGBDModelUnavailable)
            assert not wire and budget.report()["reserved_requests"] == 1
            assert "NOMINAL_SENDING_WINDOW_EXPIRED" in budget.report()["rejected"]
        elif mode == "redirect":
            FIXTURE.refuse(call, RGBDModelUnavailable)
            assert len(wire) == 1
        else:
            FIXTURE.refuse(
                lambda: http.client.HTTPSConnection(transport.HOST).send(b"GET / HTTP/1.1"),
                expected,
                "HTTP_SEND_WITHOUT_APPROVED_REQUEST",
            )
            FIXTURE.refuse(
                lambda: planner._get(transport.PATH), expected, "OPENER_REQUEST_NOT_ADMITTED"
            )
            FIXTURE.refuse(lambda: socket.getaddrinfo(transport.HOST, 443), PermissionError)
            assert not wire
    result = budget.report()
    assert result["max_in_flight"] <= 1 and result["http_request_entries"] == len(wire)
    source = Path(sys.modules[NominalBudget.__module__].__file__)
    with output.open("x") as stream:
        json.dump(
            result
            | {
                "mode": mode,
                "synthetic_posts": len(wire),
                "actual_cloud_requests": 0,
                "transport_sha256": digest(source),
            },
            stream,
            indent=2,
            sort_keys=True,
        )
        stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode",
        choices=(
            "serial",
            "concurrency",
            "window",
            "late_lower_boundary",
            "redirect",
            "bypass",
            "mismatched_model",
            "wrong_timeout",
            "duplicate_claim",
        ),
    )
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    main(args.mode, args.output)
