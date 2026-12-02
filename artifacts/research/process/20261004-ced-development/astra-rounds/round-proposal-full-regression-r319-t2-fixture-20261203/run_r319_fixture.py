"""Provide the registered test-only sidecar sink for the real R319 CPU poll."""

import argparse
import hashlib
import os
import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
COMMON = runpy.run_path(
    str(
        HERE.parent
        / "round-proposal-full-regression-historical-fixtures-20261202"
        / "run_historical_fixtures.py"
    )
)
ROOT, ORIGINAL, read, write, sha, inventory, renderer, replay = (
    COMMON[key]
    for key in (
        "ROOT",
        "ORIGINAL",
        "read",
        "write",
        "sha",
        "inventory",
        "locked_renderer",
        "replay",
    )
)
DEST = ORIGINAL.with_name("current-5191-full-regression-r319-t2-fixture-01")
WITNESS = ORIGINAL.with_name("current-5191-full-regression-r319-t2-witness-01")
PLAN = read(HERE / "plan.json")
COMMAND = "session_init_green"


def seal():
    original = PLAN["host_original_packet"]
    path = Path(original["path"])
    assert path.is_file() and not any(parent.is_symlink() for parent in (path, *path.parents))
    raw = path.read_bytes()
    assert len(raw) == original["bytes"] and hashlib.sha256(raw).hexdigest() == original["sha256"]
    WITNESS.mkdir(mode=0o700)
    target = WITNESS / "session-init-case.json"
    with target.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    assert target.read_bytes() == raw
    target.chmod(0o400)


def verify_inputs():
    assert COMMON["OFFLINE"]["RUNNER"]["git"]("rev-parse", "HEAD").decode().strip() == PLAN["head"]
    for relative, pin in PLAN["input_sha256"].items():
        assert sha(ROOT / relative) == pin, relative
    assert inventory() == read(ORIGINAL / "manifest.json")["file_inventory"]
    source = WITNESS / "session-init-case.json"
    assert source.stat().st_size == PLAN["host_original_packet"]["bytes"]
    assert sha(source) == PLAN["host_original_packet"]["sha256"]


def configure(location, env):
    sink = location / "r319"
    sink.mkdir(mode=0o700)
    env.update(BIGSMALL_R158_COMMAND=COMMAND, BIGSMALL_R158_T2_RESOURCE_DIR=str(sink))


def inspect(location):
    argv = read(location / "start.json")["argv"]
    temp = Path(argv[argv.index("--basetemp") + 1])
    [candidate] = temp.glob("test_real_session_constructor_*/session-init-case.json")
    sidecar = location / "r319" / PLAN["sidecar_name"]
    packet, resource = read(candidate), read(sidecar)
    assert packet["round"] == "R319" and packet["polls_requested"] == 1
    assert set(packet["checks"].values()) == {True} and len(packet["checks"]) == 2
    assert packet["constructor_restored"] and packet["hooks_restored"]
    assert packet["test_exit_exception"] is None and packet["final_resource_evidence"] == resource
    assert resource["nodeid"] == PLAN["exact_node"] and resource["command_id"] == COMMAND
    [poll] = resource["worker_lifecycles"]
    assert poll["returned_normally"] and poll["return_value"] is True and poll["exception"] is None
    [session] = [row for row in resource["resources"] if row["kind"] == "lease_session"]
    assert session["initialized"] and session["constructor_outcome"] == "RETURNED"
    assert not resource["cleanup_errors"] and all(
        row["cleanup_observed"] for row in resource["resources"]
    )
    cleaned = packet["after_cleanup_session"]
    assert cleaned["closed"] and not (cleaned["broker_alive"] or cleaned["heartbeat_alive"])
    assert (
        resource["observations"]["method_restoration"]
        and resource["observations"]["observers_restored"]
    )
    write(
        location / "verified-r319.json",
        {
            "passing_node": PLAN["exact_node"],
            "case_sha256": sha(candidate),
            "sidecar_sha256": sha(sidecar),
        },
    )


def run():
    verify_inputs()
    DEST.mkdir(mode=0o700)
    selected = (ORIGINAL / "standard-25/selectors.txt").read_text().splitlines()
    assert len(selected) == 166 and PLAN["exact_node"] in selected
    with renderer(DEST) as device:
        verify_inputs()
        for label, nodes in (
            ("standard-25-exact", [PLAN["exact_node"]]),
            ("standard-25", selected),
        ):
            assert replay(DEST / label, nodes, device, configure) == 0
            inspect(DEST / label)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seal-original", action="store_true")
    args = parser.parse_args()
    if args.seal_original:
        seal()
    else:
        run()
