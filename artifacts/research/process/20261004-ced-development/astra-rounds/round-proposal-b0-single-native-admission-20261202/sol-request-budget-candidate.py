"""Single-process transport admission for the registered B0 development case."""

from __future__ import annotations

import hashlib
import http.client
import json
import ssl
import sys
import threading
import urllib.request
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from unittest.mock import patch

from cloud_edge_robot_arm.vision.planner import RGBDModelUnavailable, RGBDPlannerAdapter

MODEL = "gpt-6.2-sol"
HOST = "api.openai.com"
BASE_URL = f"https://{HOST}"
PATH = "/v1/chat/completions"
URL = BASE_URL + PATH


class RequestAdmissionError(RGBDModelUnavailable):
    """A local research admission denial with an allowlisted reason code."""


@dataclass
class RequestPermit:
    number: int
    request_sha256: str
    opener_entered: bool = False
    http_request_entered: bool = False
    result: str = "IN_FLIGHT"


class SolRequestBudget:
    """Allow two original planner invocations, with one permit in flight."""

    _installed_in_process = False

    def __init__(self, frozen_generation: dict[str, object], *, record_event=None) -> None:
        self._generation = dict(frozen_generation)
        self._lock = threading.Lock()
        self._local = threading.local()
        self._active = False
        self._created = []
        self._rejections = []
        self._max_in_flight = 0
        self._record_event = record_event

    def _checkpoint(self, event, permit):
        if self._record_event is not None:
            self._record_event({"event": event, "permit": asdict(permit)})

    def report(self) -> dict:
        with self._lock:
            return {
                "reserved_requests": len(self._created),
                "http_request_entries": sum(row.http_request_entered for row in self._created),
                "max_in_flight": self._max_in_flight,
                "permits": [asdict(row) for row in self._created],
                "rejected": list(self._rejections),
            }

    def _reject(self, reason: str):
        with self._lock:
            self._rejections.append(reason)
        raise RequestAdmissionError(reason)

    def _reserve(self, planner, path, body):
        if (
            planner.provider != "openai_compatible"
            or planner.model_name != MODEL
            or planner.base_url != BASE_URL
            or planner.allow_paid is not True
            or path != PATH
            or body.get("model") != MODEL
            or any(body.get(key) != value for key, value in self._generation.items())
        ):
            self._reject("REQUEST_PROFILE_NOT_ADMITTED")
        raw = json.dumps(body).encode()
        with self._lock:
            if self._active:
                failure = "REQUEST_ALREADY_IN_FLIGHT"
            elif len(self._created) >= 2:
                failure = "REQUEST_BUDGET_EXHAUSTED"
            else:
                permit = RequestPermit(len(self._created) + 1, hashlib.sha256(raw).hexdigest())
                self._created.append(permit)
                self._active = True
                self._max_in_flight = 1
                return permit
        self._reject(failure)

    def _post(self, original, planner, path, body):
        permit = self._reserve(planner, path, body)
        self._local.permit = permit
        try:
            self._checkpoint("RESERVED", permit)
            result = original(planner, path, body)
        except BaseException:
            with self._lock:
                permit.result = "PLANNER_RAISED"
            raise
        else:
            with self._lock:
                permit.result = "PLANNER_RETURNED"
            return result
        finally:
            self._local.permit = None
            with self._lock:
                self._active = False
            self._checkpoint("SETTLED", permit)

    def _checked_opener(self, original, opener, request, data=None, timeout=None):
        permit = getattr(self._local, "permit", None)
        if (
            permit is None
            or permit.opener_entered
            or not isinstance(request, urllib.request.Request)
            or request.full_url != URL
            or request.get_method() != "POST"
            or data is not None
            or not isinstance(request.data, bytes)
            or hashlib.sha256(request.data).hexdigest() != permit.request_sha256
        ):
            self._reject("OPENER_REQUEST_NOT_ADMITTED")
        with self._lock:
            permit.opener_entered = True
        return original(opener, request, data, timeout)

    def _checked_request(
        self, original, connection, method, url, body=None, headers=None, *, encode_chunked=False
    ):
        permit = getattr(self._local, "permit", None)
        if (
            permit is None
            or not permit.opener_entered
            or permit.http_request_entered
            or type(connection) is not http.client.HTTPSConnection
            or connection.host != HOST
            or connection.port != 443
            or connection._tunnel_host is not None
            or connection._context.verify_mode != ssl.CERT_REQUIRED
            or not connection._context.check_hostname
            or method != "POST"
            or url != PATH
            or encode_chunked
            or not isinstance(body, bytes)
            or hashlib.sha256(body).hexdigest() != permit.request_sha256
        ):
            self._reject("HTTP_REQUEST_NOT_ADMITTED")
        with self._lock:
            permit.http_request_entered = True
        self._checkpoint("HTTP_REQUEST_ENTERED", permit)
        self._local.sending = True
        self._local.connection = connection
        try:
            return original(
                connection,
                method,
                url,
                body,
                {} if headers is None else headers,
                encode_chunked=encode_chunked,
            )
        finally:
            self._local.sending = False
            self._local.connection = None

    def _checked_send(self, original, connection, data):
        if getattr(self._local, "connection", None) is not connection:
            self._reject("HTTP_SEND_WITHOUT_APPROVED_REQUEST")
        return original(connection, data)

    def _audit_network(self, event, args):
        if event not in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
            return
        if not getattr(self._local, "sending", False):
            self._reject("SOCKET_WITHOUT_APPROVED_HTTP_REQUEST")
        if event == "socket.getaddrinfo" and args[:2] == (HOST, 443):
            return
        if event == "socket.connect":
            address = args[1]
            if isinstance(address, tuple) and len(address) in {2, 4} and address[1] == 443:
                return
        self._reject("SOCKET_ENDPOINT_NOT_ADMITTED")

    @contextmanager
    def installed(self):
        if SolRequestBudget._installed_in_process:
            raise RuntimeError("The B0 request guard is single-use within its dedicated process")
        SolRequestBudget._installed_in_process = True
        original_post = RGBDPlannerAdapter._post
        original_open = urllib.request.OpenerDirector.open
        original_request = http.client.HTTPConnection.request
        original_send = http.client.HTTPConnection.send

        def checked_post(planner, path, body):
            return self._post(original_post, planner, path, body)

        def checked_open(opener, request, data=None, timeout=None):
            return self._checked_opener(original_open, opener, request, data, timeout)

        def checked_request(
            connection, method, url, body=None, headers=None, *, encode_chunked=False
        ):
            return self._checked_request(
                original_request,
                connection,
                method,
                url,
                body,
                headers,
                encode_chunked=encode_chunked,
            )

        def checked_send(connection, data):
            return self._checked_send(original_send, connection, data)

        sys.addaudithook(self._audit_network)
        with (
            patch.object(RGBDPlannerAdapter, "_post", checked_post),
            patch.object(urllib.request.OpenerDirector, "open", checked_open),
            patch.object(http.client.HTTPConnection, "request", checked_request),
            patch.object(http.client.HTTPConnection, "send", checked_send),
        ):
            yield self
