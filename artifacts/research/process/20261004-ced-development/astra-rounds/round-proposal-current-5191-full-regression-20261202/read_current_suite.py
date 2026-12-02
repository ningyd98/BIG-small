"""Reconcile frozen pytest selectors with phase reports, JUnit and process exits."""

import argparse
import hashlib
import json
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
PRIVATE = ROOT / "cache/research/proposal-all-tests-sol62-20261130/current-5191-full-regression-01"
SUBSTITUTE = PRIVATE.with_name("current-5191-full-regression-audit-temp-01")
OFFLINE = PRIVATE.with_name("current-5191-full-regression-offline-successor-01")
ORIGINAL_STOP = (
    PRIVATE.with_name("current-5191-full-regression-dashboard-hang-01") / "original-stop-01"
)
HISTORICAL = PRIVATE.with_name("current-5191-full-regression-historical-fixtures-02")
R223 = PRIVATE.with_name("current-5191-full-regression-r223-fixture-01")
R158 = PRIVATE.with_name("current-5191-full-regression-r158-fixture-01")
R319 = PRIVATE.with_name("current-5191-full-regression-fixture-path-alias-01")
PROTOCOL = R319 / "protocol"
STATUSES = ("passed", "skipped", "xfail", "xpass", "failure", "error", "not_run")


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def classify(phases):
    if not phases:
        return "not_run"
    assert "setup" in phases
    if any(row["outcome"] == "failed" for kind, row in phases.items() if kind != "call"):
        return "error"
    call = phases.get("call")
    if call and call["outcome"] == "failed":
        return "failure"
    row = next((row for row in phases.values() if row["outcome"] == "skipped"), None)
    if row:
        return "xfail" if row["xfail_reason"] is not None else "skipped"
    if call is None or "teardown" not in phases:
        return "not_run"
    assert all(row["outcome"] == "passed" for row in phases.values())
    return "xpass" if call["xfail_reason"] is not None else "passed"


def lane(directory, selected):
    terminal = read(directory / "terminal.json")
    start = read(directory / "start.json")
    assert start["pid"] == terminal["pid"] and start["monotonic_ns"] <= terminal["monotonic_ns"]
    collected_file = directory / "collected.json"
    if collected_file.exists():
        collected = read(collected_file)
        assert collected["node_ids"] == selected
        assert Path(collected["package"]).resolve().is_relative_to(ROOT / "src")
    else:
        assert terminal["exit"] != 0
    assert not (directory / "collection-errors.jsonl").exists()
    phases = defaultdict(dict)
    phase_file = directory / "phases.jsonl"
    for line in phase_file.read_text().splitlines() if phase_file.exists() else ():
        row = json.loads(line)
        node, phase = row["nodeid"], row["phase"]
        assert phase in ("setup", "call", "teardown") and phase not in phases[node]
        phases[node][phase] = row
    assert phases.keys() <= set(selected)
    junit = directory / "junit.xml"
    xml_cases = defaultdict(list)
    if junit.exists():
        for case in ET.parse(junit).findall(".//testcase"):
            [prop] = case.findall("./properties/property[@name='bigsmall_nodeid']")
            xml_cases[prop.attrib["value"]].append(case)
    else:
        assert terminal["exit"] != 0
    assert xml_cases.keys() <= set(selected)
    results = {}
    exceptions = []
    phase_only = Counter()
    for node in selected:
        reports, cases = phases[node], xml_cases[node]
        status = classify(reports)
        if not cases and not junit.exists():
            phase_only[status] += 1
            results[node] = "not_run"
            continue
        results[node] = status
        tags = Counter(child.tag for case in cases for child in case)
        if status == "not_run":
            continue
        assert cases, node
        if status == "error":
            assert tags["error"], node
        elif status == "failure":
            assert tags["failure"] and not tags["error"], node
        elif status in ("skipped", "xfail"):
            assert tags["skipped"] and not (tags["error"] or tags["failure"]), node
        else:
            assert len(cases) == 1 and not (tags["error"] or tags["failure"] or tags["skipped"]), (
                node
            )
        if status not in ("passed", "xpass"):
            reasons = [
                row["skip_reason"] or row["xfail_reason"]
                for row in reports.values()
                if row["skip_reason"] or row["xfail_reason"]
            ]
            exceptions.append({"nodeid": node, "status": status, "reasons": reasons})
    counts = Counter(results.values())
    if terminal["exit"] == 0:
        assert not any(counts[key] for key in ("failure", "error", "not_run")), counts
    if terminal["exit"] == 1:
        assert counts["failure"] or counts["error"], counts
    return {
        "counts": {status: counts[status] for status in STATUSES},
        "exceptions": exceptions,
        "phase_only_without_junit": dict(phase_only),
        "exit": terminal["exit"],
        "wall_seconds": (terminal["monotonic_ns"] - start["monotonic_ns"]) / 1e9,
        "sha256": {
            name: sha(directory / name)
            for name in (
                "selectors.txt",
                "collected.json",
                "phases.jsonl",
                "junit.xml",
                "start.json",
                "terminal.json",
                "stdout",
                "stderr",
            )
            if (directory / name).exists()
        },
    }, results


