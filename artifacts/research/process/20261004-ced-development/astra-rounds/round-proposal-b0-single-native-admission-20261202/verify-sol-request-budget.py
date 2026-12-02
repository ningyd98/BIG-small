"""Exercise the original Sol planner and HTTPS request path with synthetic wire I/O."""

import argparse
import hashlib
import http.client
import io
import json
import socket
import sys
import threading
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from copy import copy
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from unittest.mock import patch

from cloud_edge_robot_arm.research.cost_ledger import CostLedger
from cloud_edge_robot_arm.research.freeze_evidence import _read_frame
from cloud_edge_robot_arm.research.network import NetworkInjector, NetworkSchedule
from cloud_edge_robot_arm.vision.model_resolver import ModelConfigSnapshot, resolve_visual_planner
from cloud_edge_robot_arm.vision.planner import RGBDModelUnavailable
from cloud_edge_robot_arm.vision.supervision import SupervisionContext

HERE = Path(__file__).resolve().parent
SPEC = spec_from_file_location("b0_sol_request_budget", HERE / "sol-request-budget-candidate.py")
budget_code = module_from_spec(SPEC)
sys.modules[SPEC.name] = budget_code
SPEC.loader.exec_module(budget_code)
GENERATION = {"reasoning_effort": "low", "max_completion_tokens": 4096}
PROBE_FRAME = Path("cache/research/proposal-all-tests-sol62-20261130/live-sol62-role-01/attempt-00")
MODEL, HOST, PATH = budget_code.MODEL, budget_code.HOST, budget_code.PATH
BODY = {"model": MODEL, **GENERATION, "messages": [{"role": "user", "content": "offline test"}]}


