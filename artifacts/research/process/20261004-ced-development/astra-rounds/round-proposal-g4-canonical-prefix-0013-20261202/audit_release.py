"""Cold-import both canonical entries and bind their four release era inputs."""

import hashlib
import json
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROUNDS = HERE.parent
AUDIT = runpy.run_path(
    str(ROUNDS / "round-proposal-g4-prefix-entry-import-probe-20261202/check_imports.py")
)
ROOT, CACHE, BATCH = (AUDIT[name] for name in ("ROOT", "CACHE", "BATCH"))
RELEASE_SHA = "b946ace039b2eb141212ecc381c62aeaa40145cccf458d14084892d620dff48f"
REGISTRY_SHA = "26a2d6f7734fa4d1fc0838eb57d4d45e7f858c87499b2c784e6bdf02bbcedf3a"
OUTPUTS = (
    ("0008", "g4-canonical-offline-batch-0008-01"),
    ("0011", "g4-canonical-prefix-0011-01"),
    ("0012", "g4-canonical-prefix-0012-01"),
    ("0013", "g4-canonical-prefix-0013-01"),
)


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main(entry):
    assert sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
    assert Path(sys.executable) == ROOT / ".venv/bin/python"
    source = HERE / "plan.json"
    assert sha(source) == RELEASE_SHA
    plan = json.loads(source.read_bytes())
    historical = json.loads(
        (ROUNDS / "round-proposal-g4-prefix-0012-import-anchor-20261202/plan.json").read_bytes()
    )["verified_historical_helpers"]
    earlier = json.loads(
        (ROUNDS / "round-proposal-g4-prefix-entry-import-probe-20261202/plan.json").read_bytes()
    )["input_sha256"]
    assert all(earlier[key] == value for key, value in historical.items())
    registry = (BATCH / "batch_permit.py").relative_to(ROOT).as_posix()
    assert registry not in plan["input_sha256"]
    pins = plan["input_sha256"] | historical | {registry: REGISTRY_SHA}
    assert all(sha(ROOT / name) == digest for name, digest in pins.items())
    expected = AUDIT["EXPECTED"][entry]
    verify = AUDIT["verify_modules"]
    refused = AUDIT["refused"]
    assert all(name not in sys.modules for name in expected)
    assert all(
        (Path.cwd() / f"{name}.py").is_file() for name in AUDIT["EXPECTED"]["run_permitted_batch"]
    )
    script = BATCH / f"{entry}.py"
    runpy.run_path(str(script), run_name="isolated_import_probe")
    actual = {name: Path(sys.modules[name].__file__) for name in expected}
    verify(expected, actual, pins)
    assert ("run_resume" in sys.modules) == (entry == "run_permitted_batch")
    for file in actual.values():
        incomplete = {name: digest for name, digest in pins.items() if ROOT / name != file}
        refused(lambda incomplete=incomplete: verify(expected, actual, incomplete))
    refused(lambda: verify(expected, actual, pins | {registry: "0" * 64}))
    refused(lambda: verify(expected, actual | {"batch_gate": Path.cwd() / "batch_gate.py"}, pins))
    if entry == "read_permitted_trial":
        refused(lambda: verify(AUDIT["EXPECTED"]["run_permitted_batch"], actual, pins))
    registry_module = sys.modules["batch_permit"]
    permits = plan["previous_permit_sha256"] | {source.relative_to(ROOT).as_posix(): RELEASE_SHA}
    release_records = {}
    for (name, digest), (identity, directory) in zip(permits.items(), OUTPUTS, strict=True):
        path = ROOT / name
        review = registry_module.load_permit(path, digest, plan["h5"])
        assert review["first_batch"][0]["id"] == f"recovery-{identity}"
        assert registry_module.admissible_output(path) == CACHE / directory
        refused(lambda path=path, digest=digest: registry_module.load_permit(path, digest, "wrong"))
        release_records[identity] = digest
    refused(lambda: registry_module.load_permit(source, release_records["0012"], plan["h5"]))
    print(json.dumps({
        "entry": entry,
        "entry_sha256": sha(script),
        "imported": {name: sha(path) for name, path in actual.items()},
        "permit_digests": release_records,
        "isolated": True,
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main(sys.argv[1])
