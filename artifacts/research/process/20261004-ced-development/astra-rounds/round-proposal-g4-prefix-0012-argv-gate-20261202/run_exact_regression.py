"""Replay exactly the reviewed G4 test selection with fresh output paths."""

import hashlib
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
PREVIOUS = CACHE / "g4-canonical-prefix-0011-01/regression-exact120-01"
OUTPUT = CACHE / "g4-canonical-prefix-0012-01"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    with path.open("x") as stream:
        json.dump(data, stream, sort_keys=True, indent=2)
        stream.write("\n")


def validate(original, updated, path, outputs):
    assert len(original) == len(updated) == 133
    assert {i for i, entry in enumerate(updated) if entry != original[i]} == outputs.keys()
    assert len(set(updated[13:])) == 120
    for index, filename in outputs.items():
        value = Path(updated[index])
        assert value == path / filename and value == value.resolve() and not os.path.lexists(value)


def identities(path):
    items = list(ElementTree.parse(path).iter("testcase"))
    assert len(items) == 120
    assert not any(
        any(child.tag in {"failure", "error", "skipped"} for child in item) for item in items
    )
    keys = [(item.get("classname"), item.get("name")) for item in items]
    assert len(set(keys)) == 120
    return Counter(keys)


def main():
    plan = read(HERE / "plan.json")
    assert all(digest(ROOT / name) == expected for name, expected in plan["input_sha256"].items())
    original = read(PREVIOUS / "argv.json")
    selectors = read(OUTPUT / "selected.json")["selectors"]
    assert selectors == original[13:]
    assert Path.cwd() == Path(original[4]) and Path(sys.executable) == Path(original[0])
    output_fields = {7: "regression-origin.json", 10: "regression-tmp", 12: "regression.xml"}
    updates = original.copy()
    for index, filename in output_fields.items():
        updates[index] = str(OUTPUT / filename)
    validate(original, updates, OUTPUT, output_fields)
    for index, wrong in (
        (7, original[7]),
        (6, "bad digest"),
        (13, updates[14]),
        (12, str(PREVIOUS / "other.xml")),
    ):
        modified = updates.copy()
        modified[index] = wrong
        try:
            validate(original, modified, OUTPUT, output_fields)
        except AssertionError:
            continue
        raise AssertionError(f"incompatible replay array at index {index} accepted")
    validate(original, updates, OUTPUT, output_fields)
    write(OUTPUT / "regression-argv.json", updates)
    with (
        (OUTPUT / "regression.stdout").open("xb") as out,
        (OUTPUT / "regression.stderr").open("xb") as err,
    ):
        status = subprocess.run(updates, stdout=out, stderr=err, check=False).returncode
    with (OUTPUT / "regression.exit").open("x") as sink:
        sink.write(f"{status}\n")
    if status:
        return status
    assert identities(OUTPUT / "regression.xml") == identities(PREVIOUS / "regression.xml")
    old_origin, new_origin = (read(path / "regression-origin.json") for path in (PREVIOUS, OUTPUT))
    assert old_origin == new_origin
    write(
        OUTPUT / "regression-review.json",
        {
            "verified_passed": 120,
            "changed_argument_indices": sorted(output_fields),
            "negative_argument_controls": 4,
            "junit_sha256": digest(OUTPUT / "regression.xml"),
            "origin_sha256": digest(OUTPUT / "regression-origin.json"),
        },
    )
    print((OUTPUT / "regression.stdout").read_text().splitlines()[-1])
    return 0


if __name__ == "__main__":
    sys.exit(main())
