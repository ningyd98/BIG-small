"""Measure strict decoding of the terminated memory trial's committed job values."""

import argparse
import builtins
import copy
import json
import os
import shutil
import sqlite3
import sys
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from time import monotonic_ns, thread_time_ns
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
SOURCE = Path(
    "cache/research/proposal-all-tests-sol62-20261130/"
    "closure-memory-supervision-observation-01/basetemp/test_local_new_schema_ignores_0/memory-1"
)
READBACK = HERE.parent / "round-proposal-runtime-closure-memory-final-boundary-20261202"


def write(path, data):
    with path.open("x") as stream:
        json.dump(data, stream, sort_keys=True, indent=2)
        stream.write("\n")


def read(path):
    return json.loads(path.read_bytes())


def digest(raw):
    return sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def no_network(event, _):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
        raise PermissionError("closed memory trial decoding is offline")


def extract(output):
    plan = read(HERE / "plan.json")
    for item in plan["inputs"]:
        path = Path(item["path"])
        assert path.stat().st_size == item["bytes"] and digest(path.read_bytes()) == item["sha256"]
    original = read(READBACK / "readback.public.json")["committed"]
    output.mkdir(mode=0o700)
    path = SOURCE / "runtime.db"
    source_hash = original["source_sha256"][path.name]
    assert digest(path.read_bytes()) == source_hash
    assert not any(Path(f"{path}{suffix}").exists() for suffix in ("-shm", "-wal", "-journal"))
    copied = output / path.name
    shutil.copy2(path, copied)
    assert digest(copied.read_bytes()) == source_hash
    values = {}
    with closing(sqlite3.connect(copied.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        assert db.execute("PRAGMA quick_check").fetchall() == [("ok",)]
        (job,) = db.execute("SELECT job_id,status,attempt FROM simulation_jobs").fetchall()
        job_id, status, attempt = job
        assert [[status, attempt]] == original["job_status_and_attempt"]
        sql = (
            "SELECT rowid,job_id,attempt,lease_id,epoch,phase,row_revision,payload_json "
            "FROM simulation_local_publications_v1 ORDER BY rowid"
        )
        for row, pinned in zip(db.execute(sql), original["publications"], strict=True):
            rowid, parent_job, parent_attempt, lease_id, epoch, phase, revision, raw = row
            updates = json.loads(raw)["complete_updates"]
            assert (parent_job, parent_attempt, phase) == (job_id, attempt, "COMPLETE")
            assert (rowid, revision, len(raw.encode()), sorted(updates)) == (
                pinned["rowid"],
                pinned["revision"],
                pinned["bytes"],
                pinned["labels"],
            )
            for category in ("bootstrap", "supervision"):
                if category in updates:
                    value = updates[category]["value"]
                    assert value["schema_version"] == f"visual.{category}.record.local.v1"
                    identity = value["original_time"]["lease_identity"]
                    assert (
                        identity["job_id"],
                        identity["attempt"],
                        identity["lease_id"],
                        identity["epoch"],
                    ) == (job_id, attempt, lease_id, epoch)
                    values[category] = (value, rowid, digest(raw.encode()))
    assert values["bootstrap"][1] == 6
    assert values["supervision"][1] == 13
    receipts = {}
    for category, (value, rowid, parent_hash) in values.items():
        raw = canonical(value)
        (output / f"{category}.json").write_bytes(raw)
        receipts[category] = {
            "source_job_rowid": rowid,
            "source_parent_sha256": parent_hash,
            "derived_value_sha256": digest(raw),
            "derived_bytes": len(raw),
            "revision": value["payload"]["revision"],
            "source_inventory_sha256": digest(canonical(value["original_time"]["source_hashes"])),
            "lease_identity_sha256": digest(canonical(value["original_time"]["lease_identity"])),
        }
    assert digest(path.read_bytes()) == source_hash and digest(copied.read_bytes()) == source_hash
    write(output / "sources.json", {"database_original_sha256": source_hash, "values": receipts})


def decode(inputs, output, source, manifest, probe):
    from cloud_edge_robot_arm.repositories.event_autonomy import (
        visual_bootstrap,
        visual_supervision,
    )
    from cloud_edge_robot_arm.vision import local_temporal as codec

    expected_sources = read(manifest)
    for module in (visual_bootstrap, visual_supervision, codec):
        imported = Path(module.__file__).resolve()
        name = imported.relative_to(source.resolve()).as_posix()
        assert digest(imported.read_bytes()) == expected_sources[name]
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    values = read(inputs / "sources.json")["values"]
    readers = {
        "bootstrap": visual_bootstrap.VisualBootstrapRecord.from_payload,
        "supervision": visual_supervision.VisualSupervisionRecord.from_payload,
    }
    results = {}
    for category, reader in readers.items():
        path = inputs / f"{category}.json"
        data = path.read_bytes()
        assert digest(data) == values[category]["derived_value_sha256"]
        value = json.loads(data)
        cpu, wall = thread_time_ns(), monotonic_ns()
        record = reader(value)
        measurement = {"wall_ns": monotonic_ns() - wall, "cpu_ns": thread_time_ns() - cpu}
        assert record.to_json().encode() == data
        tampered = copy.deepcopy(value)
        tampered["payload"]["history"].pop()
        try:
            reader(tampered)
        except ValueError as error:
            rejection = {"type": type(error).__name__, "message": str(error)}
        else:
            raise AssertionError("a shortened history was accepted")
        if probe:
            repeated_string_checks = 0

            def count(value, kinds):
                nonlocal repeated_string_checks
                if (
                    sys._getframe(1).f_code is codec._copy.__code__
                    and type(value) is str
                    and kinds == (bool, str)
                ):
                    repeated_string_checks += 1
                return builtins.isinstance(value, kinds)

            with patch.object(codec, "isinstance", count, create=True):
                assert reader(value).to_json().encode() == data
            measurement["redundant_string_checks"] = repeated_string_checks
        results[category] = {
            **measurement,
            "canonical_sha256": digest(record.to_json().encode()),
            "revision": record.revision,
            "shortened_history": rejection,
        }
    write(output, results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--decode-from", type=Path)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--probe", action="store_true")
    args = parser.parse_args()
    sys.addaudithook(no_network)
    if args.decode_from is None:
        extract(args.output)
    else:
        decode(args.decode_from, args.output, args.source, args.manifest, args.probe)
