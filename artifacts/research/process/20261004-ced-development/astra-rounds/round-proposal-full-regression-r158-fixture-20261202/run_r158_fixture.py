"""Run the frozen R158 fixture with the original phase and read-only golden bytes."""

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
OFFLINE = COMMON["OFFLINE"]["SUCCESSOR"]
DEST = ORIGINAL.with_name("current-5191-full-regression-r158-fixture-01")
MODULE = "tests/test_operational_runtime_closure.py::"
GOLDEN_SHA = "10452e376a00b1672d540fc1332c6beeeaa42b6cff44f03f425531e26a5d0c38"
CONTROL = [
    MODULE + "test_b_legacy_v1_v2_codec_bytes_and_utc_rules",
    MODULE + "test_b_terminal_publication_confirmation_fault[prior_bound]",
]
CRASH = HERE.parent / "round-proposal-full-regression-standard08-signal11-20261202"


def verify_inputs():
    plan = read(HERE / "plan.json")
    frozen = plan["input_sha256"] | read(CRASH / "plan.json")["input_sha256"]
    for path, digest in frozen.items():
        assert sha(ROOT / path) == digest, path
    assert inventory() == read(ORIGINAL / "manifest.json")["file_inventory"]
    [golden] = [
        ROOT / path for path, digest in plan["input_sha256"].items() if digest == GOLDEN_SHA
    ]
    return golden


def run():
    golden = verify_inputs()
    DEST.mkdir(mode=0o700)

    def configure(location, env):
        resource_t2, resource_r175 = location / "r158-t2", location / "r175"
        resource_t2.mkdir(mode=0o700)
        resource_r175.mkdir(mode=0o700)
        env.update(
            BIGSMALL_R158_COMMAND="final_new23",
            BIGSMALL_R158_LEGACY_GOLDENS=str(golden),
            BIGSMALL_R158_T2_RESOURCE_DIR=str(resource_t2),
            BIGSMALL_R175_RESOURCE_DIR=str(resource_r175),
            PYTHONFAULTHANDLER="1",
        )

    with renderer(DEST) as device:
        verify_inputs()
        assert replay(DEST / "controls", CONTROL, device, configure, is_long=True) == 0
        assert sha(golden) == GOLDEN_SHA
        for label in ("standard-08", "utc-sqlite", "utc-memory"):
            status = read(OFFLINE / label / "terminal.json")
            if status["exit"] == 0:
                continue
            nodes = (ORIGINAL / label / "selectors.txt").read_text().splitlines()
            replay(DEST / label, nodes, device, configure, is_long=True)
            assert sha(golden) == GOLDEN_SHA
        verify_inputs()


if __name__ == "__main__":
    run()
