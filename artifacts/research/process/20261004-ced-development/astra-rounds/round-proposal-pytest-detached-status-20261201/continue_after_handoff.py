"""Wait for the current pytest scheduler and continue only audited pending nodes."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

from audit_shard import ROOT, audit, sha

UPSTREAM = Path(__file__).resolve().parents[1] / "round-proposal-pytest-baseline-resume-20261201"
sys.path.insert(0, str(UPSTREAM))
from read_coverage import read_events  # noqa: E402
from resume import check_plan, run_shard  # noqa: E402


def process_command(pid):
    path = Path("/proc") / str(pid) / "cmdline"
    try:
        return path.read_bytes().decode()
    except FileNotFoundError:
        return ""


def reserve_and_wait(old, confirmed, original_pid, old_log, evidence):
    raw = (evidence / "audit.json").read_bytes()
    audited = json.loads(raw)
    result = audited["outcomes"][confirmed]
    if result["status"] != "PASSED" or result["junit"] != ["PASSED"]:
        raise ValueError("handoff requires the unique verified duplicate")
    suffix = "resume-022-interrupted"
    marker = old / suffix
    source = old / "attempts.jsonl"
    if str(old.name) not in process_command(original_pid) or "resume.py" not in process_command(
        original_pid
    ):
        raise ValueError("no verified original scheduler process to hand off")
    if marker.exists() or any(item["shard"] == suffix for item in read_events(source)):
        raise ValueError("duplicate attempt already allocated or started; leave it untouched")
    marker.mkdir(mode=0o700)
    (marker / "SCHEDULER_HANDOFF.json").write_text(
        json.dumps(
            {
                "purpose": "skip_duplicate_after_closed_junit",
                "node": confirmed,
                "audited_sha256": sha(raw),
                "successor": str(Path(__file__).resolve()),
                "original_scheduler_pid": original_pid,
            },
            sort_keys=True,
        )
        + "\n"
    )
    print("Handoff reserved for the verified duplicate only; priority shards continue", flush=True)
    while "resume.py" in process_command(original_pid) and old.name in process_command(
        original_pid
    ):
        time.sleep(45)
    tail = old_log.read_text(errors="replace").splitlines()[-15:]
    if not any("FileExistsError" in line and str(marker) in line for line in tail):
        raise ValueError(
            "original scheduler did not reach the planned handoff; preserve its real exit"
        )
    events = read_events(source)
    closed = {item["shard"] for item in events if item["event"] == "finished"}
    if any(
        item["shard"] == suffix or item["shard"] not in closed
        for item in events
        if item["event"] == "started"
    ):
        raise ValueError("unexpected live or duplicate attempt in the original scheduler")
    return events, tail[-1]


def reconcile_closed(old, events):
    launches = {event["shard"]: event["argv"] for event in events if event["event"] == "started"}
    attempts = {}
    for event in events:
        if event["event"] != "finished":
            continue
        name = event["shard"]
        nodes = [node for node in launches[name] if node.startswith("tests/")]
        attempts[name] = audit(old / name, nodes, event["exit_code"])
    return attempts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--handoff", required=True, type=Path)
    parser.add_argument("--old", required=True, type=Path)
    parser.add_argument("--original-pid", required=True, type=int)
    parser.add_argument("--audit", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    old = args.old.resolve()
    out = args.output.resolve()
    plan = json.loads(args.plan.read_bytes())
    handoff = json.loads(args.handoff.read_bytes())
    frozen, baseline, interrupted = check_plan(plan)
    verified = handoff["facts"]["misclassified_node"]
    events, terminal = reserve_and_wait(
        old, verified, args.original_pid, old.with_suffix(".txt"), args.audit
    )
    attempts = reconcile_closed(old, events)
    out.mkdir(mode=0o700)
    (out / "old-attempts-audit.json").write_text(
        json.dumps(
            {"planned_handoff": terminal, "verified_duplicate": verified, "attempts": attempts},
            sort_keys=True,
        )
        + "\n"
    )
    has_terminal = {
        node
        for attempt in attempts.values()
        for node, item in attempt["outcomes"].items()
        if item["status"] not in {"UNKNOWN", "REQUIRES_REVIEW"}
    }
    if verified not in has_terminal:
        raise ValueError("audited duplicate would reenter the scheduler")
    priority = {node for shard in plan["priority_shards"] for node in shard["nodes"]}
    remaining = [node for node in frozen if node in priority - has_terminal]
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
    for number, node in enumerate(remaining, 1):
        run_shard(out, {"id": f"pending-{number:03}", "nodes": [node]}, env, budget=900)
    legacy = next(
        ROOT / pin["path"]
        for pin in plan["input_pins"]
        if pin["path"].endswith("/legacy-goldens.json")
    )
    closure = plan["pending_suspect_module_nodes"] + [
        node
        for node, status in baseline
        if status == "FAILED" and node.startswith("tests/test_operational_runtime_closure.py::")
    ]
    closure_env = env | {
        "BIGSMALL_R158_COMMAND": "final_new23",
        "BIGSMALL_R158_LEGACY_GOLDENS": str(legacy),
    }
    for number, node in enumerate([*closure, interrupted], 1):
        run_shard(
            out,
            {"id": f"closure-{number:02}", "nodes": [node]},
            closure_env,
            budget=900,
            closure=True,
        )
    docs = [
        node
        for node, status in baseline
        if status == "FAILED" and node.startswith("tests/test_chinese_comment_checker.py::")
    ]
    for number, node in enumerate(docs, 1):
        run_shard(out, {"id": f"docs-{number:02}", "nodes": [node]}, env, budget=900)
    (out / "terminal-audit.json").write_text(
        json.dumps(reconcile_closed(out, read_events(out / "attempts.jsonl")), sort_keys=True)
        + "\n"
    )


if __name__ == "__main__":
    main()
