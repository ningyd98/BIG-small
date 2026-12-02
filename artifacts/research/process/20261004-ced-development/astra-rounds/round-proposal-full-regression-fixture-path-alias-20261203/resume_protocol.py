"""Continue the protocol shard from its five already passing exact tests."""

import argparse
import runpy
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "round-proposal-full-regression-protocol-generation-fixture-20261203"
RUNNER = runpy.run_path(str(SOURCE / "run_protocol_fixture.py"))
COMMON = runpy.run_path(str(HERE / "resume_r319.py"))
ORIGINAL, read, write, sha, renderer, replay = (
    RUNNER[key] for key in ("ORIGINAL", "read", "write", "sha", "renderer", "replay")
)
DEST = COMMON["WITNESS"] / "protocol"
OLD = RUNNER["DEST"] / "standard-14-exact"
FORMS = {
    "fake_success": ("test_no_success_label_can_repl", Path("attempt/result.json")),
    "cpu_failure": ("test_successor_accounts_new_cp", Path("new-failed-allocation/result.json")),
}


def inspect(location, temp, output):
    base = COMMON["basetemp"](location)
    observed = {}
    for index, mode in enumerate(RUNNER["MODES"]):
        case = temp / f"test_execute_preserves_allocat{index}" / "attempt"
        path = case / "result.json"
        assert path == path.resolve(strict=True)
        data = read(path)
        assert data["denominator"] == 200 and data["attempted"] == 1
        assert data["implicit_retries"] == data["provider_calls"] == 0
        plan = read(case / "execution-plan.json")
        assert plan["fault"]["parameters"] == {
            "speed_m_s": 0.02,
            "duration_s": 1.0,
            "direction_y": -1.0,
        }
        observations = case / "raw-observations.jsonl"
        assert read(observations) == {"physics_step": 0}
        assert data["payload_hashes"]["raw-observations.jsonl"] == sha(observations)
        assert "renderer is already leased" not in data["reason"]
        if mode == "no_fault":
            assert data["diagnostics"] == {"physical_calls": 1} and data["proof"] is None
        else:
            assert (
                data["reason"]
                == {
                    "exception": "RuntimeError: actual teacher failed",
                    "budget": "BudgetExceeded: wall budget exceeded",
                }[mode]
            )
        observed[mode] = {
            "reason": data["reason"],
            "inputs": [path, observations, case / "execution-plan.json"],
        }
    for label, (prefix, relative) in FORMS.items():
        path, aliases = COMMON["numbered_case"](temp, base, prefix, relative)
        data = read(path)
        assert data["proof"] is None and data["provider_calls"] == data["implicit_retries"] == 0
        if label == "fake_success":
            assert data["diagnostics"] == {
                "physical_calls": 100,
                "success": True,
                "fault_finished": True,
            }
        else:
            assert data["reason"] == "RuntimeError: CPU_ONLY_NO_PHYSICAL_CALL"
        observed[label] = {
            "reason": data["reason"],
            "inputs": [path],
            "recognized_link_aliases": aliases,
        }
    for event in observed.values():
        event["files_sha256"] = {
            str(path.relative_to(temp)): sha(path) for path in event.pop("inputs")
        }
    write(output, observed)
    return observed


def confirm_exact():
    COMMON["verify_inputs"]()
    RUNNER["verify_inputs"]()
    assert not (RUNNER["DEST"] / "standard-14").exists()
    queue = ORIGINAL.with_name("current-5191-full-regression-fixtures-queue-01")
    launcher = queue / "protocol-generation-pathfix"
    assert launcher.with_suffix(".exit").read_text().strip() == "1"
    error = launcher.with_suffix(".stderr").read_text()
    assert "test_no_success_label_can_repl" in error or "test_successor_accounts_new_cp" in error
    assert error.strip().endswith("ValueError: too many values to unpack (expected 1)")
    assert read(OLD / "terminal.json")["exit"] == 0
    assert read(OLD / "collected.json")["node_ids"] == RUNNER["EXACT"]
    xml = ET.parse(OLD / "junit.xml").findall(".//testcase")
    assert len(xml) == 5 and all(
        not test.findall("failure") and not test.findall("error") for test in xml
    )
    DEST.mkdir(mode=0o700)
    mount = Path(launcher.with_suffix(".mount").read_text().strip())
    temp = mount / COMMON["basetemp"](OLD).relative_to("/tmp")
    findings = inspect(OLD, temp, DEST / "five-callback-exact-readback.json")
    for event in findings.values():
        for relative, pin in event["files_sha256"].items():
            saved = DEST / "sealed-exact" / relative
            saved.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            assert not saved.exists()
            shutil.copyfile(temp / relative, saved)
            assert sha(saved) == pin
            saved.chmod(0o400)


def complete():
    COMMON["verify_inputs"]()
    RUNNER["verify_inputs"]()
    snapshot = read(DEST / "five-callback-exact-readback.json")
    assert len(snapshot) == 5
    for event in snapshot.values():
        for relative, digest in event["files_sha256"].items():
            assert sha(DEST / "sealed-exact" / relative) == digest
    selected = (ORIGINAL / "standard-14/selectors.txt").read_text().splitlines()
    assert len(selected) == 193 and set(RUNNER["EXACT"]) <= set(selected)
    lane = DEST / "standard-14"
    with renderer(DEST, parent_owns_r07=False) as device:
        assert replay(lane, selected, device, RUNNER["configure"]) == 0
        inspect(lane, COMMON["basetemp"](lane), lane / "five-callback-results.json")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stage", choices=("verify-exact", "complete-shard"))
    args = cli.parse_args()
    if args.stage == "verify-exact":
        confirm_exact()
    else:
        complete()
