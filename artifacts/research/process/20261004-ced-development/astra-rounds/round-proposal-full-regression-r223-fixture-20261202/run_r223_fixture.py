"""Reproduce the R223 node reports and replay the complete original shard."""

import hashlib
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
ROOT, ORIGINAL, read, sha, inventory, renderer, replay = (
    COMMON[key]
    for key in ("ROOT", "ORIGINAL", "read", "sha", "inventory", "locked_renderer", "replay")
)
DEST = ORIGINAL.with_name("current-5191-full-regression-r223-fixture-01")
MODULE = "tests/test_local_public_writer_binding_race.py::"


def configure(location, env):
    resources, cases = location / "resources", location / "cases"
    resources.mkdir(mode=0o700)
    cases.mkdir(mode=0o700)
    assert resources.stat().st_ino != cases.stat().st_ino
    env.update(BIGSMALL_R223_RESOURCE_ROOT=str(resources), BIGSMALL_R223_CASE_ROOT=str(cases))


def check_reports(location, expected):
    filenames = {f"{hashlib.sha256(node.encode()).hexdigest()}.json" for node in expected}
    for folder in ("resources", "cases"):
        assert {file.name for file in (location / folder).iterdir()} == filenames
    for filename in filenames:
        resource = read(location / "resources" / filename)
        observed = resource["observations"]
        assert resource["cleanup_errors"] == []
        assert observed["observers_restored"] and observed["assertions_completed"]
        assert observed["exit_exception"] is None
        case = read(location / "cases" / filename)
        assert case["backend"] in ("memory", "sqlite")


def verify_inputs():
    plan = read(HERE / "plan.json")
    for path, digest in plan["input_sha256"].items():
        assert sha(ROOT / path) == digest, path
    assert inventory() == read(ORIGINAL / "manifest.json")["file_inventory"]


def run():
    verify_inputs()
    DEST.mkdir(mode=0o700)
    selected = (ORIGINAL / "standard-04/selectors.txt").read_text().splitlines()
    expected = [node for node in selected if node.startswith(MODULE)]
    assert len(expected) == 9
    with renderer(DEST) as device:
        verify_inputs()
        assert replay(DEST / "standard-04-exact", expected, device, configure) == 0
        check_reports(DEST / "standard-04-exact", expected)
        assert replay(DEST / "standard-04", selected, device, configure) == 0
        check_reports(DEST / "standard-04", expected)
        verify_inputs()


if __name__ == "__main__":
    run()
