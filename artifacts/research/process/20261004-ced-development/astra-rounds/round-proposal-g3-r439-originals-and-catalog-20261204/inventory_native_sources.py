"""Find original v3 transports and independently verify available payload pointers."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / ".git").exists())
PREFIXES = ("cache/research", "artifacts/research")
RAW_NAMES = ("raw-artifacts.json", "raw-envelope.json", "raw-records.json")


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    assert path.is_file() and path.resolve(strict=True) == path
    return json.loads(path.read_bytes())


def fixture(path):
    return any(part in {"fixtures", "fixture", "tests"}
               or part.startswith(("pytest", "test_")) for part in path.parts)


def main():
    out = Path(sys.argv[1])
    process = subprocess.run(
        ["rg", "--files", "--hidden", "--no-ignore", "-0", *PREFIXES,
         *(arg for name in RAW_NAMES for arg in ("-g", name))],
        cwd=ROOT, capture_output=True, check=True,
    )
    matches = [Path(name.decode()) for name in process.stdout.split(b"\0") if name]
    groups = {}
    dropped = set()
    for path in matches:
        if fixture(path):
            dropped.add(path.parent)
            continue
        groups.setdefault(path.parent, set()).add(path.name)
    reports = []
    for parent, files in sorted(groups.items()):
        directory = ROOT / parent
        has_pair = {"raw-envelope.json", "raw-records.json"} <= files
        assert not has_pair, f"complete candidate requires independent owner adjudication: {parent}"
        item = {"root": parent.as_posix(), "visible_record_names": sorted(files),
                "complete_transport": has_pair, "published_application_calibration": False}
        if "raw-artifacts.json" in files:
            report = read(directory / "raw-artifacts.json")
            ledger = read(directory / "allocation-ledger.json")
            for name, expected in report["file_hashes"].items():
                path = (directory / name).resolve(strict=True)
                assert path.is_relative_to(directory) and path == directory / name
                assert sha(path) == expected
            item.update(
                source_consistency=report["source_consistency"], source_binding=ledger["source_binding"],
                acquisitions=report["allocated_acquisitions"], actions=report["allocated_actions"],
                verified_payload_files=len(report["file_hashes"]),
                report_sha256=sha(directory / "raw-artifacts.json"),
            )
        reports.append(item)
    index = ROOT / "configs/research/native_calibration_sources.json"
    result = {
        "checked_roots": list(PREFIXES),
        "excluded_fixture_roots": len(dropped),
        "source_roots": reports,
        "transport_pairs": 0, "application_calibration_index_present": index.is_file(),
        "catalog_publications": 0, "physical_calls": 0, "new_model_requests": 0,
    }
    with out.open("x") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    main()
