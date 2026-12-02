"""Audit the two launch-time imports without starting either G4 entry point."""

import hashlib
import json
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
ROUNDS = HERE.parent
BATCH = ROUNDS / "round-proposal-g4-canonical-batch-0008-20261202"
PREVIOUS = ROUNDS / "round-proposal-g4-canonical-offline-batch-20261202"
RESUME = ROUNDS / "round-proposal-g4-canonical-offline-resume-20261202"
NEW = ROUNDS / "round-proposal-g4-canonical-prefix-0011-20261202"
COMMON = {"batch_gate": PREVIOUS, "run_batch": PREVIOUS, "batch_permit": BATCH}
EXPECTED = {"run_permitted_batch": COMMON | {"run_resume": RESUME}, "read_permitted_trial": COMMON}
CACHE = ROOT / "cache/research/proposal-all-tests-sol62-20261130"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_modules(expected, actual, pins):
    for name, directory in expected.items():
        path = actual[name]
        assert path == directory / f"{name}.py"
        assert sha(path) == pins[str(path.relative_to(ROOT))]


def refused(operation):
    try:
        operation()
    except (AssertionError, KeyError, ValueError):
        return
    raise AssertionError("invalid dependency or permit was accepted")


def main(entry):
    assert sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
    assert Path(sys.executable) == ROOT / ".venv/bin/python"
    plan = json.loads((HERE / "plan.json").read_bytes())
    pins = plan["input_sha256"]
    assert all(sha(ROOT / name) == digest for name, digest in pins.items())
    path = BATCH / f"{entry}.py"
    one_prefix = NEW / "plan.json"
    expected = EXPECTED[entry]
    assert all(name not in sys.modules for name in expected)
    assert all((Path.cwd() / f"{name}.py").is_file() for name in EXPECTED["run_permitted_batch"])
    runpy.run_path(str(path), run_name="isolated_import_probe")
    actual = {name: Path(sys.modules[name].__file__) for name in expected}
    verify_modules(expected, actual, pins)
    resume_loaded = "run_resume" in sys.modules
    assert resume_loaded == (entry == "run_permitted_batch")
    missing = {name: file for name, file in actual.items() if name != "batch_gate"}
    refused(lambda: verify_modules(expected, missing, pins))
    wrong = actual | {"batch_gate": Path.cwd() / "batch_gate.py"}
    refused(lambda: verify_modules(expected, wrong, pins))
    if not resume_loaded:
        refused(lambda: verify_modules(EXPECTED["run_permitted_batch"], actual, pins))
    permit = sys.modules["batch_permit"]
    digest = pins[str(one_prefix.relative_to(ROOT))]
    old = permit.load_permit(permit.BATCH_PLAN, permit.BATCH_SHA256, permit.AUTHORITY)
    new = permit.load_permit(one_prefix, digest, permit.AUTHORITY)
    assert old["first_batch"][0]["id"] == "recovery-0008"
    assert new["first_batch"][0]["id"] == "recovery-0011"
    assert (
        permit.admissible_output(permit.BATCH_PLAN) == CACHE / "g4-canonical-offline-batch-0008-01"
    )
    assert permit.admissible_output(one_prefix) == CACHE / "g4-canonical-prefix-0011-01"
    refused(lambda: permit.load_permit(one_prefix, permit.BATCH_SHA256, permit.AUTHORITY))
    assert all(sha(ROOT / name) == digest for name, digest in pins.items())
    print(
        json.dumps(
            {
                "entry": entry,
                "entry_sha256": sha(path),
                "isolated": True,
                "python": sys.executable,
                "run_resume_loaded": resume_loaded,
                "modules": {
                    name: {"path": str(file.relative_to(ROOT)), "sha256": sha(file)}
                    for name, file in actual.items()
                },
                "negative_controls": 3 if resume_loaded else 4,
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main(sys.argv[1])
