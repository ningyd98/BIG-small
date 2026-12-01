"""Associate detached verbose pytest status lines with JUnit's exact frozen node IDs."""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
from pathlib import Path
from xml.etree import ElementTree

from _pytest.junitxml import bin_xml_escape, mangle_test_address

HERE = Path(__file__).resolve().parent
ROOT = next(path for path in HERE.parents if (path / ".git").exists())
TERMINAL = re.compile(r"(PASSED|FAILED|ERROR|SKIPPED|XFAIL|XFAILED|XPASS|XPASSED)(?:\b|\()")
DETACHED = re.compile(r"(PASSED|FAILED|ERROR|SKIPPED|XFAIL|XFAILED|XPASS|XPASSED) \[\s*\d+%\]")
SIMPLE = {"XFAIL": "XFAILED", "XPASS": "XPASSED"}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def original_events(plan):
    source = ROOT / plan["append_only_source"]
    captured = []
    with source.open("rb") as stream:
        for entry in plan["events_snapshot"]:
            stream.seek(entry["byte_offset"])
            raw = stream.read(entry["length"])
            if (
                not raw.endswith(b"\n")
                or raw.decode() != entry["original_utf8"]
                or sha(raw) != entry["sha256"]
            ):
                raise ValueError(f"changed append-only event {entry['line']}")
            captured.append(raw)
    return captured


def console_events(log, nodes):
    states = collections.defaultdict(list)
    active = None
    saw_stack = False
    for number, line in enumerate(log.splitlines(), 1):
        candidates = [item for item in nodes if line.startswith(item + " ")]
        if len(candidates) > 1:
            raise ValueError("ambiguous pytest console node")
        if candidates:
            active = candidates[0]
            tail = line[len(active) :].strip()
            status = TERMINAL.match(tail)
            if status:
                value = status.group(1)
                states[active].append((SIMPLE.get(value, value), number))
                active = None
            saw_stack = active is not None and tail.startswith("Timeout (")
        elif active and saw_stack and (detached := DETACHED.fullmatch(line)):
            value = detached.group(1)
            states[active].append((SIMPLE.get(value, value), number))
            active = None
            saw_stack = False
    return dict(states)


def identify_xml(path, nodes, console):
    identities = {}
    for node in nodes:
        parts = mangle_test_address(node)
        key = (".".join(parts[:-1]), bin_xml_escape(parts[-1]))
        if key in identities:
            raise ValueError("frozen nodes have ambiguous JUnit identities")
        identities[key] = node
    junit = {}
    root = ElementTree.parse(path)
    summaries = list(root.iter("testsuite"))
    for test in root.iter("testcase"):
        key = (test.attrib["classname"], test.attrib["name"])
        if key not in identities:
            raise ValueError(f"unexpected JUnit test identity: {key}")
        node = identities[key]
        outcomes = []
        for failure in test:
            if failure.tag == "skipped":
                outcomes.append(
                    "XFAILED" if failure.attrib.get("type") == "pytest.xfail" else "SKIPPED"
                )
            elif failure.tag in {"error", "failure"}:
                outcomes.append(failure.tag.upper().replace("FAILURE", "FAILED"))
        if not outcomes:
            lines = console.get(node, ())
            outcomes.append(
                "XPASSED" if any(status == "XPASSED" for status, _ in lines) else "PASSED"
            )
        junit.setdefault(node, []).extend(outcomes)
    cases = sum(len(list(suite.findall("testcase"))) for suite in summaries)
    if cases != len(list(root.iter("testcase"))):
        raise ValueError("JUnit suite case census is inconsistent")
    return junit


def audit(directory, nodes, exit_code):
    log = directory / "pytest.txt"
    stdout = console_events(log.read_text(errors="replace"), nodes)
    path = directory / "junit.xml"
    xml_error = None
    try:
        from_xml = identify_xml(path, nodes, stdout)
    except (OSError, ElementTree.ParseError, ValueError) as error:
        xml_error = f"{type(error).__name__}: {error}"
        from_xml = {}
    outcomes = {}
    for node in nodes:
        console = stdout.get(node, [])
        informed = {status for status, _line in console}
        xml = from_xml.get(node, [])
        xml_states = set(xml)
        if (
            len(xml) > 1
            or len(informed) > 1
            or (xml_states and informed and xml_states != informed)
        ):
            status = "REQUIRES_REVIEW"
        elif len(xml_states) == 1:
            status = next(iter(xml_states))
        elif len(informed) == 1:
            status = next(iter(informed))
        else:
            status = "UNKNOWN"
        outcomes[node] = {"status": status, "stdout": console, "junit": xml}
    return {
        "exit_code": exit_code,
        "outcomes": outcomes,
        "junit_error": xml_error,
        "stdout_sha256": sha(log.read_bytes()),
        "junit_sha256": sha(path.read_bytes()) if path.is_file() else None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    args = parser.parse_args()
    plan = json.loads(args.plan.read_bytes())
    for item in plan["input_pins"]:
        check = ROOT / item["path"]
        if sha(check.read_bytes()) != item["sha256"]:
            raise ValueError(f"fixed input changed {check}")
    frames = original_events(plan)
    started, finished = json.loads(frames[0]), json.loads(frames[-1])
    facts = plan["facts"]
    planned = facts["exact_nodes"]
    if (
        [arg for arg in started["argv"] if arg.startswith("tests/")] != planned
        or finished["exit_code"] != facts["exit_code"]
        or len(finished["terminals"]) != facts["finished_original_reported"]
        or finished["pending"] != [facts["misclassified_node"]]
    ):
        raise ValueError("unexpected closed attempt identity")
    directory = (ROOT / plan["append_only_source"]).parent / facts["shard"]
    result = audit(directory, planned, finished["exit_code"])
    if (
        result["junit_error"] is not None
        or any(
            values["status"] != "PASSED" or values["junit"] != ["PASSED"]
            for values in result["outcomes"].values()
        )
        or result["outcomes"][facts["misclassified_node"]]["stdout"]
        != [("PASSED", facts["detached_status_line"])]
    ):
        raise ValueError("independent audit did not prove the exact seven pass results")
    args.evidence.mkdir(mode=0o700)
    (args.evidence / "previous-events.jsonl").write_bytes(b"".join(frames))
    for basename in ("pytest.txt", "junit.xml"):
        (args.evidence / basename).write_bytes((directory / basename).read_bytes())
    result["original_finished"] = finished
    result["verified_exact_passes"] = len(planned)
    (args.evidence / "audit.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(f"{facts['shard']}: {len(planned)} exact passed, one detached status matched")


if __name__ == "__main__":
    main()
