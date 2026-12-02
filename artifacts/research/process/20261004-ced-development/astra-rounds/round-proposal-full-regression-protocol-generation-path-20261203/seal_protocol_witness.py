"""Seal the exact old result paths before starting the fixture in its new mount."""

import hashlib
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
PLAN = json.loads((HERE / "plan.json").read_bytes())
WITNESS = (
    ROOT / "cache/research/proposal-all-tests-sol62-20261130"
    "/current-5191-full-regression-protocol-generation-witness-01"
)
RUNNER = (
    HERE.parent
    / "round-proposal-full-regression-protocol-generation-fixture-20261203/run_protocol_fixture.py"
)
ORIGINAL_RUNNER = WITNESS / "run_protocol_fixture-original.py"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked(path, signature, size=None):
    assert path.is_file() and not any(part.is_symlink() for part in (path, *path.parents)), path
    data = path.read_bytes()
    assert digest(data) == signature, path
    assert size is None or len(data) == size, path
    return data


def assert_mapping(rows, absolute):
    assert len(rows) == len(absolute) == 11
    assert {entry["original"]: entry["sha256"] for entry in rows} == absolute
    assert len({entry["sealed"] for entry in rows}) == 11
    assert all((ROOT / entry["sealed"]).is_relative_to(WITNESS / "files") for entry in rows)


def open_sealed():
    entries = PLAN["witness_map"]
    original = RUNNER.parent / "plan.json"
    pins = json.loads(original.read_bytes())["input_sha256"]
    absolute = {path: pin for path, pin in pins.items() if Path(path).is_absolute()}
    assert_mapping(entries, absolute)
    manifest = json.loads((WITNESS / "complete.json").read_bytes())
    assert manifest == entries
    sealed = {entry["original"]: ROOT / entry["sealed"] for entry in entries}
    for entry in entries:
        checked(ROOT / entry["sealed"], entry["sha256"], entry["bytes"])
    for name, pin in PLAN["input_sha256"].items():
        path = ORIGINAL_RUNNER if ROOT / name == RUNNER else sealed.get(name, ROOT / name)
        checked(path, pin)
    return sealed


def seal():
    files = PLAN["input_sha256"]
    entries = PLAN["witness_map"]
    absolute = {path: pin for path, pin in files.items() if Path(path).is_absolute()}
    assert_mapping(entries, absolute)
    for path, pin in files.items():
        checked(ROOT / path, pin)
    WITNESS.mkdir(mode=0o700)
    sources = [
        (Path(row["original"]), ROOT / row["sealed"], row["sha256"], row["bytes"])
        for row in entries
    ]
    sources.append((RUNNER, ORIGINAL_RUNNER, files[str(RUNNER.relative_to(ROOT))], None))
    for source, target, pin, size in sources:
        payload = checked(source, pin, size)
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with target.open("xb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        assert checked(target, pin, size) == payload
        target.chmod(0o400)
    with (WITNESS / "complete.json").open("x") as manifest:
        json.dump(entries, manifest, indent=2, sort_keys=True)
        manifest.write("\n")
        manifest.flush()
        os.fsync(manifest.fileno())
    assert len(open_sealed()) == 11


if __name__ == "__main__":
    seal()
