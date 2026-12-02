"""Start the two pending historical fixture shards in a new run directory."""

import os
import runpy
import shutil
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "round-proposal-full-regression-historical-fixtures-20261202"
FIXTURES = runpy.run_path(str(SOURCE / "run_historical_fixtures.py"))
ROOT, ORIGINAL, read, write, sha = (
    FIXTURES[key] for key in ("ROOT", "ORIGINAL", "read", "write", "sha")
)
OLD = FIXTURES["DEST"]
NEW = ORIGINAL.with_name("current-5191-full-regression-historical-fixtures-02")
QUEUE = ORIGINAL.with_name("current-5191-full-regression-fixtures-queue-01")
LOCKS = FIXTURES["LOCKS"]


def verify_inputs():
    plan = read(HERE / "plan.json")
    assert (
        FIXTURES["OFFLINE"]["RUNNER"]["git"]("rev-parse", "HEAD").decode().strip() == plan["head"]
    )
    for relative, pin in plan["input_sha256"].items():
        assert sha(ROOT / relative) == pin, relative
    assert not list(OLD.iterdir()) and not (QUEUE / "historical-fixtures-02.exit").exists()
    assert [path.stat().st_ino for path in LOCKS] == [58894551, 56235981]


def read_children(lane, count):
    start = read(lane / "start.json")
    args = start["argv"]
    temp = Path(args[args.index("--basetemp") + 1])
    paths = [path for path in temp.glob("test_*/child-*.json") if not path.parent.is_symlink()]
    assert len(paths) == count, paths
    for path in paths:
        receipt = read(path)
        assert receipt["returncode"] == 0 and receipt["reaped"] and not receipt["timed_out"]
    return {str(path.relative_to(temp)): sha(path) for path in paths}


def diagnostic(lane):
    root = lane / "r413/actual-diagnostic"
    result = read(root / "result.json")
    events = read(root / "operations.json")
    assert result["status"] == "PASS"
    assert result["qualification"] == "UNKNOWN" and result["full_horizon_producer"] == "UNAVAILABLE"
    assert (
        result["physics_steps"] == 2
        and not result["primary_error"]
        and not result["secondary_errors"]
    )
    assert result["expected_refusals"] == ["expired_command", "expired_step", "closed_step"]
    assert sum(r["kind"] == "PHYSICS" and r["phase"] == "END" for r in events) == 2
    assert not any(r["kind"] == "CAPTURE" for r in events)
    return {
        name: sha(root / name)
        for name in (
            "preregistration.json",
            "allocation.json",
            "operations.json",
            "clock-readings.json",
            "guard-events.json",
            "result.json",
        )
    }


def main():
    verify_inputs()
    assert not NEW.exists()
    assert shutil.disk_usage(ROOT).free >= 10 * 1024**3
    runner = FIXTURES["run"]
    clock = FIXTURES["OFFLINE"]["clock"]
    live = FIXTURES["OFFLINE"]["live_process"]
    write(
        QUEUE / "historical-fixtures-03.start.json",
        clock()
        | {
            "pid": os.getpid(),
            "pgid": os.getpgrp(),
            "process": live(os.getpid()),
            "program_sha256": sha(Path(__file__).resolve()),
            "renderer_lock_inodes": [path.stat().st_ino for path in LOCKS],
        },
    )
    with patch.dict(runner.__globals__, {"DEST": NEW}):
        runner()
    write(
        NEW / "semantic-readback.json",
        {
            "standard-02-exact": read_children(NEW / "standard-02-exact", 3),
            "standard-02": read_children(NEW / "standard-02", 5),
            "standard-03-exact": diagnostic(NEW / "standard-03-exact"),
            "standard-03": diagnostic(NEW / "standard-03"),
        },
    )


if __name__ == "__main__":
    main()
