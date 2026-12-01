"""Reconcile the frozen pytest denominator without double-counting retried nodes."""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree

from resume import ROOT, check_plan, parse_results

DATA = ROOT / "cache/research/proposal-all-tests-sol62-20261130"
RETESTS = {
    "vault": DATA / "pytest-env-recheck/vault.xml",
    "r223": DATA / "pytest-env-recheck/r223.xml",
    "r413": DATA / "r413-guarded-replay-01/junit.xml",
}
EXPECTED_RETEST_FAILED_COVERAGE = {"vault": 52, "r223": 9, "r413": 1}


def success_xml(path):
    result = []
    for test in ElementTree.parse(path).iter("testcase"):
        values = test.attrib
        if all(test.find(tag) is None for tag in ("failure", "error", "skipped")):
            result.append(f"{values['classname'].replace('.', '/')}.py::{values['name']}")
    return result


def read_events(path):
    content = path.read_bytes()
    # The running writer emits one newline-terminated event per append.
    lines = content.splitlines()
    if content and not content.endswith(b"\n"):
        lines.pop()
    return [json.loads(line) for line in lines]


def shape_report(plan, evidence):
    frozen, baseline, interrupted = check_plan(plan)
    timeline = {node: [] for node in frozen}
    for node, status in baseline:
        timeline[node].append({"attempt": "baseline", "status": status})
    timeline[interrupted].append({"attempt": "baseline", "status": "STARTED_WITHOUT_TERMINAL"})
    prior_failures = {node for node, result in baseline if result == "FAILED"}
    retests = {}
    for attempt, path in RETESTS.items():
        tested = success_xml(path)
        mapped = set(tested) & prior_failures
        if (
            len(mapped) != EXPECTED_RETEST_FAILED_COVERAGE[attempt]
            or not set(tested) <= timeline.keys()
        ):
            raise ValueError(f"unexpected exact-node mapping in {attempt} retest")
        retests[attempt] = {
            "successful_exact_nodes": len(tested),
            "baseline_failures_with_successful_retest": len(mapped),
            "junit_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
        for node in tested:
            timeline[node].append({"attempt": f"prerequisite-retest/{attempt}", "status": "PASSED"})

    starts, finals = {}, {}
    events = read_events(evidence / "attempts.jsonl")
    for event in events:
        attempt = event["shard"]
        if event["event"] == "started":
            starts[attempt] = event
        if event["event"] == "finished":
            finals[attempt] = event
            for node, status in event["terminals"]:
                timeline[node].append({"attempt": attempt, "status": status})
            if node := event["last_started_without_terminal"]:
                timeline[node].append({"attempt": attempt, "status": "STARTED_WITHOUT_TERMINAL"})

    current = {}
    for attempt in starts.keys() - finals.keys():
        log = evidence / attempt / "pytest.txt"
        terminals = parse_results(log)
        seen = {node for node, _status in terminals}
        names = [node for node in starts[attempt]["argv"] if node in timeline]
        lines = log.read_text(errors="replace").splitlines()
        provisional = next(
            (
                node
                for node in names
                if node not in seen and any(line.startswith(node + " ") for line in lines)
            ),
            None,
        )
        current[attempt] = {
            "live_terminal_lines": terminals,
            "started_without_terminal": provisional,
        }
        for node, status in terminals:
            timeline[node].append({"attempt": attempt, "status": status, "provisional": True})
        if provisional:
            timeline[provisional].append({"attempt": attempt, "status": "IN_PROGRESS"})
    latest = {
        node: (history[-1]["status"] if history else "NOT_STARTED")
        for node, history in timeline.items()
    }
    count = dict(collections.Counter(latest.values()))
    if sum(count.values()) != 5119:
        raise ValueError("readback would change the frozen denominator")
    return {
        "denominator": len(frozen),
        "baseline": plan["counts"],
        "baseline_run_had_final_junit": False,
        "matching_retests": retests,
        "shard_attempts_completed": len(finals),
        "provisional_active_attempts": current,
        "latest_outcome_counts": count,
        "all_frozen_nodes_executed_to_terminal": not any(
            count.get(status)
            for status in ["STARTED_WITHOUT_TERMINAL", "NOT_STARTED", "IN_PROGRESS"]
        ),
        "single_full_suite_pass": False,
        "timeline_by_frozen_id": timeline,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    plan = json.loads(args.plan.read_bytes())
    report = shape_report(plan, args.evidence)
    with args.output.open("x") as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps(report["latest_outcome_counts"], sort_keys=True))


if __name__ == "__main__":
    main()
