"""Record exact pytest node identities and deny nonlocal socket activity."""

import ipaddress
import json
import os
import sys
from pathlib import Path

import pytest


def deny_external_socket(event, args):
    if event in {"socket.connect", "socket.sendto"}:
        address = args[1]
        if isinstance(address, tuple) and not ipaddress.ip_address(address[0]).is_loopback:
            raise PermissionError("current-suite audit allows only loopback and Unix sockets")
    if event == "socket.getaddrinfo":
        name = args[0]
        if name in (None, "", "localhost", "localhost.localdomain"):
            return
        try:
            ipaddress.ip_address(name)
        except ValueError as error:
            raise PermissionError("current-suite audit declines external DNS") from error


sys.addaudithook(deny_external_socket)
PRIVATE = Path(os.environ["BIGSMALL_TEST_AUDIT_DIRECTORY"])


def line(name, row):
    with (PRIVATE / name).open("a") as stream:
        stream.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")


def pytest_collection_finish(session):
    nodes = [item.nodeid for item in session.items]
    actual = session.config.invocation_params.dir
    expected = Path(os.environ["BIGSMALL_TEST_AUDIT_ROOT"])
    if actual.resolve() != expected.resolve():
        pytest.exit("test collection resolved to a different source checkout", returncode=4)
    import cloud_edge_robot_arm

    package = Path(cloud_edge_robot_arm.__file__).resolve()
    if not package.is_relative_to(expected / "src"):
        pytest.exit("editable package import differs from the frozen checkout", returncode=4)
    with (PRIVATE / "collected.json").open("x") as stream:
        json.dump({"package": str(package), "node_ids": nodes}, stream, ensure_ascii=False)
        stream.write("\n")
    selector = os.environ.get("BIGSMALL_TEST_AUDIT_SELECTORS")
    if selector and nodes != Path(selector).read_text().splitlines():
        pytest.exit("actual collection differs from the registered shard", returncode=4)
    for item in session.items:
        item.user_properties.append(("bigsmall_nodeid", item.nodeid))


def pytest_collectreport(report):
    if report.failed:
        line("collection-errors.jsonl", {"nodeid": report.nodeid, "reason": str(report.longrepr)})


def pytest_runtest_logreport(report):
    line(
        "phases.jsonl",
        {
            "nodeid": report.nodeid,
            "phase": report.when,
            "outcome": report.outcome,
            "duration_s": report.duration,
            "xfail_reason": getattr(report, "wasxfail", None),
            "skip_reason": str(report.longrepr[-1])
            if report.skipped and isinstance(report.longrepr, tuple)
            else None,
        },
    )
