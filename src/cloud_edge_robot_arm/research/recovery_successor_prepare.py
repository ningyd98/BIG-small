"""Read-only v4 registration on the consumed v3/v2/v1 recovery ledger."""

import os
from pathlib import Path

from cloud_edge_robot_arm.research import protocol_generation as gen

VERSION = "ced.recovery-generation.v4"


def _sources():
    paths = gen._source_pins(v3=True)
    for name in ("recovery_successor_prepare.py", "native_action_timing.py"):
        path = "src/cloud_edge_robot_arm/research/" + name
        paths[path] = gen._hash(gen.REPOSITORY / path)
    return paths


def _archive(sources):
    tests = (*gen._archived_tests(True), "tests/test_recovery_successor_prepare.py")
    return sources | {name: gen._hash(gen.REPOSITORY / name) for name in tests}


def _snapshot(predecessor, prior):
    origin = gen._v3_origin(predecessor, prior)
    ledger = origin / "allocations"
    if (
        prior["allocation_directory"] != str(ledger.resolve())
        or prior["environment"] != gen._environment()
    ):
        raise ValueError("v3 ledger or execution environment changed")
    gen._payloads_match(origin, prior)
    pools = gen._read(origin / "pools.json")
    gen._verify_frozen_pool_source(prior, pools)
    gen._pool_check(pools, set(pools["_evidence"]["excluded_groups"]))
    if not gen._topology_complete(
        {k: v for k, v in pools.items() if not k.startswith("_")}, "ced.research.v2"
    ):
        raise ValueError("v3 recovery pool incomplete")
    history = gen._read(origin / "history.json")
    if not history["complete"] or not prior["history_complete"]:
        raise ValueError("v3 history incomplete")
    for item in history["entries"]:
        path = Path(item["path"])
        gen._plain_path(path)
        if gen._hash(path) != item["sha256"]:
            raise ValueError("v3 historical source drift")
    ancestors = [
        prior["origin_protocol_hash"],
        prior["predecessor_protocol_hash"],
        gen.content_digest(prior),
    ]
    records = gen._allocation_records(ledger, pools, set(ancestors), verify_results=True)
    evidence = {}
    roots = []
    for group, attempts in records.items():
        for ordinal, item in attempts.items():
            allocation = ledger / f"{group}-attempt-{ordinal}.json"
            evidence[str(allocation)] = gen._hash(allocation)
            folder = Path(item["record"]["output"])
            if not folder.is_dir():
                continue
            roots.append(str(folder))
            members = {}
            for path in sorted(folder.rglob("*")):
                gen._plain_path(path)
                if path.is_file():
                    members[str(path.relative_to(folder))] = gen._hash(path)
                    evidence[str(path)] = members[str(path.relative_to(folder))]
            result = item["result"]
            if result is not None and item["record"]["protocol_hash"] == ancestors[-1]:
                members.pop("result.json")
                if result.get("payload_hashes") != members or result.get("retained_bytes") != sum(
                    (folder / k).stat().st_size for k in members
                ):
                    raise ValueError("v3 result original payloads or lengths differ")
    if not prior["predecessor_evidence_hashes"].items() <= evidence.items() or not set(
        prior["predecessor_evidence_roots"]
    ) <= set(roots):
        raise ValueError("v3 inherited evidence lost")
    return origin, ancestors, evidence, sorted(roots), len(records)


def _binding(predecessor, prior, output, snapshot):
    origin, ancestors, evidence, roots, _ = snapshot
    sources = _sources()
    return prior | {
        "schema_version": VERSION,
        "execution_enabled": False,
        "protocol_directory": str(output.resolve()),
        "predecessor_directory": str(predecessor.resolve()),
        "predecessor_protocol_hash": gen.content_digest(prior),
        "predecessor_manifest_sha256": gen._hash(predecessor / "generation.json"),
        "predecessor_archive_sha256": gen._hash(predecessor / "generation.json"),
        "allocation_directory": str(origin / "allocations"),
        "reviewed_ancestor_hashes": ancestors,
        "predecessor_evidence_hashes": evidence,
        "predecessor_evidence_roots": roots,
        "source_hashes": sources,
        "source_archive_hashes": _archive(sources),
    }


def verify(protocol, header):
    predecessor = Path(header["predecessor_directory"])
    gen._plain_path(predecessor / "generation.json")
    prior = gen._read(predecessor / "generation.json")
    if prior["schema_version"] != "ced.recovery-generation.v3" or prior[
        "protocol_directory"
    ] != str(predecessor.resolve()):
        raise ValueError("only deployed v3 may parent this generation")
    snapshot = _snapshot(predecessor, prior)
    expected = _binding(predecessor, prior, protocol, snapshot)
    if gen.canonical_json(expected) != gen.canonical_json(header):
        raise ValueError("prepare-only ancestry, live ledger or sources changed")
    copied = protocol / "predecessor-generation.json"
    gen._plain_path(copied)
    if gen._hash(copied) != header["predecessor_archive_sha256"]:
        raise ValueError("v3 predecessor archive changed")
    archive = protocol / "source-archive"
    gen._plain_path(archive)
    actual = {}
    for path in archive.rglob("*"):
        gen._plain_path(path)
        if path.is_file():
            actual[str(path.relative_to(archive))] = gen._hash(path)
    if actual != header["source_archive_hashes"]:
        raise ValueError("new source archive differs")
    return snapshot[0]


def _copy(source, target):
    with target.open("xb") as stream:
        stream.write(source.read_bytes())
        stream.flush()
        os.fsync(stream.fileno())


def prepare(predecessor, output, expected_hash):
    gen._plain_path(output)
    prior = gen._read(predecessor / "generation.json")
    if (
        prior["protocol_directory"] != str(predecessor.resolve())
        or gen.content_digest(prior) != expected_hash
    ):
        raise ValueError("reviewed v3 predecessor identity mismatch")
    snapshot = _snapshot(predecessor, prior)
    protected = [
        snapshot[0],
        predecessor,
        Path(prior["predecessor_directory"]),
        *map(Path, snapshot[3]),
    ]
    allocations = snapshot[0] / "allocations"
    for allocation in allocations.glob("*.json"):
        protected.append(Path(gen._read(allocation)["output"]))
    if any(output.resolve().is_relative_to(path.resolve()) for path in protected):
        raise ValueError("successor cannot be created inside an original")
    header = _binding(predecessor, prior, output, snapshot)
    gen._fresh(output)
    _copy(predecessor / "generation.json", output / "predecessor-generation.json")
    for name in header["source_archive_hashes"]:
        path = output / "source-archive" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        _copy(gen.REPOSITORY / name, path)
    verify(output, header)
    gen._write(output / "generation.json", header)
    gen._generation_inputs(output)
    return {
        "status": "READY_FOR_REVIEW",
        "protocol_hash": gen.content_digest(header),
        "predecessor_protocol_hash": expected_hash,
        "attempted": snapshot[-1],
        "unattempted": 200 - snapshot[-1],
        "denominator": 200,
        "actual_calls": 0,
        "execution_enabled": False,
        "g4_measured": False,
    }
