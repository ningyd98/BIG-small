"""Check strict-copy dispatch and time the existing public SQLite readers."""

import argparse
import builtins
import importlib.util
import os
import shutil
import sys
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "round-proposal-runtime-closure-archived-reader-provenance-rerun-20261202"
spec = importlib.util.spec_from_file_location("archived_utc_pair", PRIOR / "read_archived_pair.py")
assert spec is not None and spec.loader is not None
pair = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pair)
archive = pair.archive


def verify_plan():
    for entry in archive.read(HERE / "plan.json")["inputs"]:
        path = Path(entry["path"])
        assert (
            path.stat().st_size == entry["bytes"] and archive.file_digest(path) == entry["sha256"]
        ), path


def structure(output, candidate):
    from cloud_edge_robot_arm.repositories.event_autonomy.visual_supervision import (
        VisualSupervisionRecord,
    )
    from cloud_edge_robot_arm.vision import local_temporal as codec

    pinned = archive.read(HERE / "codec-shape.public.json")["archived_cases"]["S3"]
    source = archive.OUTPUT / "supervision-3.json"
    raw = source.read_bytes()
    assert archive.sha(raw) == pinned["actual_source_sha256"]
    payload = archive.read(source)
    counts = {"redundant_string_checks": 0, "other_copy_checks": 0}

    def observe(value, classes):
        if sys._getframe(1).f_code is codec._copy.__code__:
            if type(value) is str and classes == (bool, str):
                counts["redundant_string_checks"] += 1
            else:
                counts["other_copy_checks"] += 1
        return builtins.isinstance(value, classes)

    with patch.object(codec, "isinstance", observe, create=True):
        record = VisualSupervisionRecord.from_payload(payload)
    canonical = codec._canonical(payload)
    assert record.to_json() == canonical
    assert counts["other_copy_checks"] > 0
    archive.write(
        output / "structure.json", dict(counts, output_sha256=archive.sha(canonical.encode()))
    )
    assert counts["redundant_string_checks"] == 0, {"candidate": candidate, **counts}


def measure(output, root, manifest):
    prior_run = archive.CACHE / "closure-archived-reader-pair-02"
    originals = archive.read(prior_run / "terminal.json")["database_original_sha256"]
    working = output / "working-copy"
    working.mkdir()
    for name, digest in originals.items():
        assert name in archive.DATABASE_FILES
        source = archive.SOURCE / name
        assert archive.file_digest(source) == digest
        shutil.copy2(source, working / name)
        assert archive.file_digest(working / name) == digest
    captured, receipts = pair.validate_archive(working, originals)
    pair.measure(working, captured, receipts, output)
    for name in (
        "bootstrap-1.json",
        "bootstrap-2.json",
        "supervision-1.json",
        "supervision-2.json",
    ):
        previous = archive.read(prior_run / name)
        observed = archive.read(output / name)
        assert {k: v for k, v in observed.items() if k not in {"cpu_ns", "wall_ns"}} == {
            k: v for k, v in previous.items() if k not in {"cpu_ns", "wall_ns"}
        }, name
    assert all(archive.file_digest(archive.SOURCE / name) == val for name, val in originals.items())
    archive.write(
        output / "terminal.json",
        {
            "completed_reads": 4,
            "verified_receipts": len(receipts),
            "input_databases_sha256": originals,
            "verified_imports": archive.package_provenance(root, manifest),
        },
    )


def main(args):
    sys.addaudithook(archive.prohibit_network)
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    verify_plan()
    args.output.mkdir(mode=0o700)
    root = args.root.resolve()
    manifest = archive.read(args.manifest)
    if args.structure:
        from cloud_edge_robot_arm.vision import local_temporal as codec

        loc = Path(codec.__file__).resolve()
        assert archive.file_digest(loc) == manifest[loc.relative_to(root).as_posix()]
        structure(args.output, args.candidate)
    else:
        measure(args.output, root, manifest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("root", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--structure", action="store_true")
    parser.add_argument("--candidate", action="store_true")
    main(parser.parse_args())
