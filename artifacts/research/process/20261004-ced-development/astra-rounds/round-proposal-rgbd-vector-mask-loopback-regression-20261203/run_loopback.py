"""Re-run the frozen RGB-D test selection inside a verified loopback-only namespace."""

import argparse
import asyncio
import hashlib
import ipaddress
import json
import os
import socket
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130/rgbd-vector-mask-production-01"
AUDIT = HERE.parent / "round-proposal-current-5191-full-regression-20261202"
OBSERVATIONS = "src/cloud_edge_robot_arm/vision/observations.py"


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write("\n")


def restrict_socket(event, args):
    if event in {"socket.bind", "socket.connect", "socket.sendto"}:
        address = args[1]
        if isinstance(address, tuple) and not ipaddress.ip_address(address[0]).is_loopback:
            raise PermissionError("loopback-only test transport")
        if isinstance(address, (str, bytes)) and not Path(
            os.fsdecode(address)
        ).resolve().is_relative_to(os.environ["TMPDIR"]):
            raise PermissionError("test Unix socket is outside the temporary root")
    if event == "socket.getaddrinfo" and args[0] not in (
        None,
        "",
        "localhost",
        "localhost.localdomain",
        "127.0.0.1",
        "::1",
    ):
        raise PermissionError("network namespace test refuses external DNS")


def preflight(parent_namespace):
    namespace = os.readlink("/proc/self/ns/net")
    assert parent_namespace.startswith("net:[") and namespace != parent_namespace
    links = json.loads(subprocess.check_output(["/usr/sbin/ip", "-json", "link", "show"]))
    assert len(links) == 1 and links[0]["ifname"] == "lo" and "UP" in links[0]["flags"]
    for family in ("-4", "-6"):
        args = ["/usr/sbin/ip", "-json", family, "route", "show", "default"]
        assert json.loads(subprocess.check_output(args)) == []
    child = subprocess.check_output(
        [sys.executable, "-c", "import os; print(os.readlink('/proc/self/ns/net'))"], text=True
    ).strip()
    assert child == namespace
    sys.addaudithook(restrict_socket)
    with socket.socket() as server, socket.socket() as client:
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        client.settimeout(2)
        client.connect(server.getsockname())
        connection, _ = server.accept()
        with connection:
            connection.settimeout(2)
            client.sendall(b"GET / HTTP/1.0\r\n\r\n")
            assert connection.recv(128) == b"GET / HTTP/1.0\r\n\r\n"
            connection.sendall(b"HTTP/1.0 204 No Content\r\n\r\n")
            assert client.recv(128) == b"HTTP/1.0 204 No Content\r\n\r\n"
        for name, call in (
            ("bind", lambda: client.bind(("192.0.2.1", 0))),
            ("connect", lambda: client.connect(("192.0.2.1", 3))),
            ("dns", lambda: socket.getaddrinfo("example.invalid", 443)),
            ("host_unix", lambda: sys.audit("socket.connect", client, "/run/systemd/private")),
        ):
            try:
                call()
            except PermissionError:
                continue
            raise AssertionError(f"external {name} was not denied before I/O")
    reader, writer = socket.socketpair()
    with reader, writer:
        reader.settimeout(2)
        writer.sendall(b"x")
        assert reader.recv(1) == b"x"
    assert asyncio.run(asyncio.to_thread(lambda: 42)) == 42
    return {
        "namespace": namespace,
        "parent_namespace": parent_namespace,
        "child_namespace": child,
        "interfaces": ["lo"],
        "loopback_http": True,
        "unix_socketpair": True,
        "asyncio_thread": True,
        "negative_controls": [
            "non_loopback_bind",
            "non_loopback_connect",
            "external_dns",
            "host_unix_path",
        ],
    }


def run_pytest(directory, nodes, modules, scratch, limit):
    directory.mkdir(mode=0o700)
    work = scratch / directory.name
    work.mkdir(mode=0o700)
    expected = directory / "expected-nodeids.txt"
    expected.write_text("\n".join(nodes) + "\n")
    env = os.environ | {
        "PYTHONPATH": str(AUDIT),
        "BIGSMALL_TEST_AUDIT_DIRECTORY": str(directory),
        "BIGSMALL_TEST_AUDIT_ROOT": str(ROOT),
        "BIGSMALL_TEST_AUDIT_SELECTORS": str(expected),
        "TMPDIR": str(scratch),
        "XDG_DATA_HOME": str(work / "xdg-data"),
        "XDG_RUNTIME_DIR": str(work),
        "BIGSMALL_DATA_ROOT": str(work / "datasets"),
        "MODEL_CONTROL_DB": str(work / "model-control.db"),
        "MODEL_CONTROL_SECRET_DIR": str(work / "vault"),
    }
    argv = [
        sys.executable,
        "-B",
        str(Path(__file__)),
        "--pytest",
        "-p",
        "current_suite_audit",
        "-q",
        "-o",
        "junit_family=xunit1",
        "--junitxml",
        str(directory / "junit.xml"),
        "--basetemp",
        str(work / "pytest"),
        *modules,
    ]
    write(
        directory / "start.json",
        {
            "argv": argv,
            "node_count": len(nodes),
            "namespace": os.readlink("/proc/self/ns/net"),
            "python": sys.version.split()[0],
            "observations_sha256": sha(ROOT / OBSERVATIONS),
        },
    )
    with (directory / "stdout").open("xb") as out, (directory / "stderr").open("xb") as err:
        result = subprocess.run(
            ["/usr/bin/timeout", "--kill-after=15s", f"{limit}s", *argv],
            env=env,
            stdout=out,
            stderr=err,
            check=False,
        )
    write(directory / "terminal.json", {"exit": result.returncode})
    return result.returncode


def main():
    if sys.argv[1:2] == ["--pytest"]:
        sys.addaudithook(restrict_socket)
        import pytest

        return pytest.main(sys.argv[2:])
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent-namespace", required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    assert (
        Path.cwd() == ROOT and args.scratch.is_relative_to(Path("/tmp")) and args.scratch.is_dir()
    )
    assert os.environ["BIGSMALL_VLM_ALLOW_PAID_CALL"] == "false"
    assert os.environ["MUJOCO_GL"] == "egl" and os.environ["LIBGL_ALWAYS_SOFTWARE"] == "1"
    plan = json.loads((HERE / "plan.json").read_bytes())
    for name, expected in plan["inputs_sha256"].items():
        assert sha(ROOT / name) == expected, name
    registered = subprocess.check_output(["git", "show", f"{plan['head']}:{OBSERVATIONS}"])
    assert hashlib.sha256(registered).hexdigest() == sha(ROOT / OBSERVATIONS)
    rows = (CACHE / "extended-collected.stdout").read_text().splitlines()
    modules = plan["ordered_modules"]
    nodes = [row for row in rows if row.partition("::")[0] in modules]
    assert (
        hashlib.sha256(("\n".join(nodes) + "\n").encode()).hexdigest()
        == plan["ordered_nodes_sha256"]
    )
    args.out.mkdir(mode=0o700)
    write(args.out / "preflight.json", preflight(args.parent_namespace))
    exact = [nodes[20], nodes[22]]
    result = run_pytest(args.out / "exact", exact, exact, args.scratch, 45)
    if result:
        return result
    return run_pytest(args.out / "all", nodes, modules, args.scratch, 300)


if __name__ == "__main__":
    raise SystemExit(main())
