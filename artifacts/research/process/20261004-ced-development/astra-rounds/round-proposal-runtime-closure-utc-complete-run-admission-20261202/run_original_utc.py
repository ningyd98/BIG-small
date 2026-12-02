"""Supervise the original SQLite UTC node and conditionally its memory peer."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from time import monotonic

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "round-proposal-runtime-closure-remaining-20261202"
sys.path.insert(0, str(PREVIOUS))
import run_next  # noqa: E402

observe = run_next.observe
NODE_PREFIX = (
    "tests/test_operational_runtime_closure.py::"
    "test_local_new_schema_ignores_utc_jump_but_external_does_not"
)
CASE_PREFIX = "test_local_new_schema_ignores"
APP = "cloud_edge_robot_arm"


def git(*args):
    return subprocess.check_output(["git", *args])


def preflight(plan, output):
    observe.verify_inputs(plan)
    commit = plan["head"]
    assert git("rev-parse", f"{commit}^{{tree}}").decode().strip() == plan["source_tree"]
    scope = ("src", "tests", "pyproject.toml")
    assert not git("status", "--porcelain", "--untracked-files=all", "--", *scope)
    tree = git("ls-tree", "-rz", commit, "--", *scope)
    manifest = {}
    for row in tree.rstrip(b"\0").split(b"\0"):
        header, encoded = row.split(b"\t", 1)
        mode, kind, oid = header.decode().split()
        assert kind == "blob" and mode in {"100644", "100755"}
        relative = encoded.decode()
        current = Path(relative)
        assert current.is_file() and not current.is_symlink()
        data = current.read_bytes()
        assert hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == oid, relative
        manifest[relative] = hashlib.sha256(data).hexdigest()
    assert manifest["tests/test_operational_runtime_closure.py"] == next(
        item["sha256"]
        for item in plan["inputs"]
        if item["path"] == "tests/test_operational_runtime_closure.py"
    )
    search_path = os.environ | {"PYTHONPATH": "src:.", "PYTHONDONTWRITEBYTECODE": "1"}
    imported = subprocess.check_output(
        [sys.executable, "-c", f"import {APP}; print({APP}.__file__)"],
        env=search_path,
        text=True,
    ).strip()
    assert Path(imported).resolve() == (Path.cwd() / "src" / APP / "__init__.py").resolve()
    output.mkdir(mode=0o700)
    observe.write(
        output / "source-manifest.json",
        {
            "planned_commit": commit,
            "planned_tree": plan["source_tree"],
            "source_tree_scope_sha256": hashlib.sha256(tree).hexdigest(),
            "files": manifest,
            "preflight_project_import": imported,
        },
    )


def stages(directory):
    stage_pattern = f"{CASE_PREFIX}*_0"
    for root in (directory / "basetemp").glob(stage_pattern):
        if root.is_dir() and not root.is_symlink():
            return root, sorted(p for p in root.iterdir() if p.is_dir() and not p.is_symlink())
    return None, []


def stage_sample(directory, proc, started):
    _, present = stages(directory)
    storage = {}
    for path in present:
        for name in ("events.db", "events.db-wal", "runtime.db", "runtime.db-wal"):
            try:
                storage[f"{path.name}/{name}"] = (path / name).stat().st_size
            except FileNotFoundError:
                continue
    try:
        threads = run_next.thread_cpu(proc.pid)
    except FileNotFoundError:
        threads = []
    with (directory / "stage-samples.jsonl").open("a") as status:
        status.write(
            json.dumps(
                {
                    "elapsed_s": round(monotonic() - started, 3),
                    "current_stages": [path.name for path in present],
                    "db_sizes_bytes": storage,
                    "threads": [{"tid": row["tid"], "state": row["state"]} for row in threads[:32]],
                },
                sort_keys=True,
            )
            + "\n"
        )


def validate_terminal(directory, backend, exit_code):
    result = json.loads((directory / "verification.json").read_bytes())
    root, present = stages(directory)
    directories = {item.name for item in present}
    details = {
        "observed_stage_directories": sorted(directories),
        "pytest_verification_sha256": observe.digest(directory / "verification.json"),
        "all_stages_and_cleanup_proven": False,
    }
    if result["status"] == "PASSED":
        assert exit_code == 0 and result["remaining_group_members"] == [], result
        assert directories == {f"{backend}{suffix}" for suffix in ("-1", "1", "-bound")}
        case_path = root / "utc-provenance.json"
        case = json.loads(case_path.read_bytes())
        assert case["nodeid"] == f"{NODE_PREFIX}[{backend}]"
        minus, plus, bound = case["observations"]
        assert minus["utc_shift_days"] == -1 and plus["utc_shift_days"] == 1
        assert minus["execution_B_check_active_called"] and plus["execution_B_check_active_called"]
        assert bound["hard_open_exact_ns"] > 0 and bound["late_reply_published"] is False
        assert not case["cleanup_errors"] and case["observers_restored"]
        (resource,) = (directory / "runtime" / "closure").glob("*.json")
        lifecycle = json.loads(resource.read_bytes())
        assert lifecycle["nodeid"] == case["nodeid"]
        assert lifecycle["observations"]["assertions_completed"]
        assert not lifecycle["cleanup_errors"] and lifecycle["observations"]["observers_restored"]
        details.update(
            all_stages_and_cleanup_proven=True,
            original_case_sha256=observe.digest(case_path),
            resource_lifecycle_sha256=observe.digest(resource),
        )
    observe.write(directory / "stage-verification.json", details)
    return details["all_stages_and_cleanup_proven"]


def run(plan, output):
    (gold,) = [entry for entry in plan["inputs"] if entry["path"].endswith("/legacy-goldens.json")]
    assert plan["term_grace_seconds"] == 5
    assert plan["node_budgets"]["sqlite"] == {"max_launches": 1, "wall_seconds": 3600}
    assert plan["node_budgets"]["memory"] == {"conditional_max_launches": 1, "wall_seconds": 3600}
    assert observe.F20_EXIT.read_text().strip() == "0"
    preflight(plan, output)
    observe.PLAN = HERE / "plan.json"
    original_sample = observe.sample
    original_environment = observe.scoped_environment

    def environment(task, target):
        return original_environment(task, target) | {"PYTEST_ADDOPTS": ""}

    observe.scoped_environment = environment
    for backend in ("sqlite", "memory"):
        directory = output / backend
        directory.mkdir(mode=0o700)

        def sample(proc, started, stream, target=directory):
            original_sample(proc, started, stream)
            stage_sample(target, proc, started)

        observe.sample = sample
        result = observe.run(
            {
                "inputs": plan["inputs"],
                "nodeid": f"{NODE_PREFIX}[{backend}]",
                "timeout_seconds": plan["node_budgets"][backend]["wall_seconds"],
                "term_grace_seconds": plan["term_grace_seconds"],
            },
            directory,
            0,
        )
        assert observe.digest(Path(gold["path"])) == gold["sha256"]
        if not validate_terminal(directory, backend, result):
            return 1
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    raise SystemExit(run(json.loads((HERE / "plan.json").read_bytes()), parser.parse_args().output))
