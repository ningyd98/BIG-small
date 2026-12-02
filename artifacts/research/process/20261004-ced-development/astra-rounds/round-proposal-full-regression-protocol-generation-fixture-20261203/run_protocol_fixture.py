"""Allow the ordinary protocol test to acquire its original renderer lease."""

import argparse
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
ROOT, ORIGINAL, read, write, sha, inventory, renderer, replay = (
    COMMON[key]
    for key in (
        "ROOT",
        "ORIGINAL",
        "read",
        "write",
        "sha",
        "inventory",
        "locked_renderer",
        "replay",
    )
)
DEST = ORIGINAL.with_name("current-5191-full-regression-protocol-generation-fixture-01")
PATH_FIX = HERE.parent / "round-proposal-full-regression-protocol-generation-path-20261203"
MODULE = "tests/test_protocol_generation_sources.py::"
MODES = ("exception", "no_fault", "budget")
EXACT = [
    *(
        MODULE
        + f"test_execute_preserves_allocation_and_partial_sources_without_hidden_retry[{mode}]"
        for mode in MODES
    ),
    MODULE + "test_no_success_label_can_replace_original_fault_execution",
    MODULE + "test_successor_accounts_new_cpu_failure_in_shared_200_denominator",
]


def verify_inputs():
    plan = read(HERE / "plan.json")
    assert COMMON["OFFLINE"]["RUNNER"]["git"]("rev-parse", "HEAD").decode().strip() == plan["head"]
    sealed = runpy.run_path(str(PATH_FIX / "seal_protocol_witness.py"))["open_sealed"]()
    assert set(sealed) == {name for name in plan["input_sha256"] if Path(name).is_absolute()}
    for relative, digest in plan["input_sha256"].items():
        assert sha(sealed.get(relative, ROOT / relative)) == digest, relative
    assert inventory() == read(ORIGINAL / "manifest.json")["file_inventory"]


def inspect(location):
    arguments = read(location / "start.json")["argv"]
    temp = Path(arguments[arguments.index("--basetemp") + 1])
    results = {}
    for index, mode in enumerate(MODES):
        paths = list(temp.glob(f"test_execute_preserves_allocat{index}/attempt/result.json"))
        [result_file] = paths
        result = read(result_file)
        raw = result_file.with_name("raw-observations.jsonl")
        plan = read(result_file.with_name("execution-plan.json"))
        assert read(raw) == {"physics_step": 0}
        assert plan["fault"]["parameters"] == {
            "speed_m_s": 0.02,
            "duration_s": 1.0,
            "direction_y": -1.0,
        }
        assert result["denominator"] == 200 and result["attempted"] == 1
        assert result["implicit_retries"] == result["provider_calls"] == 0
        assert result["payload_hashes"]["raw-observations.jsonl"] == sha(raw)
        assert "renderer is already leased" not in result["reason"]
        if mode == "no_fault":
            assert result["diagnostics"] == {"physical_calls": 1} and result["proof"] is None
        else:
            assert (
                result["reason"]
                == {
                    "exception": "RuntimeError: actual teacher failed",
                    "budget": "BudgetExceeded: wall budget exceeded",
                }[mode]
            )
        results[mode] = {"reason": result["reason"], "result_sha256": sha(result_file)}
    [fake_success] = temp.glob("test_no_success_label_can_repl*/attempt/result.json")
    [cpu_failure] = temp.glob("test_successor_accounts_new_cp*/new-failed-allocation/result.json")
    success = read(fake_success)
    assert success["diagnostics"] == {
        "physical_calls": 100,
        "success": True,
        "fault_finished": True,
    }
    assert success["proof"] is None
    assert read(cpu_failure)["reason"] == "RuntimeError: CPU_ONLY_NO_PHYSICAL_CALL"
    write(
        location / "five-callback-results.json",
        results
        | {
            "fake_success_sha256": sha(fake_success),
            "cpu_failure_sha256": sha(cpu_failure),
        },
    )


def configure(_location, _env):
    """The only fixture change is renderer lease ownership in the supervisor."""


def run():
    verify_inputs()
    DEST.mkdir(mode=0o700)
    original = (ORIGINAL / "standard-14/selectors.txt").read_text().splitlines()
    assert len(original) == 193 and set(EXACT) <= set(original)
    with renderer(DEST, parent_owns_r07=False) as device:
        verify_inputs()
        for label, nodes in (("standard-14-exact", EXACT), ("standard-14", original)):
            assert replay(DEST / label, nodes, device, configure) == 0
            inspect(DEST / label)
        verify_inputs()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight-only", action="store_true")
    args = parser.parse_args()
    if args.preflight_only:
        verify_inputs()
        print("exact protocol fixture inputs verified before taking a renderer lease")
    else:
        run()
