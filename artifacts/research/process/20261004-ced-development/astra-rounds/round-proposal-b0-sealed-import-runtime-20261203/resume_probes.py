"""Finish only the unexecuted branches after the honest-path refusal."""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe_scenario_successor as scenario_guard  # noqa: E402
from sealed_python import build_zip, sealed_descriptor, sha  # noqa: E402

experiment = scenario_guard.original
PLAN = experiment.HERE.parent / "round-proposal-b0-sealed-virtual-path-refusal-20261203/plan.json"
OUTPUT = scenario_guard.OUTPUT
SUPERVISOR = experiment.CACHE / "b0-sealed-import-resume-01"


def check_pins():
    for name, pin in experiment.read(PLAN)["input_sha256"].items():
        assert sha((experiment.ROOT / name).read_bytes()) == pin, name


def run(stage, label, *flags, fd=None, trace=None):
    base = OUTPUT / f"{stage}-{label}"
    filenames = [base.with_suffix(f".{suffix}") for suffix in ("stdout", "stderr", "exit.json")]
    assert not any(path.exists() for path in filenames)
    result_name = (
        "replacement.json"
        if stage == "mutate"
        else (f"control-{label}.json" if stage == "control" else f"{label}.json")
    )
    result = OUTPUT / result_name
    assert not result.exists()
    argv = [sys.executable, "-I", "-B", str(scenario_guard.CURRENT), stage, label, *flags]
    if fd is not None:
        argv += ["--fd", str(fd)]
    if trace is not None:
        assert not trace.exists()
        argv = [
            "/usr/bin/strace",
            "-qq",
            "-f",
            "-e",
            "trace=open,openat,openat2",
            "-o",
            str(trace),
            *argv,
        ]
    try:
        experiment.run_child([stage, label, *flags], fd=fd, trace=trace)
    except AssertionError:
        if not filenames[2].is_file() or experiment.read(filenames[2])["exit"] == 0:
            raise
    record = experiment.read(filenames[2])
    if record["exit"] == 0:
        assert result.is_file()
    files = [*filenames, result, *([trace] if trace else [])]
    experiment.write(
        SUPERVISOR / f"{stage}-{label}.json",
        {
            "argv": argv,
            "status": record,
            "files": {path.name: sha(path.read_bytes()) for path in files if path.is_file()},
        },
    )
    return record["exit"]


def descriptor_case(label, data, expected_sha, *, seal=True):
    fd = sealed_descriptor(data, seal=seal)
    try:
        return run("control", label, "--archive-sha", expected_sha, fd=fd)
    finally:
        os.close(fd)


def main():
    os.umask(0o077)
    check_pins()
    sys.addaudithook(experiment.reject_network)
    for event in ("socket.getaddrinfo", "socket.sendto", "socket.connect"):
        experiment.refused(lambda event=event: sys.audit(event), PermissionError)
    assert not SUPERVISOR.exists()
    SUPERVISOR.mkdir(mode=0o700)
    experiment.OUTPUT = OUTPUT
    experiment.__file__ = str(scenario_guard.CURRENT)
    assert scenario_guard.GENERATED.read_bytes() == scenario_guard.generated_source()
    archive = (OUTPUT / "archive-a.zip").read_bytes()
    assert archive == (OUTPUT / "archive-b.zip").read_bytes()
    archive_sha = sha(archive)
    arguments = ("--archive-sha", archive_sha)
    fd = sealed_descriptor(archive)
    outcomes = {}
    try:
        outcomes["logical-b"] = run("probe", "logical-b", "--style", "logical", *arguments, fd=fd)
        outcomes["plain-b"] = run("probe", "plain-b", "--style", "ordinary")
        outcomes["logical-native"] = run(
            "probe",
            "logical-native",
            "--style",
            "logical",
            *arguments,
            fd=fd,
            trace=OUTPUT / "logical-native.open.trace",
        )
        assert not (OUTPUT / "replaced").exists()
        experiment.shutil.copytree(experiment.TREE, OUTPUT / "replaced")
        outcomes["mutation"] = run("mutate", "pilot")
        if outcomes["mutation"] == 0:
            outcomes["mutated-plain"] = run("probe", "mutated-plain", "--style", "ordinary")
            outcomes["mutated-sealed"] = run(
                "probe", "mutated-sealed", "--style", "logical", *arguments, fd=fd
            )
            for label in ("runtime", "preloaded", "bad-source"):
                outcomes[label] = run("control", label, *arguments, fd=fd)
    finally:
        os.close(fd)
    outcomes["descriptor"] = descriptor_case("descriptor", archive, archive_sha, seal=False)
    outcomes["wrong-generation"] = descriptor_case("wrong-generation", archive + b"x", archive_sha)
    smaller = build_zip(
        experiment.TREE,
        {name: pin for name, pin in experiment.MANIFEST.items() if name != experiment.PILOT_PATH},
    )
    outcomes["missing-member"] = descriptor_case("missing-member", smaller, sha(smaller))
    check_pins()
    experiment.verify_inputs()
    experiment.write(
        SUPERVISOR / "summary.json",
        {
            "archive_sha256": archive_sha,
            "stage_exit": outcomes,
            "original_normal_and_logical_baseline_reused": True,
        },
    )
    print(
        {"completed": len(outcomes), "failed": [label for label, code in outcomes.items() if code]}
    )
    return int(any(outcomes.values()))


if __name__ == "__main__":
    raise SystemExit(main())