def reconcile():
    manifest = read(PRIVATE / "manifest.json")
    plan = read(HERE / "plan.json")
    assert sha(HERE / "plan.json") == manifest["plan_sha256"]
    assert sha(PRIVATE / "nodeids.txt") == plan["ordered_nodeid_sha256"]
    expected = (PRIVATE / "nodeids.txt").read_text().splitlines()
    assert len(expected) == len(set(expected)) == 5191
    planned = []
    original = {}
    outstanding = {}
    replacements = {}
    resumed = {}
    effective = {}
    interrupted = {}
    for slot in manifest["slots"]:
        label = slot["label"]
        directory = PRIVATE / label
        selector = directory / "selectors.txt"
        selected = selector.read_text().splitlines()
        assert len(selected) == slot["count"] and sha(selector) == slot["sha256"]
        planned.extend(selected)
        if not (directory / "terminal.json").exists():
            if label == "standard-02" and (ORIGINAL_STOP / "terminal.json").exists():
                assert (directory / "start.json").exists()
                interrupted[label] = {
                    "disposition": "managed_sandbox_unix_socket_blocked",
                    "phases_sha256": sha(ORIGINAL_STOP / "phases.jsonl"),
                    "stop_receipt_sha256": sha(ORIGINAL_STOP / "terminal.json"),
                }
            successor = OFFLINE / label
            if not (successor / "terminal.json").exists():
                active = (successor / "start.json").exists() or (
                    (directory / "start.json").exists() and label not in interrupted
                )
                outstanding[label] = "running" if active else "queued"
                continue
            resumed[label], chosen = lane(successor, selected)
            assert resumed[label]["sha256"]["selectors.txt"] == slot["sha256"]
        else:
            original[label], chosen = lane(directory, selected)
        replacement_base = {
            "standard-01": SUBSTITUTE,
            "standard-02": HISTORICAL,
            "standard-03": HISTORICAL,
            "standard-04": R223,
            "standard-08": R158,
            "standard-14": PROTOCOL,
            "standard-25": R319,
            "utc-sqlite": R158,
            "utc-memory": R158,
        }.get(label)
        source_receipt = {
            "standard-02": HISTORICAL / "semantic-readback.json",
            "standard-03": HISTORICAL / "semantic-readback.json",
            "standard-14": PROTOCOL / label / "five-callback-results.json",
            "standard-25": R319 / label / "verified-r319.json",
        }.get(label)
        if (
            replacement_base is not None
            and (replacement_base / label / "terminal.json").exists()
            and (source_receipt is None or source_receipt.exists())
        ):
            successor = replacement_base / label
            replacement, result = lane(successor, selected)
            assert replacement["sha256"]["selectors.txt"] == slot["sha256"]
            differences = {node for node in selected if chosen[node] != result[node]}
            for change in differences:
                assert (
                    chosen[change] in ("failure", "error", "not_run") and result[change] == "passed"
                )
            expected_counts = {
                "standard-01": 1,
                "standard-02": 3,
                "standard-03": 1,
                "standard-04": 9,
                "standard-14": 3,
                "standard-25": 1,
            }
            if label in expected_counts:
                assert len(differences) == expected_counts[label]
            if label == "standard-01":
                [change] = differences
                assert change.endswith("::test_default_paths_fall_back_with_an_empty_git_marker")
            replacements[label] = replacement
            if source_receipt is not None:
                replacement["extra_source_receipt_sha256"] = sha(source_receipt)
            chosen = result
        assert not effective.keys() & chosen.keys()
        effective.update(chosen)
    assert Counter(planned) == Counter(expected)
    totals = Counter(effective.values())
    totals["not_run"] += len(set(expected) - effective.keys())
    assert sum(totals.values()) == len(expected)
    terminal_file = PRIVATE / "suite-terminal.json"
    if terminal_file.exists():
        terminal = read(terminal_file)
        assert terminal["statuses"] == {name: row["exit"] for name, row in original.items()}
    resumed_terminal = OFFLINE / "suite-terminal.json"
    if resumed_terminal.exists():
        terminal = read(resumed_terminal)
        assert terminal["statuses"] == {name: row["exit"] for name, row in resumed.items()}
    return {
        "head": manifest["head"],
        "manifest_sha256": sha(PRIVATE / "manifest.json"),
        "nodeids_sha256": sha(PRIVATE / "nodeids.txt"),
        "logical_tests": len(expected),
        "original_supervisor_terminal": terminal_file.exists(),
        "effective_coverage_complete": totals["not_run"] == 0,
        "effective_counts": {status: totals[status] for status in STATUSES},
        "original_shards": original,
        "original_interrupted_shards": interrupted,
        "outstanding_shards": outstanding,
        "replacement_shards": replacements,
        "resumed_shards": resumed,
        "offline_supervisor_terminal": resumed_terminal.exists(),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--status", action="store_true")
    args = parser.parse_args()
    result = reconcile()
    if args.status:
        result["original_shards"] = {
            name: row["counts"] for name, row in result["original_shards"].items()
        }
        result["resumed_shards"] = {
            name: row["counts"] for name, row in result["resumed_shards"].items()
        }
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
