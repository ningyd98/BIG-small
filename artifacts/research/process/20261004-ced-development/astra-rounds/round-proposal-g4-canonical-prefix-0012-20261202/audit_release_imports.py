"""Reuse the prior cold import audit for all three externally anchored permits."""

import json
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROUNDS = HERE.parent
AUDIT = runpy.run_path(
    str(ROUNDS / "round-proposal-g4-prefix-entry-import-probe-20261202/check_imports.py")
)
ROOT, CACHE = AUDIT["ROOT"], AUDIT["CACHE"]
PRIVATE = CACHE / "g4-canonical-prefix-0012-01"
ANCHOR_ROUND = ROUNDS / "round-proposal-g4-prefix-0012-import-anchor-20261202"
PERMITS = (
    (
        AUDIT["BATCH"] / "plan.json",
        "8bd086be475a515d3f518573289da9865b0c37b079f16f62d4703e6cb536c99e",
        "g4-canonical-offline-batch-0008-01",
        "0008",
    ),
    (
        AUDIT["NEW"] / "plan.json",
        "c987ea055f1a95cea4b0ba24e5203e6c3950f76c63295b6199c39c71aacc631a",
        "g4-canonical-prefix-0011-01",
        "0011",
    ),
    (
        HERE / "plan.json",
        "ada637c7e2f60ec628e4bf7d0826d1dfccfdc2b7dbc277e6b4a778f194972994",
        "g4-canonical-prefix-0012-01",
        "0012",
    ),
)


def trusted_hashes(permit, approved, new_anchor, old_anchor):
    helper_keys = {
        str((directory / f"{name}.py").relative_to(ROOT))
        for name, directory in AUDIT["EXPECTED"]["run_permitted_batch"].items()
        if name != "batch_permit"
    }
    helper_values = new_anchor["verified_historical_helpers"]
    assert helper_values.keys() == helper_keys
    assert all(old_anchor[name] == digest for name, digest in helper_values.items())
    assert new_anchor["verified_current_registry"] == approved
    assert set(permit).isdisjoint(helper_keys | approved.keys())
    return permit | helper_values | approved


def main(entry):
    assert sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
    assert Path(sys.executable) == ROOT / ".venv/bin/python"
    sha, refused = AUDIT["sha"], AUDIT["refused"]
    plan = json.loads(PERMITS[-1][0].read_bytes())
    roots = plan["input_sha256"]
    approval = json.loads((PRIVATE / "approved-entry-source.json").read_bytes())
    anchors = json.loads((ANCHOR_ROUND / "plan.json").read_bytes())
    source_round = ROUNDS / "round-proposal-g4-prefix-entry-import-probe-20261202/plan.json"
    prior = json.loads(source_round.read_bytes())["input_sha256"]
    assert "0" * 64 not in approval.values()
    for name, digest in anchors["input_sha256"].items():
        if Path(name) != HERE.joinpath("audit_release_imports.py").relative_to(ROOT):
            assert sha(ROOT / name) == digest
    pins = trusted_hashes(roots, approval, anchors, prior)
    assert all(sha(ROOT / name) == digest for name, digest in pins.items())
    [registry] = approval
    refused(lambda: trusted_hashes(roots, approval | {"extra-path": "wrong"}, anchors, prior))
    refused(lambda: trusted_hashes(roots, {registry: prior[registry]}, anchors, prior))
    expected = AUDIT["EXPECTED"][entry]
    assert all(name not in sys.modules for name in expected)
    assert all(
        (Path.cwd() / f"{name}.py").is_file() for name in AUDIT["EXPECTED"]["run_permitted_batch"]
    )
    command = AUDIT["BATCH"] / f"{entry}.py"
    runpy.run_path(str(command), run_name="isolated_import_probe")
    actual = {name: Path(sys.modules[name].__file__) for name in expected}
    verify = AUDIT["verify_modules"]
    verify(expected, actual, pins)
    for file in actual.values():
        missing_anchor = {name: digest for name, digest in pins.items() if ROOT / name != file}
        refused(lambda: verify(expected, actual, missing_anchor))
    refused(lambda: verify(expected, {k: v for k, v in actual.items() if k != "batch_gate"}, pins))
    refused(lambda: verify(expected, actual | {"batch_gate": Path.cwd() / "batch_gate.py"}, pins))
    require_resume = entry == "run_permitted_batch"
    assert ("run_resume" in sys.modules) == require_resume
    if not require_resume:
        refused(lambda: verify(AUDIT["EXPECTED"]["run_permitted_batch"], actual, pins))
    permit = sys.modules["batch_permit"]
    for path, digest, output, first in PERMITS:
        review = permit.load_permit(path, digest, permit.AUTHORITY)
        assert review["first_batch"][0]["id"] == f"recovery-{first}"
        assert permit.admissible_output(path) == CACHE / output
        refused(lambda: permit.load_permit(path, digest, "other H5"))
    refused(lambda: permit.load_permit(PERMITS[-1][0], PERMITS[1][1], permit.AUTHORITY))
    print(
        json.dumps(
            {
                "entry": entry,
                "entry_sha256": sha(command),
                "isolated": True,
                "module_sha256": {name: sha(path) for name, path in actual.items()},
                "permits_verified": 3,
                "run_resume_loaded": require_resume,
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main(sys.argv[1])