def no_network(event, _args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
        raise PermissionError("offline transport verification")


def refuse(action, error_type, expected=None):
    try:
        action()
    except error_type as error:
        if expected is not None:
            assert str(error) == expected
        return type(error).__name__
    raise AssertionError("expected local transport denial")


class OfflineSocket:
    def __init__(self, content, events, *, status=200, redirect=None):
        self._events = events
        body = json.dumps(content).encode()
        destination = b"" if redirect is None else f"Location: {redirect}\r\n".encode()
        self._reply = (
            f"HTTP/1.1 {status} response\r\nContent-Length: {len(body)}\r\n".encode()
            + destination
            + b"\r\n"
            + body
        )

    def sendall(self, data):
        if data.startswith(b"POST "):
            self._events.append(data.split(b"\r\n", 1)[0].decode())

    def makefile(self, mode):
        assert mode == "rb"
        return io.BytesIO(self._reply)

    def close(self):
        pass


def visual_call():
    observation = _read_frame(PROBE_FRAME).observation
    context = SupervisionContext(
        episode_id=observation.episode_id,
        observation_id=observation.observation_id,
        captured_at=observation.captured_at,
        plan_version=1,
        state_version=2,
        next_step_id="offline_step",
        next_skill="MOVE_ABOVE",
        task_instruction="pick the cube",
        proprioception={},
    )
    decision = context.model_dump(
        include={
            "episode_id",
            "observation_id",
            "plan_version",
            "state_version",
            "next_step_id",
        }
    )
    wire = {
        "choices": [
            {
                "message": {
                    "content": json.dumps(
                        decision | {"recommendation": "CONTINUE", "reason": "offline fixture"}
                    )
                }
            }
        ]
    }
    return context, observation, wire


def test_case(mode):
    ledger = CostLedger()
    transport = []
    captures = []
    checkpoints = []
    entered = threading.Event()
    release = threading.Event()
    tested = []
    limiter = budget_code.SolRequestBudget(GENERATION, record_event=checkpoints.append)
    snapshot = ModelConfigSnapshot(
        provider="openai_compatible",
        model=MODEL,
        endpoint=budget_code.BASE_URL,
        weight_digest=None,
        quantization=None,
        image_size=(320, 240),
        generation_parameters=GENERATION,
        timeout_s=30,
        coordinate_system="normalized_1000",
        grasp_profile="mujoco_upright_box_v2",
    )
    planner = resolve_visual_planner(snapshot, api_key="synthetic-fixture-key", allow_paid=True)
    planner.cost_ledger = ledger
    planner.raw_transport_observer = lambda phase, route, raw: captures.append(
        {"phase": phase, "route": route, "sha256": hashlib.sha256(raw).hexdigest()}
    )
    context, observation, fake_wire = visual_call()
    state = {"connects": 0}

    def connection(connection):
        state["connects"] += 1
        current = state["connects"]
        if mode == "concurrency":
            entered.set()
            assert release.wait(5)
        if mode == "timeout" and current == 1:
            raise TimeoutError("synthetic TLS connection timeout")
        if mode == "repeat":
            refuse(
                lambda: connection.request("POST", PATH, json.dumps(BODY).encode()),
                budget_code.RequestAdmissionError,
                "HTTP_REQUEST_NOT_ADMITTED",
            )
            tested.append("second-http-entry-on-same-permit")
        if mode == "redirect":
            connection.sock = OfflineSocket(
                {}, transport, status=302, redirect="https://invalid.example/"
            )
        else:
            connection.sock = OfflineSocket(fake_wire, transport)

    def request():
        return planner._post(PATH, dict(BODY))

    with patch.object(http.client.HTTPSConnection, "connect", connection), limiter.installed():
        if mode == "serial":
            assert request() == fake_wire
            supervisor = copy(planner)
            supervisor.model_role = "SUPERVISOR"
            assert supervisor.supervise(observation, context).recommendation == "CONTINUE"
            refuse(request, budget_code.RequestAdmissionError, "REQUEST_BUDGET_EXHAUSTED")
            tested.extend(("original-planner", "copied-supervision", "third-reservation"))
            assert (
                len(transport) == 2
                and [row["phase"] for row in captures] == ["REQUEST", "RESPONSE"] * 2
            )
        elif mode == "concurrency":
            with ThreadPoolExecutor(max_workers=1) as pool:
                pending = pool.submit(request)
                try:
                    assert entered.wait(5)
                    refuse(request, budget_code.RequestAdmissionError, "REQUEST_ALREADY_IN_FLIGHT")
                finally:
                    release.set()
                assert pending.result(timeout=5) == fake_wire
            assert len(transport) == 1
            tested.append("second-in-flight-request")
        elif mode == "timeout":
            refuse(request, RGBDModelUnavailable)
            assert transport == []
            refuse(
                lambda: http.client.HTTPSConnection(HOST).request(
                    "POST", PATH, json.dumps(BODY).encode()
                ),
                budget_code.RequestAdmissionError,
                "HTTP_REQUEST_NOT_ADMITTED",
            )
            assert request() == fake_wire
            refuse(request, budget_code.RequestAdmissionError, "REQUEST_BUDGET_EXHAUSTED")
            assert len(transport) == 1
            tested.extend(("connect-timeout", "late-unpermitted-request", "timeout-not-refunded"))
        elif mode == "redirect":
            refuse(request, RGBDModelUnavailable)
            assert len(transport) == 1 and state["connects"] == 1
            tested.append("redirect-does-not-open-a-second-connection")
        elif mode == "repeat":
            assert request() == fake_wire and len(transport) == 1
        elif mode == "loss":
            planner.network_injector = NetworkInjector(
                NetworkSchedule(schedule_id="offline-drop", rtt_ms=0, loss_rate=1, seed=11),
                wait=lambda _: None,
            )
            refuse(request, RGBDModelUnavailable)
            assert transport == [] and state["connects"] == 0
            tested.append("original-network-injector-drops-before-http")
        else:
            wrong = copy(planner)
            wrong.base_url = "https://invalid.example"
            refuse(
                lambda: wrong._post(PATH, BODY),
                budget_code.RequestAdmissionError,
                "REQUEST_PROFILE_NOT_ADMITTED",
            )
            refuse(
                lambda: planner._post(PATH, BODY | {"model": "invalid-model"}),
                budget_code.RequestAdmissionError,
                "REQUEST_PROFILE_NOT_ADMITTED",
            )
            refuse(
                lambda: planner._get(PATH),
                budget_code.RequestAdmissionError,
                "OPENER_REQUEST_NOT_ADMITTED",
            )
            refuse(
                lambda: http.client.HTTPSConnection(HOST).send(b"GET / HTTP/1.1"),
                budget_code.RequestAdmissionError,
                "HTTP_SEND_WITHOUT_APPROVED_REQUEST",
            )
            refuse(lambda: socket.getaddrinfo(HOST, 443), PermissionError)
            original = urllib.request.HTTPSHandler.do_open

            def proxy(handler, connection_factory, req, **values):
                def proxied(*args, **kwargs):
                    connection = connection_factory(*args, **kwargs)
                    connection.set_tunnel("invalid.example")
                    return connection

                return original(handler, proxied, req, **values)

            with patch.object(urllib.request.HTTPSHandler, "do_open", proxy):
                refuse(request, budget_code.RequestAdmissionError, "HTTP_REQUEST_NOT_ADMITTED")
            assert transport == [] and state["connects"] == 0
            tested.extend(
                ("endpoint", "model", "get", "direct-send", "non-http-network", "proxy-tunnel")
            )
    result = limiter.report()
    assert 0 < result["max_in_flight"] <= 1 and result["reserved_requests"] <= 2
    assert all(first == f"POST {PATH} HTTP/1.1" for first in transport)
    requests = ledger.requests()
    assert [row["sha256"] for row in captures if row["phase"] == "REQUEST"] == [
        row["request_sha256"] for row in result["permits"]
    ]
    for permit in result["permits"]:
        events = [row for row in checkpoints if row["permit"]["number"] == permit["number"]]
        expected_events = ["RESERVED"]
        if permit["http_request_entered"]:
            expected_events.append("HTTP_REQUEST_ENTERED")
        expected_events.append("SETTLED")
        assert [row["event"] for row in events] == expected_events
        assert events[-1]["permit"] == permit
    return result | {
        "offline_mode": mode,
        "tested": tested,
        "fake_post_count": len(transport),
        "wire_capture_hashes": captures,
        "actual_cloud_posts": 0,
        "ledger_statuses": [record.status for record in requests],
        "checkpoints": checkpoints,
        "guard_sha256": hashlib.sha256(Path(SPEC.origin).read_bytes()).hexdigest(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode",
        choices=("serial", "concurrency", "timeout", "redirect", "repeat", "loss", "invalid"),
    )
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    sys.addaudithook(no_network)
    result = test_case(args.mode)
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    main()
