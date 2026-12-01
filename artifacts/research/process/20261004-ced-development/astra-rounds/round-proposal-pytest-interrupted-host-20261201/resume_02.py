"""Resume the frozen Python shard queue from the verified host interruption."""

from __future__ import annotations

import argparse
import collections
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "round-proposal-pytest-baseline-resume-20261201"
AUDIT = HERE.parent / "round-proposal-pytest-detached-status-20261201"
sys.path[:0] = [str(PRIOR), str(AUDIT)]
from audit_shard import ROOT, audit, sha  # noqa: E402
from read_coverage import RETESTS, read_events, success_xml  # noqa: E402
from resume import check_plan, run_shard, timestamp  # noqa: E402

FINAL = {"PASSED", "FAILED", "ERROR", "SKIPPED", "XFAILED", "XPASSED"}


def read_prior(prereg, original):
    for pin in prereg["fixed_inputs"]:
        path = ROOT / pin["path"]
        if sha(path.read_bytes()) != pin["sha256"]:
            raise ValueError(f"changed interruption input {path}")
    metadata = prereg["old_events_prefix"]
    raw = (ROOT / metadata["path"]).read_bytes()
    if len(raw) != metadata["bytes"] or sha(raw) != metadata["sha256"]:
        raise ValueError("the stopped scheduler's pinned event prefix changed")
    events = [json.loads(line) for line in raw.splitlines()]
    if len(events) != metadata["complete_lines"] or events[-1] != metadata["last_complete_event"]:
        raise ValueError("the stopped scheduler's event boundary is unknown")
    directory = (ROOT / metadata["path"]).parent
    launches = {row["shard"]: row for row in events if row["event"] == "started"}
    closed = {row["shard"]: row for row in events if row["event"] == "finished"}
    status = {}
    evidence = {}
    final_nodes = original["priority_shards"][:23]
    for item in final_nodes:
        name, nodes = item["id"], item["nodes"]
        if [arg for arg in launches[name]["argv"] if arg.startswith("tests/")] != nodes:
            raise ValueError(f"actual prior argv differs from frozen assignment {name}")
        result = audit(directory / name, nodes, closed.get(name, {}).get("exit_code"))
        evidence[name] = result
        expected = len(nodes) if name in closed else 1
        passed = {
            node: {
                "status": "PASSED",
                "attempt": name,
                "source": "junit" if row["junit"] else "stdout",
            }
            for node, row in result["outcomes"].items()
            if row["status"] == "PASSED"
        }
        if len(passed) != expected:
            raise ValueError(f"unverified original positive in {name}")
        status.update(passed)
    if len(status) != 259:
        raise ValueError("prior resume denominator differs")
    return status, evidence


def put(path, payload):
    adjacent = path.with_suffix(path.suffix + ".new")
    adjacent.write_text(json.dumps(payload, sort_keys=True, indent=2) + "\n")
    adjacent.replace(path)


def execute(output, shard, env, *, budget, closure=False):
    name = shard["id"]
    exception = None
    try:
        run_shard(output, shard, env, budget=budget, closure=closure)
    except ValueError as error:
        if "unexpected terminal pytest identity" not in str(error):
            raise
        exception = str(error)
    events = read_events(output / "attempts.jsonl")
    finished = next(
        (
            event
            for event in reversed(events)
            if event["shard"] == name and event["event"] == "finished"
        ),
        {},
    )
    report = audit(output / name, shard["nodes"], finished.get("exit_code"))
    report["launcher_error"] = exception
    put(output / name / "audit.json", report)
    return {
        node: {
            "status": row["status"],
            "attempt": name,
            "source": "junit" if row["junit"] else "stdout",
        }
        for node, row in report["outcomes"].items()
    }


