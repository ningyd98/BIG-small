"""Run the unchanged single-use transport checks in separate isolated processes."""

import sys


def reject_network(event, _args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
        raise PermissionError("network prohibited in the isolated preflight")


if sys.argv[1:2] in (["offline"], ["budget"]):
    sys.addaudithook(reject_network)

import argparse  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402
from subprocess import Popen  # noqa: E402
from unittest.mock import patch  # noqa: E402

LAUNCHER = Path(__file__).resolve()
sys.path.insert(0, str(LAUNCHER.parent))
import refresh_nominal as parent  # noqa: E402

CHECKS = parent.CACHE / "b0-sensor-frame-freeze-native-check-02"
RECOVERY = (
    parent.HERE.parent / "round-proposal-b0-frame-freeze-transport-isolation-20261203/plan.json"
)
EXPECTED_SENDS = {
    "serial": 4,
    "mismatched_model": 0,
    "duplicate_claim": 0,
    "concurrency": 1,
    "window": 0,
    "late_lower_boundary": 0,
    "redirect": 1,
    "bypass": 0,
}


def verify_recovery_pins():
    for name, sha in parent.read(RECOVERY)["input_sha256"].items():
        assert parent.digest(parent.ROOT / name) == sha, name


def budget(mode):
    from check_vector_nominal_budget import main as original_check

    assert parent.verify_inputs() == parent.read(CHECKS / "tree.json")
    parent.zero_network().rejected_events()
    original_check(mode, CHECKS / f"{mode}.json")
    parent.write(
        CHECKS / f"{mode}.process.json",
        {"pid": os.getpid(), "argv": sys.argv, "cwd": str(Path.cwd())},
    )


def offline():
    verify_recovery_pins()
    assert not parent.CLAIM.exists() and not parent.NOMINAL.exists()
    CHECKS.mkdir(mode=0o700)
    parent.write(CHECKS / "tree.json", parent.verify_inputs())
    controls = parent.source_controls(parent.PREVIOUS_NOMINAL / "probe", CHECKS)
    transport = parent.digest(Path(parent.old.__file__))
    processes = []
    for mode in parent.MODES:
        argv = [sys.executable, "-I", "-B", str(LAUNCHER), "budget", "--mode", mode]
        with (CHECKS / f"{mode}.stdout").open("xb") as stdout:
            with (CHECKS / f"{mode}.stderr").open("xb") as stderr:
                with Popen(argv, cwd=parent.TREE, stdout=stdout, stderr=stderr) as child:
                    result = child.wait()
                    pid = child.pid
        parent.write(CHECKS / f"{mode}.exit.json", {"exit_code": result, "pid": pid})
        assert result == 0, mode
        process = parent.read(CHECKS / f"{mode}.process.json")
        assert process == {"pid": pid, "cwd": str(parent.TREE), "argv": argv[3:]}
        evidence = parent.read(CHECKS / f"{mode}.json")
        assert evidence["mode"] == mode and evidence["actual_cloud_requests"] == 0
        assert evidence["synthetic_posts"] == EXPECTED_SENDS[mode]
        assert evidence["transport_sha256"] == transport
        processes.append({"mode": mode, "pid": pid, "synthetic_posts": evidence["synthetic_posts"]})
    assert len({row["pid"] for row in processes}) == 8
    verify_recovery_pins()
    assert not parent.CLAIM.exists() and not parent.NOMINAL.exists()
    parent.write(
        CHECKS / "verification.json",
        controls
        | {
            "all_passed": True,
            "actual_cloud_requests": 0,
            "transport_sha256": transport,
            "processes": processes,
            "recovery_plan_sha256": parent.digest(RECOVERY),
        },
    )


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "stage", choices=("offline", "budget", "vault", "asset", "paid", "cold-a", "cold-b")
    )
    parser.add_argument("--mode", choices=parent.MODES)
    args = parser.parse_args()
    if args.stage == "offline":
        return offline()
    if args.stage == "budget":
        assert args.mode is not None
        return budget(args.mode)
    verify_recovery_pins()
    with patch.multiple(parent, SUPPORT=CHECKS, __file__=str(LAUNCHER)):
        return parent.main(args.stage)


if __name__ == "__main__":
    raise SystemExit(main())
