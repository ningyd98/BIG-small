"""Reuse the passing R319 exact run after validating its physical pytest directory."""

import argparse
import os
import runpy
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "round-proposal-full-regression-r319-t2-fixture-20261203"
RUNNER = runpy.run_path(str(SOURCE / "run_r319_fixture.py"))
ROOT, ORIGINAL, read, write, sha, renderer, replay = (
    RUNNER[key] for key in ("ROOT", "ORIGINAL", "read", "write", "sha", "renderer", "replay")
)
OLD = RUNNER["DEST"] / "standard-25-exact"
COMMAND = RUNNER["COMMAND"]
PLAN = read(HERE / "plan.json")
R319 = RUNNER["PLAN"]
WITNESS = ORIGINAL.with_name("current-5191-full-regression-fixture-path-alias-01")
PREFIX = "test_real_session_constructor_"
ARTIFACT = Path("session-init-case.json")


def numbered_case(temp, namespace_base, prefix, relative):
    assert temp == temp.resolve(strict=True) and not relative.is_absolute()
    assert ".." not in relative.parts
    named = [child for child in temp.iterdir() if child.name.startswith(prefix)]
    aliases = [child for child in named if child.is_symlink()]
    physical = [child for child in named if not child.is_symlink()]
    [directory] = physical
    assert directory.is_dir() and directory.name.removeprefix(prefix).isdecimal()
    assert len(aliases) <= 1 and all(
        alias.name == f"{prefix}current"
        and Path(os.readlink(alias)) == namespace_base / directory.name
        for alias in aliases
    )
    source = directory / relative
    for path in (source, *source.parents):
        if path == directory:
            break
        assert not path.is_symlink()
    assert source == source.resolve(strict=True) and source.is_file()
    return source, {alias.name: os.readlink(alias) for alias in aliases}


def check_paths():
    with tempfile.TemporaryDirectory(dir=WITNESS) as base_path:
        base = Path(base_path)
        physical = base / (PREFIX + "0")
        physical.mkdir()
        evidence = physical / ARTIFACT
        evidence.write_bytes(b"opaque fixture")
        (base / (PREFIX + "current")).symlink_to(physical)
        assert numbered_case(base, base, PREFIX, ARTIFACT)[0] == evidence
        cases = (base / "empty", base / "escape", base)
        for path in cases[:2]:
            path.mkdir()
        bad = cases[1] / (PREFIX + "0")
        bad.mkdir()
        (bad / ARTIFACT).symlink_to(evidence)
        extra = base / (PREFIX + "1")
        extra.mkdir()
        (extra / ARTIFACT).write_bytes(evidence.read_bytes())
        for path in cases:
            try:
                numbered_case(path, path, PREFIX, ARTIFACT)
            except (AssertionError, ValueError):
                continue
            raise AssertionError(f"accepted invalid exact directory set: {path.name}")


def readback(location, path, output, aliases):
    sidecar = location / "r319" / R319["sidecar_name"]
    packet, evidence = read(path), read(sidecar)
    assert read(location / "terminal.json")["exit"] == 0
    assert packet["round"] == "R319" and packet["polls_requested"] == 1
    assert len(packet["checks"]) == 2 and set(packet["checks"].values()) == {True}
    assert packet["constructor_restored"] and packet["hooks_restored"]
    assert packet["test_exit_exception"] is None and packet["final_resource_evidence"] == evidence
    assert evidence["nodeid"] == R319["exact_node"] and evidence["command_id"] == COMMAND
    [poll] = evidence["worker_lifecycles"]
    assert poll["returned_normally"] and poll["return_value"] is True and poll["exception"] is None
    [session] = [row for row in evidence["resources"] if row["kind"] == "lease_session"]
    assert session["initialized"] and session["constructor_outcome"] == "RETURNED"
    assert not evidence["cleanup_errors"] and all(
        row["cleanup_observed"] for row in evidence["resources"]
    )
    cleaned = packet["after_cleanup_session"]
    assert cleaned["closed"] and not (cleaned["broker_alive"] or cleaned["heartbeat_alive"])
    assert (
        evidence["observations"]["method_restoration"]
        and evidence["observations"]["observers_restored"]
    )
    write(
        output,
        {
            "passing_node": R319["exact_node"],
            "recognized_link_aliases": aliases,
            "case_sha256": sha(path),
            "sidecar_sha256": sha(sidecar),
            "junit_sha256": sha(location / "junit.xml"),
        },
    )


def basetemp(location):
    argv = read(location / "start.json")["argv"]
    return Path(argv[argv.index("--basetemp") + 1])


def verify_inputs():
    for path, pin in PLAN["input_sha256"].items():
        assert sha(ROOT / path) == pin, path
    RUNNER["verify_inputs"]()


def seal_and_verify_exact():
    verify_inputs()
    WITNESS.mkdir(mode=0o700)
    check_paths()
    namespace_base = basetemp(OLD)
    mount = Path(
        (WITNESS.parent / "current-5191-full-regression-fixtures-queue-01/r319.mount")
        .read_text()
        .strip()
    )
    temp = mount / namespace_base.relative_to("/tmp")
    source, aliases = numbered_case(temp, namespace_base, PREFIX, ARTIFACT)
    host_record = PLAN["r319_host_witness"]
    assert source == Path(host_record["packet_path"])
    assert source.stat().st_size == host_record["packet_bytes"]
    assert sha(source) == host_record["packet_sha256"]
    saved = WITNESS / "r319-exact-packet.json"
    with saved.open("xb") as stream:
        stream.write(source.read_bytes())
        stream.flush()
        os.fsync(stream.fileno())
    assert sha(saved) == sha(source)
    saved.chmod(0o400)
    [test] = ET.parse(OLD / "junit.xml").findall(".//testcase")
    assert test.attrib["name"] == R319["exact_node"].split("::")[-1]
    assert not test.findall("failure") and not test.findall("error") and not test.findall("skipped")
    assert read(OLD / "collected.json")["node_ids"] == [R319["exact_node"]]
    readback(OLD, saved, WITNESS / "r319-exact-readback.json", aliases)


def run_standard():
    verify_inputs()
    saved = WITNESS / "r319-exact-packet.json"
    assert sha(saved) == read(WITNESS / "r319-exact-readback.json")["case_sha256"]
    lane = WITNESS / "standard-25"
    nodes = (ORIGINAL / "standard-25/selectors.txt").read_text().splitlines()
    assert len(nodes) == 166 and R319["exact_node"] in nodes
    with renderer(WITNESS) as device:
        assert replay(lane, nodes, device, RUNNER["configure"]) == 0
        base = basetemp(lane)
        packet, aliases = numbered_case(base, base, PREFIX, ARTIFACT)
        readback(lane, packet, lane / "verified-r319.json", aliases)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stage", choices=("verify-exact", "complete-shard"))
    args = cli.parse_args()
    if args.stage == "verify-exact":
        seal_and_verify_exact()
    else:
        run_standard()