def progress(path, latest, attempts, phase):
    put(
        path,
        {
            "stage": phase,
            "at_utc": timestamp(),
            "terminal_counts": dict(collections.Counter(latest.values())),
            "covered_distinct_ids": len(latest),
            "total_frozen": 5119,
            "attempts_closed": attempts,
            "missing_ids": 5119 - len(latest),
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    plan = json.loads(args.plan.read_bytes())
    original = json.loads((PRIOR / "plan.json").read_bytes())
    frozen, baseline, interrupted = check_plan(original)
    resumed, evidence = read_prior(plan, original)
    env = dict(os.environ) | {
        "PYTHONPATH": "src:.",
        "PYTHONUNBUFFERED": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "MUJOCO_GL": "egl",
        "LIBGL_ALWAYS_SOFTWARE": "1",
        "LP_NUM_THREADS": "4",
        "BIGSMALL_VLM_ALLOW_PAID_CALL": "false",
        "REAL_MOTION_DISPATCH_ENABLED": "false",
    }
    lightweight = plan["phase12_023_fast_candidates"]
    long_running = plan["phase12_023_isolated_candidates"]
    original_pending = original["priority_shards"][23:]
    queued = {node for group in original_pending for node in group["nodes"]} | set(
        lightweight + long_running
    )
    frozen_priority = {node for group in original["priority_shards"] for node in group["nodes"]}
    if queued != frozen_priority - resumed.keys() or len(queued) != 3406:
        raise ValueError("pending queues differ from the frozen test IDs")
    output = args.output.resolve()
    output.mkdir(mode=0o700)
    with (output / "owner.json").open("x") as owner:
        json.dump(
            {
                "pid": os.getpid(),
                "started_utc": timestamp(),
                "plan_sha256": sha(args.plan.read_bytes()),
            },
            owner,
        )
        owner.write("\n")
    put(output / "predecessor-audit.json", evidence)
    report = output / "progress.json"
    latest = dict(baseline)
    history = {node: [{"status": status, "attempt": "baseline"}] for node, status in baseline}
    history[interrupted] = [{"status": "STARTED_WITHOUT_TERMINAL", "attempt": "baseline"}]
    for scope, file in RETESTS.items():
        for node in success_xml(file):
            if node not in frozen:
                raise ValueError(f"unknown prerequisite retest node {node}")
            history.setdefault(node, []).append({"status": "PASSED", "attempt": scope})
            latest[node] = "PASSED"
    for node, entry in resumed.items():
        history.setdefault(node, []).append(entry)
        latest[node] = entry["status"]

    completed = 0
    unknown = []

    def invoke(shard, work_env, *, budget, stage, closure=False):
        nonlocal completed
        outcomes = execute(output, shard, work_env, budget=budget, closure=closure)
        for node, item in outcomes.items():
            history.setdefault(node, []).append(item)
            latest[node] = item["status"]
        completed += 1
        progress(report, latest, completed, stage)
        return [node for node, item in outcomes.items() if item["status"] not in FINAL]

    priority = [
        *original_pending[3:8],
        {"id": "resume-023-fast", "nodes": lightweight},
        *original_pending[8:],
        *original_pending[:3],
    ]
    progress(report, latest, completed, "priority")
    for group in priority:
        unknown.extend(invoke(group, env, budget=1800, stage="priority"))
    for number, node in enumerate([*long_running, *unknown], 1):
        shard = {"id": f"late-isolated-{number:03}", "nodes": [node]}
        invoke(shard, env, budget=1800 if node in long_running else 900, stage="isolated")
    gold = next(
        ROOT / x["path"]
        for x in original["input_pins"]
        if x["path"].endswith("/legacy-goldens.json")
    )
    closure_env = env | {
        "BIGSMALL_R158_COMMAND": "final_new23",
        "BIGSMALL_R158_LEGACY_GOLDENS": str(gold),
    }
    old_failures = [node for node, state in baseline if state == "FAILED"]
    closure = [
        *original["pending_suspect_module_nodes"],
        *(
            node
            for node in old_failures
            if node.startswith("tests/test_operational_runtime_closure.py::")
        ),
        interrupted,
    ]
    for number, node in enumerate(closure, 1):
        invoke(
            {"id": f"closure-{number:02}", "nodes": [node]},
            closure_env,
            budget=900,
            stage="closure",
            closure=True,
        )
    docs = [
        node for node in old_failures if node.startswith("tests/test_chinese_comment_checker.py::")
    ]
    for number, node in enumerate(docs, 1):
        invoke({"id": f"docs-{number:02}", "nodes": [node]}, env, budget=900, stage="docs")
    put(
        output / "complete-coverage.json",
        {
            "denominator": len(frozen),
            "outcomes": dict(
                collections.Counter(latest.get(node, "NOT_STARTED") for node in frozen)
            ),
            "history_by_frozen_id": history,
        },
    )
    progress(report, latest, completed, "schedule_finished")


if __name__ == "__main__":
    main()
